import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_level5 import reconcile_plan,window,REPO,CONTROLLER
class TestLevel5(unittest.TestCase):
    def base(self):
        return dict(repository=REPO,branch=CONTROLLER,activation=False,next={"old":"P4"},mvp_runtime_lightweight={"active_product_ci":{"source_sha":"a"*40,"run_id":7}})
    def event(self):
        return dict(proof=dict(run_id=7,source_sha="a"*40,result="failure",first_fault="X"),receiver_run=8,receiver_receipt_sha256="b"*64,product_acceptance=False)
    def test_route_and_legacy(self):
        p=self.base();q,r=reconcile_plan(p,self.event());self.assertEqual(r,"HISTORY_FIRST_RAW_REVIEW");self.assertEqual(q["next"],p["next"]);self.assertNotIn("live_reconcile_journal",p["mvp_runtime_lightweight"])
        self.assertEqual(reconcile_plan(q,self.event())[1],"DUPLICATE_NOOP")
    def test_conflict(self):
        q,_=reconcile_plan(self.base(),self.event());e=self.event();e["receiver_receipt_sha256"]="c"*64
        with self.assertRaises(ValueError):reconcile_plan(q,e)
    def test_stale(self):
        e=self.event();e["proof"]["source_sha"]="d"*40
        with self.assertRaises(ValueError):reconcile_plan(self.base(),e)
    def test_green(self):
        e=self.event();e["proof"]["result"]="success";self.assertEqual(reconcile_plan(self.base(),e)[1],"NATIVE_RAW_QA")
    def test_gap(self):
        self.assertEqual(window([dict(steady_ns=1,sim_ns=10),dict(steady_ns=8,sim_ns=20)],5)["gap_ns"],7)
if __name__=="__main__":unittest.main()
