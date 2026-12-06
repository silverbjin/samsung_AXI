import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_terminal import transition,CONTROLLER,REPO,NEXT
class I5Tests(unittest.TestCase):
    def setUp(self):
        self.event=dict(event_id="x",independent_review_sha256="h",dispatch_authorized=False,product_acceptance=False,physical="HOLD")
        self.plan=dict(repository=REPO,branch=CONTROLLER,activation=False,mvp_runtime_lightweight=dict(activation=False,dispatch_authorized=False,repair_authorized=False,active_local_diagnostic=None,next=NEXT))
        self.product=dict(next=dict(status=NEXT,claim=None,job=None),integrated_profile=dict(i5=dict(dart_phase_attribution=dict(raw_review_sha256="h"))))
    def test_commit_after_product_sealed(self):
        p,r=transition(self.plan,self.event,self.product);self.assertEqual(r,"I5_DIRECT_REVIEW_MIRRORED");self.assertIsNone(self.plan["mvp_runtime_lightweight"].get("i5_diagnostic_journal"));self.assertEqual(p["mvp_runtime_lightweight"]["next"],NEXT)
    def test_restart_after_commit_before_ack(self):
        p,_=transition(self.plan,self.event,self.product);p2,r=transition(copy.deepcopy(p),self.event,self.product);self.assertEqual(p,p2);self.assertEqual(r,"DUPLICATE_NOOP")
    def test_conflict(self):
        p,_=transition(self.plan,self.event,self.product)
        with self.assertRaisesRegex(ValueError,"I5_EVENT_CONFLICT"):transition(p,self.event|dict(independent_review_sha256="new"),self.product)
    def test_stale_claim(self):
        self.product["next"]["claim"]={"id":"active"}
        with self.assertRaisesRegex(ValueError,"I5_STALE_PRODUCT"):transition(self.plan,self.event,self.product)
    def test_active_controller(self):
        self.plan["mvp_runtime_lightweight"]["active_local_diagnostic"]={"id":"active"}
        with self.assertRaisesRegex(ValueError,"I5_STALE_CONTROLLER"):transition(self.plan,self.event,self.product)
    def test_no_authority(self):
        with self.assertRaisesRegex(ValueError,"I5_NO_AUTHORITY"):transition(self.plan,self.event|dict(dispatch_authorized=True),self.product)
if __name__=="__main__":unittest.main()
