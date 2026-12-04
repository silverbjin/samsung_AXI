import sys,unittest,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_rtf06_product_ingress import requested,admit,check,seal,audit,FLAG
class Fake:
    def __init__(self,fail=False):self.fail=fail
    def check(self):
        if self.fail:raise RuntimeError("TF_INGRESS_FAILED")
    def close(self):return dict(thread_joined=True,error=None,motion_authorization="NONE")
class TestIngress(unittest.TestCase):
    def test_default(self):self.assertFalse(requested({}))
    def test_bad_flag(self):
        with self.assertRaises(ValueError):requested({FLAG:"yes"})
    def test_no_prior(self):
        with self.assertRaises(ValueError):admit({FLAG:"1"},"a"*40,"123",owner=None,product=True,ai_off=True)
    def test_scope(self):
        with self.assertRaises(ValueError):admit({FLAG:"1","SMARTDISH_E_RTF05_OFFLINE_TF":"1"},"a"*40,"123",owner=None,product=False,ai_off=True)
    def test_sticky_fault(self):
        x=Fake(True)
        with self.assertRaises(RuntimeError):check(x)
        x.fail=False
        self.assertEqual(seal(x,"a"*40,"123",owner=False)["health_fault"],"TF_INGRESS_FAILED")
    def test_audit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"session";p.mkdir()
            r=seal(Fake(),"a"*40,"123",owner=False)
            e=dict(tf_ingress_requested=True,tf_ingress=r,first_error=None,ai_enabled=False,navigate_to_pose_goals_sent=3,moving=dict(nav_quiescent=True))
            (p/"tf_ingress_receipt.json").write_text(json.dumps(r));(p/"evidence.json").write_text(json.dumps(e))
            self.assertEqual(audit(d,"a"*40,"123",owner=False)["result"],"RTF06_ACTUAL_OFF_TF_INGRESS_PASS")
            r["error"]="broken";(p/"tf_ingress_receipt.json").write_text(json.dumps(r))
            with self.assertRaises(ValueError):audit(d,"a"*40,"123",owner=False)
if __name__=="__main__":unittest.main()
