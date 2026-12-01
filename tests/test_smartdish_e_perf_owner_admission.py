import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_owner_admission import check_candidate,FLAGS
from smartdish_e_arch_owner_observation import FLAGS as OBS
PIN="a"*40;RUN="20261201T010000Z-123"
def env(mode="off"):
    e=dict(WSL_DISTRO_NAME="Ubuntu-24.04",DISPLAY=":0",SMARTDISH_E_SOURCE_SHA=PIN,SMARTDISH_E_OWNER_RELEASE_SHA=PIN,SMARTDISH_E_OWNER_PRODUCT_RUN=RUN,GZ_PARTITION="smartdish_a04_owner_"+RUN,SMARTDISH_E_SESSION_TOKEN="smartdish-e-owner-"+RUN,ROS_DOMAIN_ID="100",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",SMARTDISH_E_MODEL_MODE=mode,SMARTDISH_E_OWNER_CONSENT={"off":"YES-E-OFF-TEST-GO","fixture":"YES-E-INTEGRATION-TEST-GO","private":"YES-E-PRODUCT-GO"}[mode],SMARTDISH_E_PERF_PROFILE="ACCEPT")
    e.update(dict.fromkeys(FLAGS+OBS,"1"));return e
def owner(mode="off"):return dict(pin=PIN,run_id=RUN,off=mode=="off",fixture=mode=="fixture")
class Owner(unittest.TestCase):
    def test_three_modes(self):
        for m in ("off","fixture","private"):self.assertEqual(check_candidate(env(m),"Microsoft WSL2",True,owner(m),product=True)["mode"],m)
    def test_scope(self):
        for k,v in (("GITHUB_ACTIONS","true"),("CI","true"),("SMARTDISH_E_ARCH_CONTACT_NATIVE","1"),("SMARTDISH_E_PERF_PROFILE","DEV"),("SMARTDISH_E_PERF_POSE_BRACKET","0"),("SMARTDISH_E_OWNER_CONSENT","NO"),("SMARTDISH_E_SESSION_TOKEN","wrong")):
            e=env();e[k]=v
            with self.assertRaises((ValueError,RuntimeError)):check_candidate(e,"Microsoft WSL2",True,owner(),product=True)
    def test_container_and_tty(self):
        for kernel,tty,container in (("Linux",True,False),("Microsoft",False,False),("Microsoft",True,True)):
            with self.assertRaises((ValueError,RuntimeError)):check_candidate(env(),kernel,tty,owner(),product=True,container=container)
    def test_mode_mismatch(self):
        with self.assertRaises(ValueError):check_candidate(env("off"),"Microsoft",True,owner("fixture"),product=True)
if __name__=="__main__":unittest.main()
