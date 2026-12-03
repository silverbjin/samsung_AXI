import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_copilot_worker import *
class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.plan=dict(repository=REPO,branch=BRANCH,activation=False)
        self.policy=dict(schema=1,activation=False,approved_contracts=[])
        self.pin="a"*40
    def test_hold(self):
        r=admit_worker(self.plan,self.policy,self.pin,self.pin,REPO,BRANCH)
        self.assertEqual(r["status"],"HOLD_NO_APPROVED_REPAIR_CONTRACT")
        self.assertEqual(r["ai_calls"],0);self.assertFalse(r["paid_fallback"])
    def test_active_rejected(self):
        self.plan["activation"]=True
        with self.assertRaisesRegex(ValueError,"INACTIVE_ONLY"):
            admit_worker(self.plan,self.policy,self.pin,self.pin,REPO,BRANCH)
    def test_stale(self):
        with self.assertRaisesRegex(ValueError,"WORKER_IDENTITY"):
            admit_worker(self.plan,self.policy,self.pin,"b"*40,REPO,BRANCH)
    def test_wrong_branch(self):
        with self.assertRaisesRegex(ValueError,"WORKER_IDENTITY"):
            admit_worker(self.plan,self.policy,self.pin,self.pin,REPO,"main")
    def test_cli_contract(self):
        c=command_contract("fixture")
        self.assertEqual(c[:4],["timeout","240","copilot","-p"])
        self.assertIn("--available-tools=view,grep,glob",c)
        self.assertIn("--allow-tool=read",c);self.assertIn("--max-ai-credits=30",c)
        self.assertNotIn("--allow-all-tools",c)
    def test_prompt_bound(self):
        with self.assertRaisesRegex(ValueError,"PROMPT_SIZE"):command_contract("x"*65537)
