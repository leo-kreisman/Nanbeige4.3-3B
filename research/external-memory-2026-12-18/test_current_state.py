import json, tempfile, unittest
from pathlib import Path
from current_state_reference import Ledger

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=str(Path(self.tmp.name)/'state.db'); self.s=Ledger(self.path)
    def tearDown(self):
        self.s.db.close(); self.tmp.cleanup()
    def seed(self):
        self.s.transition('p','migration',0,'pending','Migrate service')
        self.s.transition('p','migration',1,'in_progress','Migration in progress')
    def test_completion_leaves_active_search(self):
        self.seed(); self.s.transition('p','migration',2,'completed','Migration complete','test-log:42')
        self.assertEqual(self.s.current_search('p','migration'),[])
        self.assertEqual(self.s.db.execute('SELECT count(*) FROM events').fetchone()[0],3)
    def test_stale_writer_rejected(self):
        self.seed()
        with self.assertRaisesRegex(ValueError,'Stale'): self.s.transition('p','migration',1,'pending','Old request')
    def test_no_silent_reopen(self):
        self.seed(); self.s.transition('p','migration',2,'completed','Done','test-log:42')
        with self.assertRaisesRegex(ValueError,'Illegal'): self.s.transition('p','migration',3,'pending','Old history')
    def test_completion_needs_evidence(self):
        self.seed()
        with self.assertRaisesRegex(ValueError,'evidence'): self.s.transition('p','migration',2,'completed','Done')
        self.assertEqual(self.s.active('p')[0]['state'],'in_progress')
    def test_restart_and_project_isolation(self):
        self.seed(); self.s.db.close(); self.s=Ledger(self.path)
        self.assertEqual(len(self.s.active('p')),1); self.assertEqual(self.s.active('another-project'),[])
    def test_superseded_removed(self):
        self.seed(); self.s.transition('p','migration',2,'superseded','Replaced by task migration-v2')
        self.assertEqual(self.s.active('p'),[])
    def test_budget_fails_closed_and_determinism(self):
        self.seed()
        # Character count is an intentionally strict fixture only. Production
        # must inject the actual server tokenizer for the complete chat template.
        a=self.s.snapshot('p',len,2000); self.assertEqual(a,self.s.snapshot('p',len,2000))
        with self.assertRaisesRegex(ValueError,'budget'): self.s.snapshot('p',len,1)

if __name__=='__main__': unittest.main(verbosity=2)
