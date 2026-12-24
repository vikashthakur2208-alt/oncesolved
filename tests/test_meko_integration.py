import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from oncesolved.agent import OnceSolvedAgent
from oncesolved.backends import MekoBackend

@unittest.skipUnless(os.environ.get("MEKO_INTEGRATION")=="1", "set MEKO_INTEGRATION=1 with a running local Meko")
class MekoIntegrationTests(unittest.TestCase):
    def test_real_meko_loop(self):
        backend = MekoBackend()
        dp = backend.ensure_datapack("OnceSolved IntegrationTest")
        agent = OnceSolvedAgent(backend, dp)
        self.assertEqual(backend.name, "meko")
        cand = agent.draft_candidate({"id":"TEST-LEARN","text":"I was charged but no order, and I never got an order confirmation."})
        self.assertIsNone(agent.find_promoted_for("RC01"))
        agent.approve(cand["memory_id"])
        self.assertIsNotNone(agent.find_promoted_for("RC01"))
        tr = agent.solve({"id":"TEST-ES","language":"es","text":"Hola, me cobraron pero sin pedido y no tengo confirmación de pedido."}, use_memory=True)
        self.assertEqual(tr["backend"], "meko")
        self.assertEqual(tr["decision"], "reuse_memory", tr)
        desc = backend.describe(dp)
        self.assertGreaterEqual(desc.get("collective_memory_count", 0), 1)

if __name__ == "__main__":
    unittest.main()
