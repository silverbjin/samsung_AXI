import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_service")]
from smartdish_e_product_timing_policy import policy
from smartdish_service.product_recovery_fsm import RecoveryFSM,DEADLINES
class Tests(unittest.TestCase):
    def test_profiles(self):
        a=policy(owner_verified=False);b=policy(owner_verified=True)
        self.assertEqual((a.nav_wall_s,a.mission_wall_s,a.startup_phase_s,a.supervisor_wall_s),(240,650,45,950))
        self.assertEqual((b.nav_wall_s,b.mission_wall_s,b.startup_phase_s,b.supervisor_wall_s),(480,1600,90,1900))
        self.assertEqual(a.receipt()["safety_timing"],b.receipt()["safety_timing"])
        self.assertGreater(b.mission_wall_s,3*b.nav_wall_s)
        with self.assertRaises(ValueError):policy(owner_verified="true")
    def test_fsm_scope(self):
        self.assertEqual(RecoveryFSM().nav_timeout_s,120)
        self.assertEqual(RecoveryFSM(nav_timeout_s=240).nav_timeout_s,240)
        with self.assertRaises(ValueError):RecoveryFSM(nav_timeout_s=480)
        with self.assertRaises(ValueError):RecoveryFSM(nav_timeout_s=240,owner_wsl2_timing=True)
        self.assertEqual(RecoveryFSM(nav_timeout_s=480,owner_wsl2_timing=True).nav_timeout_s,480)
        self.assertEqual(DEADLINES,{"LOADING":20,"UNLOADING":20,"CAPTURING":5,"AI_CHECK":5,"NEEDS_CONFIRMATION":60,"CANCELING":15})
if __name__=="__main__":unittest.main()
