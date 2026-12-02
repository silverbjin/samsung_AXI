import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_rtf07_passive_rviz import requested,admit,prepare,render,verify,digest,FLAG
RAW=b"""Panels:
- Class: rviz_common/Displays
- Class: nav2_rviz_plugins/Selector
- Class: nav2_rviz_plugins/Navigation 2
Visualization Manager:
  Displays:
  - Class: rviz_default_plugins/RobotModel
  - Class: rviz_default_plugins/Map
  - Class: rviz_default_plugins/TF
  - Class: rviz_common/Group
    Displays:
    - Class: rviz_default_plugins/Path
    - Class: nav2_rviz_plugins/ParticleCloud
  Tools:
  - Class: rviz_default_plugins/MoveCamera
  - Class: rviz_default_plugins/SetInitialPose
  - Class: nav2_rviz_plugins/GoalTool
"""
class Test(unittest.TestCase):
    def test_default(self):self.assertFalse(requested({}))
    def test_bad_flag(self):
        with self.assertRaises(ValueError):requested({FLAG:"true"})
    def test_scope(self):
        with self.assertRaises(ValueError):admit(None,product=True,ai_off=True)
    def test_render(self):
        b,removed=render(RAW);self.assertIn(b"rviz_default_plugins/Path",b);self.assertNotIn(b"nav2_rviz_plugins",b);self.assertNotIn(b"SetInitialPose",b);self.assertEqual(len(removed),2)
    def test_drift(self):
        with self.assertRaises(ValueError):render(RAW.replace(b"nav2_rviz_plugins/Selector",b"rviz_common/Fake"))
    def test_custody(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);q=p/"static/launch_overlay";q.mkdir(parents=True);src=p/"installed";src.write_bytes(RAW)
            r=prepare(src,q);launch="{'rviz_config':'/example/passive.rviz'}";(q/"restaurant.launch.py").write_text(launch)
            e=dict(passive_rviz_requested=True,launch_argv=["gui:=true"],launch_overlay=dict(passive_rviz=r,restaurant=dict(generated_sha256=digest(launch.encode()))))
            self.assertEqual(verify(p,e,"off"),r);self.assertEqual(src.read_bytes(),RAW)
            (q/"passive.rviz").write_bytes(b"corrupt")
            with self.assertRaises(ValueError):verify(p,e,"off")
if __name__=="__main__":unittest.main()
