import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_contact_admission import check_owner_scope,requested,FLAG,OWNER_FLAG
from smartdish_e_perf_owner_admission import FLAGS
from smartdish_e_arch_owner_observation import FLAGS as OBS
PIN="a"*40;RUN="20261201T010000Z-123"
def env():
    e=dict(WSL_DISTRO_NAME="Ubuntu-24.04",DISPLAY=":0",SMARTDISH_E_SOURCE_SHA=PIN,SMARTDISH_E_OWNER_RELEASE_SHA=PIN,SMARTDISH_E_OWNER_PRODUCT_RUN=RUN,GZ_PARTITION="smartdish_a04_owner_"+RUN,SMARTDISH_E_SESSION_TOKEN="smartdish-e-owner-"+RUN,ROS_DOMAIN_ID="100",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",SMARTDISH_E_MODEL_MODE="off",SMARTDISH_E_OWNER_CONSENT="YES-E-OFF-TEST-GO",SMARTDISH_E_PERF_PROFILE="ACCEPT",SMARTDISH_E_RTF80_MEASURE="1")
    e.update(dict.fromkeys(FLAGS+OBS+(OWNER_FLAG,),"1"));return e
class Tests(unittest.TestCase):
    def test_owner(self):self.assertEqual(check_owner_scope(env(),"Microsoft WSL2",True,PIN,RUN)["mode"],"off")
    def test_exclusions(self):
        for k,v in ((FLAG,"1"),(OWNER_FLAG,"0"),("SMARTDISH_E_RTF80_MEASURE","0"),("SMARTDISH_E_MODEL_MODE","private"),("CI","true"),("SMARTDISH_E_OWNER_CONSENT","NO")):
            with self.assertRaises((RuntimeError,ValueError)):check_owner_scope(env()|{k:v},"Microsoft WSL2",True,PIN,RUN)
        for kernel,tty,container in (("Linux",True,False),("Microsoft",False,False),("Microsoft",True,True)):
            with self.assertRaises((RuntimeError,ValueError)):check_owner_scope(env(),kernel,tty,PIN,RUN,container=container)
    def test_flag(self):
        self.assertTrue(requested({OWNER_FLAG:"1"}));self.assertTrue(requested({FLAG:"1"}));self.assertFalse(requested({}))
        with self.assertRaises(ValueError):requested({FLAG:"1",OWNER_FLAG:"1"})
if __name__=="__main__":unittest.main()
