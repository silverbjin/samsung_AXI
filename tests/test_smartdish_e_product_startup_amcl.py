import unittest,sys
from pathlib import Path
from concurrent.futures import Future
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_startup_amcl import StartupAmclUpdate
class T(unittest.TestCase):
 def setUp(self):
    self.r={};self.a=StartupAmclUpdate(self.r);self.calls=[];self.p=Future();self.u=Future();self.flags={"amcl":False,"tf":True,"stop":True,"graph":True}
 def tick(self,t=1.,fresh=True,probe_ready=True,update_ready=True,deadline=10.):
    def probe():self.calls.append("state");return self.p
    def update():self.calls.append("update");return self.u
    self.a.tick(self.flags,t,deadline,fresh=fresh,probe_ready=probe_ready,update_ready=update_ready,probe=probe,update=update)
 def active(self,id=3):self.p.set_result(SimpleNamespace(current_state=SimpleNamespace(id=id)))
 def test_red_green_only_actual_pose(self):
    self.tick();self.active();self.tick(2.);self.u.set_result(object());self.tick(3.)
    self.assertEqual(self.calls,["state","update"]);self.assertFalse(self.flags["amcl"])
    self.assertEqual(self.r["state"],"UPDATE_ACK_WAIT_REAL_POSE")
    self.tick(4.);self.flags["amcl"]=True;self.tick(5.)
    self.assertEqual(self.calls,["state","update"]);self.assertEqual(self.r["pose_observed_s"],5.)
 def test_original_green_no_calls(self):
    self.flags["amcl"]=True;self.tick();self.assertEqual(self.calls,[])
 def test_other_missing_or_stale(self):
    self.flags["tf"]=False;self.tick();self.flags["tf"]=True;self.tick(fresh=False);self.tick(probe_ready=False);self.tick(update_ready=False);self.tick(deadline=1.)
    self.assertEqual(self.calls,[])
 def test_inactive_no_update(self):
    self.tick();self.active(2);self.tick(2.);self.tick(3.);self.assertEqual(self.calls,["state"])
 def test_freshness_rechecked_after_probe(self):
    self.tick();self.active();self.tick(2.,fresh=False);self.assertEqual(self.calls,["state"]);self.tick(3.,deadline=3.);self.assertEqual(self.calls,["state"])
 def test_service_failure_no_retry(self):
    self.tick();self.active();self.tick(2.);self.u.set_exception(RuntimeError("failure"));self.tick(3.);self.tick(4.);self.assertEqual(self.calls,["state","update"]);self.assertEqual(self.r["state"],"SERVICE_ERROR")
if __name__=="__main__":unittest.main()
