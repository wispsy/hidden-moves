import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from function_sequence import Input, Pipeline, Ref, Step


class CapabilityWorkflowCommands(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)
        definition=Pipeline('repeat',version='1',steps=(Step('a','example.text.repeat',{'value':Input('value'),'count':2}),Step('b','example.text.repeat',{'value':Ref('a'),'count':1})),outputs={'value':Ref('b')})
        (self.root/'workflow.json').write_text(json.dumps(definition.manifest))
        (self.root/'inputs.json').write_text(json.dumps({'schema':1,'inputs':{'value':'Héllo 🌍'}}),encoding='utf-8')
        self.options=['--inputs','inputs.json','--select','example.text.repeat','--resolver-version','v1']

    def call(self,*arguments,plugin=True):
        prefix=[sys.executable,'-I','-m','hidden_moves']
        if plugin: prefix+=['--plugin','example-text']
        return subprocess.run([*prefix,'workflow',*arguments],cwd=self.root,env={**os.environ,'PYTHONIOENCODING':'cp1252'},capture_output=True)

    def test_inspection_is_passive_and_selected_provider_runs_unicode(self):
        result=self.call('inspect','workflow.json',plugin=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'],'inspected')
        result=self.call('run','workflow.json',*self.options)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['outputs'],{'value':'Héllo 🌍 Héllo 🌍'})
        listed=self.call('list','--select','example.text.repeat','--resolver-version','v1')
        self.assertEqual(listed.returncode,0,listed.stderr)
        self.assertEqual([op['id'] for op in json.loads(listed.stdout)['operations']],['example.text.repeat'])

    def test_pause_resume_and_invalid_known_inputs(self):
        first=self.call('run','workflow.json',*self.options,'--checkpoint','progress.json','--pace','function')
        self.assertEqual(first.returncode,0,first.stderr)
        self.assertEqual(json.loads(first.stdout)['completed'],['a'])
        resumed=self.call('resume','workflow.json',*self.options,'--checkpoint','progress.json')
        self.assertEqual(resumed.returncode,0,resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)['run_id'],json.loads(first.stdout)['run_id'])
        (self.root/'inputs.json').write_text('{"schema":1,"inputs":{"value":2}}')
        bad=self.call('run','workflow.json',*self.options,'--checkpoint','invalid.json')
        self.assertNotEqual(bad.returncode,0)
        self.assertEqual(bad.stdout,b'')
        self.assertEqual(json.loads(bad.stderr.splitlines()[-1])['status'],'error')
        self.assertFalse((self.root/'invalid.json').exists())
