import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_full_owner_terminal import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.e=dict(event_id="x",job="j",claim_id="c",run_id="r",source_sha="s",review_sha256="h",product_commit="p",next_preparation=dict(next_detail="NEXT"))
        self.p=dict(repository=REPO,branch=CONTROLLER,activation=False,mvp_runtime_lightweight=dict(next=WAIT,active_local_diagnostic=None,activation=False,dispatch_authorized=False,repair_authorized=False,i5_full_owner_direct_job=dict(status="WAIT_TERMINAL_JOIN",job_id="j",claim_id="c",run_id="r",source_sha="s")))
    def test_terminal(self):
        p,s=transition(self.p,self.e);self.assertEqual(s,"I5_FULL_OWNER_TERMINAL_CLOSED_NEXT_PREPARED");self.assertEqual(p["mvp_runtime_lightweight"]["next"],NEXT)
        q,s=transition(copy.deepcopy(p),self.e);self.assertEqual(s,"DUPLICATE_NOOP");self.assertEqual(q,p)
    def test_legacy_running_requires_sealed_exact_receipt(self):
        a=self.p["mvp_runtime_lightweight"]["i5_full_owner_direct_job"]
        a.update(status="RUNNING",closed=False,dispatch_authorized=False,product_acceptance=False)
        with self.assertRaisesRegex(ValueError,"I5_FULL_LEGACY_RECEIPT"):transition(self.p,self.e)
        e=dict(self.e,kind="i5_full_owner_terminal",dispatch_authorized=False,product_acceptance=False,review_sha256="a"*64,evidence_sha256="b"*64,product_commit="c"*40)
        p,state=transition(self.p,e);self.assertEqual(state,"I5_FULL_OWNER_TERMINAL_CLOSED_NEXT_PREPARED")
        self.assertTrue(p["mvp_runtime_lightweight"]["i5_full_owner_direct_job"]["closed"])
        self.assertEqual(transition(p,e),(p,"DUPLICATE_NOOP"))
        with self.assertRaisesRegex(ValueError,"I5_FULL_ACTIVE"):transition(self.p,dict(e,job="wrong"))
        a["dispatch_authorized"]=True
        with self.assertRaisesRegex(ValueError,"I5_FULL_LEGACY_RECEIPT"):transition(self.p,e)
    def test_wrong_job(self):
        with self.assertRaisesRegex(ValueError,"I5_FULL_ACTIVE"):transition(self.p,self.e|{"job":"wrong"})
    def test_conflict(self):
        p,_=transition(self.p,self.e)
        with self.assertRaisesRegex(ValueError,"I5_FULL_CONFLICT"):transition(p,self.e|{"review_sha256":"different"})
if __name__=="__main__":unittest.main()
