import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_gui_rx_terminal import transition,CONTROLLER,REPO,WAIT,NEXT
class Tests(unittest.TestCase):
    def setUp(self):
        self.e=dict(event_id="e",job="j",claim_id="c",source_sha="s",release_sha="r",review_sha256="h",product_commit="p",next_preparation={"local_dispatch":False})
        self.p=dict(repository=REPO,branch=CONTROLLER,activation=False,mvp_runtime_lightweight=dict(next=WAIT,active_local_diagnostic=None,activation=False,dispatch_authorized=False,repair_authorized=False,i5_gui_rx_direct_job=dict(status="WAIT_TERMINAL_JOIN",job_id="j",claim_id="c",source_sha="s",release_sha="r")))
    def test_close(self):
        p,s=transition(self.p,self.e);self.assertEqual(s,"I5_GUI_RX_TERMINAL_CLOSED_NEXT_PREPARED");self.assertEqual(p["mvp_runtime_lightweight"]["next"],NEXT)
        q,s=transition(copy.deepcopy(p),self.e);self.assertEqual(s,"DUPLICATE_NOOP");self.assertEqual(p,q)
    def test_wrong_job(self):
        with self.assertRaisesRegex(ValueError,"GUI_ACTIVE"):transition(self.p,self.e|{"job":"wrong"})
    def test_conflict(self):
        p,_=transition(self.p,self.e)
        with self.assertRaisesRegex(ValueError,"GUI_CONFLICT"):transition(p,self.e|{"review_sha256":"different"})
if __name__=="__main__":unittest.main()
