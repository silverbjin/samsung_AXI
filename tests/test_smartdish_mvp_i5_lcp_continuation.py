import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_lcp_continuation import transition,seal,CONTROLLER,REPO,NEXT
class Recovery(unittest.TestCase):
    def setUp(self):
        self.p=dict(repository=REPO,branch=CONTROLLER,activation=False,mvp_runtime_lightweight=dict(activation=False,repair_authorized=False,dispatch_authorized=False,active_local_diagnostic=None,next=NEXT))
        self.e=dict(event_id="x",physical="HOLD",dispatch_authorized=False,product_acceptance=False)
        self.r=dict(event_id="x",physical="HOLD")
    def test_receive_restart_next(self):
        p,state=transition(self.p,self.e);self.assertEqual(state,"I5_LCP_MIRRORED")
        p2,state=transition(copy.deepcopy(p),self.e);self.assertEqual(state,"DUPLICATE_NOOP")
        p3,state=seal(p2,self.e,self.r);self.assertEqual(state,"I5_BUDGET_AUTO_EXECUTED")
        p4,state=seal(copy.deepcopy(p3),self.e,self.r);self.assertEqual(state,"DUPLICATE_NOOP");self.assertEqual(p3,p4)
    def test_conflict(self):
        p,_=transition(self.p,self.e)
        with self.assertRaisesRegex(ValueError,"LCP_CONFLICT"):transition(p,self.e|dict(physical="PASS"))
    def test_no_authority(self):
        with self.assertRaisesRegex(ValueError,"LCP_SCOPE"):transition(self.p,self.e|dict(dispatch_authorized=True))
    def test_no_unjoined_next(self):
        with self.assertRaises(KeyError):seal(self.p,self.e,self.r)
if __name__=="__main__":unittest.main()
