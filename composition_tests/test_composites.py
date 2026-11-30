import asyncio
import unittest
from function_sequence import Input, Pipeline, Ref, RecoveryRequiredError, Step, StepError, StepFailedError, execution_scope
from hidden_moves import MoveAnnotations, Moves, UnknownMoveError
from hidden_moves.adapters import CapabilityCatalog
from hidden_moves.adapters.function_sequence import CapabilityResolver, as_move, learn_composite

TEXT={'type':'object','properties':{'text':{'type':'string'}},'required':['text'],'additionalProperties':False}


def bound(moves, names):
    return Pipeline('inner',version='1',steps=tuple(Step(str(i),name,{'text':Input('text') if i==0 else Ref(str(i-1))}) for i,name in enumerate(names)),outputs={'text':Ref(str(len(names)-1))}).bind(CapabilityResolver(CapabilityCatalog(moves,names),version='v1'),resolver_version='v1')


class CompositeTests(unittest.TestCase):
    def test_registered_composite_is_selected_fresh_and_conservatively_described(self):
        calls=[]
        def lower(text: str) -> str:
            calls.append(text)
            return text.lower()
        moves=Moves()
        moves.learn(lower,annotations=MoveAnnotations(read_only=True,destructive=False,idempotent=True,external=False))
        inner=bound(moves,['lower'])
        learn_composite(moves,inner,name='text.process',input_schema=TEXT,output_schema=TEXT)
        selected=CapabilityCatalog(moves,['text.process'])
        self.assertEqual(selected.invoke('text.process',{'text':'ONE'}),{'text':'one'})
        self.assertEqual(selected.invoke('text.process',{'text':'TWO'}),{'text':'two'})
        self.assertEqual(calls,['ONE','TWO'])
        with self.assertRaises(UnknownMoveError): selected.invoke('lower',{'text':'NO'})
        described=selected.describe('text.process')
        self.assertTrue(described.annotations.read_only)
        self.assertFalse(described.annotations.destructive)
        self.assertIsNone(described.annotations.idempotent)
        self.assertEqual(described.metadata['composition']['recovery_boundary'],'atomic')
        with self.assertRaises(TypeError): as_move(inner.definition,name='bad',input_schema=TEXT,output_schema=TEXT)

    def test_nested_pipeline_uses_the_selected_composite_and_shared_budget(self):
        calls=[]
        def echo(text: str) -> str:
            calls.append(text)
            return text
        moves=Moves();moves.learn(echo)
        learn_composite(moves,bound(moves,['echo']),name='text.process',input_schema=TEXT,output_schema=TEXT)
        outer=Pipeline('outer',version='1',steps=(Step('call','text.process',{'text':Input('text')}),),outputs={'text':Ref('call')['text']}).bind(CapabilityResolver(CapabilityCatalog(moves,['text.process']),version='v1'),resolver_version='v1')
        with execution_scope(max_steps=1):
            with self.assertRaises(StepError): outer.run({'text':'blocked'})
        self.assertEqual(calls,[])
        self.assertEqual(outer.run({'text':'yes'}).outputs,{'text':'yes'})

    def test_uncertain_nested_effects_require_parent_retry(self):
        calls=[]
        def first(text: str) -> str:
            calls.append('first');return text
        def second(text: str) -> str:
            calls.append('second')
            if calls.count('second')==1: raise RuntimeError('after effect')
            return text
        moves=Moves();moves.learn(first);moves.learn(second)
        learn_composite(moves,bound(moves,['first','second']),name='text.process',input_schema=TEXT,output_schema=TEXT)
        outer=Pipeline('outer',version='1',steps=(Step('call','text.process',{'text':'x'}),),outputs={}).bind(CapabilityResolver(CapabilityCatalog(moves,['text.process']),version='v1'),resolver_version='v1')
        script=outer.compile({})
        with self.assertRaises(StepFailedError): script.run()
        with self.assertRaises(RecoveryRequiredError): script.run()
        self.assertEqual(calls,['first','second'])
        script.run(retry=True);script.run()
        self.assertEqual(calls,['first','second','first','second'])

    def test_async_composite_is_declared_and_serialized(self):
        async def upper(text: str) -> str: return text.upper()
        moves=Moves();moves.learn(upper)
        learn_composite(moves,bound(moves,['upper']),name='text.upper',input_schema=TEXT,output_schema=TEXT)
        selected=CapabilityCatalog(moves,['text.upper'])
        self.assertTrue(selected.describe('text.upper').is_async)
        async def invoke(): return await selected.invoke('text.upper',{'text':'hello'})
        self.assertEqual(asyncio.run(invoke()),{'text':'HELLO'})
