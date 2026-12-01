import asyncio
from dataclasses import dataclass
import unittest

from function_sequence import DefinitionError, Input, Pipeline, Ref, Step
from hidden_moves import MoveAnnotations, Moves
from hidden_moves.adapters import CapabilityCatalog
from hidden_moves.adapters.function_sequence import CapabilityResolver


class ResolverTests(unittest.TestCase):
    def test_selection_binding_and_snapshot_identity(self):
        def prefix(target: str, text: str) -> str:
            return target + text
        moves = Moves('first: ')
        moves.learn(prefix, name='prefix', bind_target=True)
        moves.learn(lambda: 'unselected', name='other')
        resolver = CapabilityResolver(CapabilityCatalog(moves, ['prefix']), version='client-v1')
        bound = Pipeline('bound', version='1', steps=(Step('a', 'prefix', {'text': Input('text')}),), outputs={'text': Ref('a')}).bind(resolver, resolver_version=resolver.version)
        moves.learn(lambda text: 'replacement', name='prefix', replace=True)
        self.assertEqual(bound.run({'text': 'hello'}).outputs, {'text': 'first: hello'})
        with self.assertRaises(DefinitionError): resolver.resolve('other')
        changed = Pipeline('bound', version='1', steps=(Step('a', 'prefix', {'text': Input('text')}),), outputs={'text': Ref('a')}).bind(resolver, resolver_version='client-v2')
        self.assertNotEqual(bound.fingerprint, changed.fingerprint)

    def test_typed_result_serialization_and_annotations_survive(self):
        @dataclass
        class Result:
            value: str
        def record(value: str) -> Result:
            return Result(value)
        moves = Moves()
        moves.learn(record, annotations=MoveAnnotations(read_only=True, destructive=False))
        resolver = CapabilityResolver(CapabilityCatalog(moves, ['record']), version='v1')
        operation = resolver.resolve('record')
        self.assertEqual(operation.serialize_result(operation.invoke({'value': 'hello'})), {'value': 'hello'})
        self.assertTrue(operation.annotations.read_only)
        self.assertTrue(operation.describe()['annotations']['read_only'])
        with self.assertRaises(ValueError): operation.invoke({'value': 1})

    def test_async_operations_are_awaited_by_the_common_runner(self):
        async def upper(text: str) -> str: return text.upper()
        moves = Moves()
        moves.learn(upper)
        resolver = CapabilityResolver(CapabilityCatalog(moves, ['upper']), version='v1')
        bound = Pipeline('async', version='1', steps=(Step('a', 'upper', {'text': 'hello'}),), outputs={'text': Ref('a')}).bind(resolver, resolver_version='v1')
        with self.assertRaises(DefinitionError): bound.run({})
        self.assertEqual(asyncio.run(bound.arun({})).outputs, {'text': 'HELLO'})

    def test_unicode_and_long_qualified_capabilities_keep_their_identity(self):
        def echo(text: str) -> str: return text.lower()
        for namespace,name in (("区域","正規化"),("a"*100,"b"*100)):
            moves=Moves();moves.learn(echo,name=name,namespace=namespace)
            qualified=namespace+"."+name
            resolver=CapabilityResolver(CapabilityCatalog(moves,[qualified]),version="v1")
            pipeline=Pipeline("qualified",version="1",steps=(Step("a",qualified,{"text":"HELLO"}),),outputs={"text":Ref("a")})
            self.assertEqual(pipeline.bind(resolver,resolver_version="v1").run({}).outputs,{"text":"hello"})
            self.assertEqual(resolver.resolve(qualified).name,qualified)
