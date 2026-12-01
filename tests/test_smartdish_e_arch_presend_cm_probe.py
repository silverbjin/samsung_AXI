import sys,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_presend_cm_probe import PreSendCmProbe
from copy import deepcopy
D=dict(phase="PREPARED",ready_shadow=True,actual_uuid=None,fault=None,request=dict(leg="TO_TABLE"))
F=dict(nav_active=False,goal_count=0,stationary=True)
G=dict(cm_active=True)
class T(unittest.TestCase):
    def setup(self,success=True):
        calls=[];rows=[]
        def call():
            calls.append(1);return SimpleNamespace(done=lambda:True,result=lambda:SimpleNamespace(success=success))
        return PreSendCmProbe(call,lambda r:rows.append(deepcopy(r)),clock=lambda:1),calls,rows
    def test_no_send_and_one_transition(self):
        p,c,r=self.setup()
        self.assertFalse(p.tick(D|{"ready_shadow":False},F,G));self.assertFalse(c)
        self.assertFalse(p.tick(D,F,G));self.assertFalse(p.tick(D,F,G))
        self.assertEqual(c,[1]);self.assertTrue(r[-1]["response"]["success"])
    def test_reject_moving_or_active(self):
        for facts in (F|{"nav_active":True},F|{"goal_count":1},F|{"stationary":False}):
            p,c,r=self.setup()
            with self.assertRaises(RuntimeError):p.tick(D,facts,G)
            self.assertFalse(c)
    def test_transition_rejected(self):
        p,c,r=self.setup(False)
        with self.assertRaises(RuntimeError):p.tick(D,F,G)
        self.assertFalse(r[-1]["response"]["success"])
if __name__=="__main__":unittest.main()
