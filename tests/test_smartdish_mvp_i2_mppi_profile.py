import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from test_smartdish_qw06_profile_candidate import base
from smartdish_mvp_i2_mppi_profile import prepare,review
class I2Tests(unittest.TestCase):
    def setUp(self):
        self.b=base();self.b["bt_navigator"]={"ros__parameters":{"default_nav_to_pose_bt_xml":"/a/bt.xml"}}
        self.r={"generated_path":"/a/bt.xml","generated_sha256":"b"*64}
        self.source="a"*40;self.run="20261204T055037Z-306003"
    def test_current_source_and_exact_profile(self):
        c,r=prepare(self.b,self.r,self.source,self.run)
        self.assertEqual(c["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"],1500)
        self.assertEqual(self.b["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"],2000)
        result=review(c,self.r,r,self.source,self.run,1500)
        self.assertEqual(result["physical_qa"],"NOT_RUN");self.assertFalse(result["product_acceptance"])
    def test_fail_closed_drift(self):
        c,r=prepare(self.b,self.r,self.source,self.run)
        for actual in (2000,1500.,True):
            with self.assertRaises(ValueError):review(c,self.r,r,self.source,self.run,actual)
        with self.assertRaises(ValueError):review(c,self.r,r,"c"*40,self.run,1500)
        c["collision_monitor"]["ros__parameters"]["enabled"]=False
        with self.assertRaises(ValueError):review(c,self.r,r,self.source,self.run,1500)
    def test_reject_legacy_or_unknown_identity(self):
        for source,run in (("main",self.run),(self.source,"old")):
            with self.assertRaisesRegex(ValueError,"IDENTITY"):prepare(self.b,self.r,source,run)
if __name__=="__main__":unittest.main()
