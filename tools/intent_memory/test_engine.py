import json, sys, tempfile, unittest
from pathlib import Path
from engine import Store, Controller, Refused, encoded
from main import bounded

class FakeTokenizer:
    """Deterministic fixture only, not a real model token counter."""
    def count(self,payload): return len(encoded(payload))

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=str(Path(self.temp.name)/'memory.db');self.s=Store(self.path)
        self.s.set_goal('Implement a tested service',['Do not change public API'],['All regression tests pass'])
        self.s.create('schema','Create schema',['unit'])
    def tearDown(self): self.s.db.close();self.temp.cleanup()
    def start(self): return self.s.transition('schema',1,'in_progress',next_action='Run tests')
    def verify(self,code=0): return self.s.verify('schema','unit',[sys.executable,'-c','raise SystemExit('+str(code)+')'],self.temp.name)
    def test_dependency_frontier(self):
        self.s.create('api','Implement API',['api-test'],['schema'])
        self.assertEqual(self.s.state()['ready'],['schema'])
        with self.assertRaises(Refused): self.s.transition('api',1,'in_progress',next_action='Implement')
        self.start();self.verify();self.s.transition('schema',2,'completed')
        self.assertEqual(self.s.state()['ready'],['api'])
    def test_completion_requires_real_passing_command(self):
        self.start()
        with self.assertRaises(Refused): self.s.transition('schema',2,'completed')
        self.verify(1)
        with self.assertRaises(Refused): self.s.transition('schema',2,'completed')
        self.verify();self.s.transition('schema',2,'completed')
        self.assertEqual(self.s.state()['active'],[])
        self.assertEqual(self.s.state()['recent_receipts'][0]['status'],'completed')
    def test_later_failed_verification_overrides_pass(self):
        self.start();self.verify();self.verify(1)
        with self.assertRaises(Refused): self.s.transition('schema',2,'completed')
    def test_restart_preserves_history(self):
        self.start();self.verify();self.s.transition('schema',2,'completed');self.s.db.close();self.s=Store(self.path)
        self.assertEqual(self.s.state()['active'],[]);self.assertGreaterEqual(len(self.s.history('schema')),4)
    def test_stale_update_and_terminal_reopen(self):
        self.start()
        with self.assertRaises(Refused): self.s.transition('schema',1,'in_progress',next_action='Old')
        self.verify();self.s.transition('schema',2,'completed')
        with self.assertRaises(Refused): self.s.transition('schema',3,'in_progress',next_action='Repeat')
    def test_evidence_expires_on_revision_change(self):
        self.start();self.verify();self.s.transition('schema',2,'in_progress',next_action='Different implementation')
        with self.assertRaises(Refused): self.s.transition('schema',3,'completed')
    def test_terminal_receipts_but_no_active(self):
        self.s.transition('schema',1,'superseded',reason='Replaced by new design')
        self.assertEqual(self.s.state()['active'],[]);self.assertEqual(self.s.state()['recent_receipts'][0]['status'],'superseded')
    def test_cold_context_goal_required(self):
        fresh=Store(str(Path(self.temp.name)/'fresh.db'))
        try:
            with self.assertRaises(Refused): fresh.state()
        finally: fresh.db.close()
    def controller(self): return Controller(self.s,FakeTokenizer(),5000,1000,3000)
    def test_single_system_template_and_repeated_preparation(self):
        request={'messages':[{'role':'system','content':'Preserve these original rules.'},
                             {'role':'user','content':'Continue'}]}
        prepared,_=self.controller().prepare(request)
        self.assertEqual(sum(m['role']=='system' for m in prepared['messages']),1)
        self.assertTrue(prepared['messages'][0]['content'].startswith('Preserve these original rules.'))
        repeated,_=self.controller().prepare(prepared)
        self.assertEqual(repeated,prepared)
        self.assertEqual(repeated['messages'][0]['content'].count('[INTENT_MEMORY_STATE]'),1)
    def test_rollover_preserves_current_tool_pair_and_archive(self):
        request={'messages':[{'role':'system','content':'Stable rules'},{'role':'user','content':'x'*4000},{'role':'assistant','content':'Old answer'},{'role':'user','content':'Continue schema'},{'role':'assistant','content':None,'tool_calls':[{'id':'c1','type':'function','function':{'name':'bash','arguments':'{}'}}]},{'role':'tool','tool_call_id':'c1','content':'passed'}]}
        with self.assertRaisesRegex(Refused,'coverage'): self.controller().prepare(request)
        self.s.acknowledge()
        actual,cp=self.controller().prepare(request)
        self.assertTrue(cp['rolled']);self.assertFalse(any(m.get('content')=='x'*4000 for m in actual['messages']))
        self.assertEqual(actual['messages'][-1]['tool_call_id'],'c1')
        self.assertIsNotNone(self.s.db.execute('SELECT body FROM blobs WHERE id=?',(cp['request_source'],)).fetchone())
    def test_changed_state_invalidates_checkpoint_coverage(self):
        request={'messages':[{'role':'user','content':'x'*4000},{'role':'assistant','content':'old'},{'role':'user','content':'Continue'}]}
        with self.assertRaises(Refused): self.controller().prepare(request)
        self.s.acknowledge();self.start()
        with self.assertRaisesRegex(Refused,'coverage'): self.controller().prepare(request)
    def test_new_prior_intent_invalidates_checkpoint(self):
        request={'messages':[{'role':'user','content':'x'*4000},{'role':'assistant','content':'old'},{'role':'user','content':'Continue'}]}
        with self.assertRaises(Refused): self.controller().prepare(request)
        self.s.acknowledge();request['messages'][0]['content']='y'*4000
        with self.assertRaisesRegex(Refused,'coverage'): self.controller().prepare(request)
    def test_large_tool_output_externalized(self):
        request={'messages':[{'role':'user','content':'test'},{'role':'assistant','tool_calls':[{'id':'c1'}]},{'role':'tool','tool_call_id':'c1','content':'z'*15000}]}
        actual,cp=self.controller().prepare(request)
        ref=json.loads(actual['messages'][-1]['content'])['external_result'];self.assertTrue(self.s.read(ref)['text'])
        self.assertLess(cp['input_tokens'],3000)
    def test_orphan_result_rejected(self):
        with self.assertRaises(Refused): self.controller().prepare({'messages':[{'role':'user','content':'test'},{'role':'tool','tool_call_id':'missing','content':'x'}]})
    def test_oversized_system_and_current_user_fail_closed(self):
        for messages in [[{'role':'system','content':'x'*6000},{'role':'user','content':'test'}],[{'role':'user','content':'x'*6000}]]:
            with self.assertRaises(Refused): self.controller().prepare({'messages':messages})
    def test_duplicate_state_capsule_not_accumulated(self):
        a,_=self.controller().prepare({'messages':[{'role':'user','content':'test'}]});b,_=self.controller().prepare(a)
        self.assertEqual(a,b)
    def test_read_response_bounded_and_unicode(self):
        key=self.s.archive('😀'*20000);value=self.s.read(key,0,512)
        self.assertLess(len(bounded(self.s,value).encode()),4096)
        with self.assertRaises(Refused): self.s.read(key,0,10000)
    def test_snapshot_transaction_before_delivery(self):
        _,cp=self.controller().prepare({'messages':[{'role':'user','content':'test'}]})
        self.assertEqual(self.s.db.execute('SELECT count(*) FROM checkpoints').fetchone()[0],1)
    def test_output_budget_enforced(self):
        with self.assertRaises(Refused): self.controller().prepare({'messages':[{'role':'user','content':'test'}],'max_tokens':2000})

if __name__=='__main__': unittest.main(verbosity=2)
