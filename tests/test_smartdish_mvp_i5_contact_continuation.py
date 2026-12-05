import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_contact_continuation import transition,seal,CONTROLLER,REPO,NEXT
class TestRecovery(unittest.TestCase):
    def setUp(self):
        self.p=dict(repository=REPO,branch=CONTROLLER,activation=False,mvp_runtime_lightweight=dict(activation=False,repair_authorized=False,dispatch_authorized=False,active_local_diagnostic=None,next=NEXT))
        self.e=dict(event_id="x",physical="HOLD",product_commit="p")
        self.r=dict(event_id="x",physical="HOLD")
    def test_post_commit_pre_ack_recovery(self):
        p,s=transition(self.p,self.e,"p",True);self.assertEqual(s,"I5_CONTACT_ASSEMBLY_MIRRORED")
        q,s=transition(copy.deepcopy(p),self.e,"p",True);self.assertEqual(s,"DUPLICATE_NOOP")
        q,s=seal(q,self.e,self.r);self.assertEqual(s,"I5_GUI_ADMISSION_PREPARATION_AUTO_EXECUTED")
        q2,s=transition(q,self.e,"p2",True);self.assertEqual(s,"DUPLICATE_NOOP")
        q2,s=seal(q2,self.e,self.r);self.assertEqual(s,"DUPLICATE_NOOP");self.assertEqual(q,q2)
    def test_changed_evidence(self):
        p,_=transition(self.p,self.e,"p",True)
        with self.assertRaisesRegex(ValueError,"CONTACT_CONFLICT"):transition(p,self.e,"p2",False)
    def test_new_stale(self):
        with self.assertRaisesRegex(ValueError,"CONTACT_ACTIVE"):transition(self.p,self.e,"p2",True)
if __name__=="__main__":unittest.main()
