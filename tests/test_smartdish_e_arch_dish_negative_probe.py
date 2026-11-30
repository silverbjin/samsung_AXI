import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_dish_negative_probe import command,NAME,admit,DishNegativeProbe
P=dict(name=NAME,sim_ns=1,xyz=[1.,2.,.5],q=[0.,0.,0.,1.],steady_s=1.)
class T(unittest.TestCase):
    def test_exact_entity_and_actual_service(self):
        c=command([1,2,3],P);self.assertEqual(c[3],"/world/restaurant/set_pose")
        self.assertIn("id: 3",c[-1]);self.assertIn("z: 0.65",c[-1]);self.assertEqual(c[5],"gz.msgs.Pose")
    def test_reject_invalid(self):
        for ids,p in [([1,2,2],P),([1,2,3],P|{"name":"waffle_pi"}),([1,2,3],P|{"q":[0.,0.,0.,0.]}),([1,2,3],P|{"xyz":[float("nan"),2.,.5]})]:
            with self.assertRaises(ValueError):command(ids,p)
    def test_owner_denied(self):
        with patch.dict(os.environ,{"WSL_DISTRO_NAME":"Ubuntu"},clear=True):
            self.assertFalse(admit())
            with self.assertRaises(RuntimeError):DishNegativeProbe(".")
if __name__=="__main__":unittest.main()
