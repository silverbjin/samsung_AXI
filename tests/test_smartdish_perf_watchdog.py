import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_perf_watchdog import plan,PROD
class Watchdog(unittest.TestCase):
    def setUp(self):
        self.s=dict(branch=PROD,motion_authorization="NONE",completed={},next_task="PERF06_INTEGRATION")
    def test_active(self):self.assertEqual(plan(self.s,{"status":"in_progress","conclusion":None}),"KEEP_ACTIVE")
    def test_restart(self):
        for v in ("failure","timed_out","cancelled","success"):
            self.assertEqual(plan(self.s,{"status":"completed","conclusion":v}),"RECOVER_CHECKPOINT")
    def test_blocked(self):
        self.s["goal"]={"result":"NO_NEW_ADMISSIBLE_REPAIR"}
        self.assertEqual(plan(self.s,{"status":"completed","conclusion":"success"}),"STOP_EVIDENCE_BLOCKED")
    def test_goal_no_restart(self):
        self.s.update(goal={"result":"GOAL_PASS","product_run":1},completed={"PERF06_INTEGRATION":{"run_id":1}},next_task="PERF07_COMPACT")
        self.assertEqual(plan(self.s,{"status":"completed","conclusion":"success"}),"STOP_GOAL_PASS")
    def test_invalid_seal(self):
        self.s["goal"]={"result":"GOAL_PASS","product_run":1}
        with self.assertRaises((KeyError,ValueError)):plan(self.s,{"status":"completed","conclusion":"success"})
if __name__=="__main__":unittest.main()
