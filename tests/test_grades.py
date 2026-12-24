import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from oncesolved.agent import OnceSolvedAgent
from oncesolved.backends import LocalFallbackBackend
from oncesolved.dataset import all_tickets, learning_tickets, test_tickets
from oncesolved.spec import ROOT_CAUSES
from oncesolved.triage import Triage

class TriageTests(unittest.TestCase):
    def setUp(self):
        self.t = Triage(ROOT_CAUSES)
    def test_en_es_equivalence(self):
        for rc in ROOT_CAUSES:
            en = next(x for x in all_tickets() if x["root_cause"]==rc["id"] and x["kind"]=="repeat_en")
            es = next(x for x in all_tickets() if x["root_cause"]==rc["id"] and x["kind"]=="repeat_es")
            self.assertEqual(self.t.classify(en["text"]).rc_id, rc["id"], en["id"])
            r = self.t.classify(es["text"])
            self.assertEqual(r.rc_id, rc["id"], es["id"])
            self.assertEqual(r.language, "es", es["id"])
    def test_lookalikes_true_rc(self):
        for t in all_tickets():
            if t["kind"]=="lookalike":
                self.assertEqual(self.t.classify(t["text"]).rc_id, t["root_cause"], t["id"])
    def test_all_tickets_classify(self):
        for t in all_tickets():
            self.assertEqual(self.t.classify(t["text"]).rc_id, t["root_cause"], (t["id"], self.t.classify(t["text"]).scores))

class FallbackAgentTests(unittest.TestCase):
    def setUp(self):
        self.b = LocalFallbackBackend()
        dp = self.b.ensure_datapack("test-fallback")
        self.agent = OnceSolvedAgent(self.b, dp)
        import glob
        for p in sorted(glob.glob("data/kb/*.md")) or sorted(glob.glob(os.path.join(os.path.dirname(__file__),"..","data","kb","*.md"))):
            self.b.upload_kb_file(p, dp)
    def learn(self, rcid):
        t = next(x for x in learning_tickets() if x["root_cause"]==rcid)
        c = self.agent.draft_candidate(t)
        return c
    def test_approval_gate(self):
        c = self.learn("RC01")
        self.assertIsNone(self.agent.find_promoted_for("RC01"))
        self.agent.approve(c["memory_id"])
        self.assertIsNotNone(self.agent.find_promoted_for("RC01"))
    def test_reject_deletes(self):
        c = self.learn("RC02")
        self.agent.reject(c["memory_id"])
        self.assertIsNone(self.agent.find_promoted_for("RC02"))
    def test_spanish_reuse_cites_english(self):
        c = self.learn("RC03"); self.agent.approve(c["memory_id"])
        t = next(x for x in all_tickets() if x["id"]=="T03-REPEAT-ES")
        tr = self.agent.solve(t, use_memory=True)
        self.assertEqual(tr["decision"], "reuse_memory")
        self.assertEqual(tr["citation"]["root_cause"], "RC03")
        self.assertIn("top up the difference", tr["answer"].lower())
    def test_lookalike_no_wrong_reuse(self):
        c = self.learn("RC01"); self.agent.approve(c["memory_id"])
        t = next(x for x in all_tickets() if x["id"]=="LA03")
        tr = self.agent.solve(t, use_memory=True)
        self.assertNotEqual(tr["decision"], "reuse_memory")
        self.assertEqual(tr["triage_rc"], "RC02")
        self.assertIn("RC01", tr["wrong_reuse_avoided_rcs"])
    def test_backend_labelled(self):
        self.assertEqual(self.b.name, "local_fallback_not_meko")

if __name__ == "__main__":
    unittest.main()
