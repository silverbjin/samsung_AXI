import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_additive_cancel_review import good_old
class T(unittest.TestCase):
    def test_old_guard_never_waived(self):
        a=dict(existing_motion_gate_and_witness_returned=True,graph_ok=True,scan_age_s=.1,odom_age_s=.1,
            graph=dict(cm_active=True,cmd_vel=[dict(name="collision_monitor")],cmd_vel_smoothed=[dict(name="velocity_smoother")],clock=[dict(name="clock")]))
        self.assertTrue(good_old(a))
        self.assertFalse(good_old(a|{"odom_age_s":.301}))
        self.assertFalse(good_old(a|{"existing_motion_gate_and_witness_returned":False}))
        self.assertFalse(good_old(a|{"graph":a["graph"]|{"cm_active":False}}))
if __name__=="__main__":unittest.main()
