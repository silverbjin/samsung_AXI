"""Pure contract tests: no WSL spoofing in a real process, no control."""
import os,sys,unittest,ast,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_arch_owner_observation import check_observation,expected_receipt,FLAGS,FORBIDDEN
PIN="a"*40;RUN="20261201T000000Z-1"
def env(mode="off"):
    return dict(WSL_DISTRO_NAME="Ubuntu-24.04",DISPLAY=":0",SMARTDISH_E_SOURCE_SHA=PIN,
      SMARTDISH_E_OWNER_RELEASE_SHA=PIN,SMARTDISH_E_OWNER_PRODUCT_RUN=RUN,GZ_PARTITION="smartdish_a04_owner_"+RUN,
      SMARTDISH_E_MODEL_MODE=mode,SMARTDISH_E_OWNER_CONSENT={"off":"YES-E-OFF-TEST-GO","fixture":"YES-E-INTEGRATION-TEST-GO","private":"YES-E-PRODUCT-GO"}[mode],
      SMARTDISH_E_SESSION_TOKEN="smartdish-e-owner-"+RUN,ROS_DOMAIN_ID="80",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",**{k:"1" for k in FLAGS})
class T(unittest.TestCase):
 def test_three_modes(self):
    for mode in ("off","fixture","private"):
        self.assertEqual(check_observation(env(mode),"WSL2-microsoft",True,PIN,RUN),expected_receipt(PIN,RUN,mode))
 def test_conflicting_env(self):
    for mode in ("off","fixture","private"):
      for k in FORBIDDEN:
        with self.subTest(mode=mode,key=k),self.assertRaises(RuntimeError):check_observation(env(mode)|{k:"1"},"WSL2-microsoft",True,PIN,RUN)
 def test_missing_flags_or_token(self):
    for k in (*FLAGS,"SMARTDISH_E_SESSION_TOKEN","SMARTDISH_E_OWNER_RELEASE_SHA","ROS_AUTOMATIC_DISCOVERY_RANGE","SMARTDISH_E_OWNER_CONSENT"):
      with self.assertRaises(RuntimeError):check_observation(env()|{k:""},"WSL2-microsoft",True,PIN,RUN)
 def test_isolated_scope(self):
    for kwargs in (dict(container=True),dict(preaccept=True),dict(nominal=False)):
      with self.assertRaises(RuntimeError):check_observation(env(),"WSL2-microsoft",True,PIN,RUN,**kwargs)
    for kernel,tty in (("Linux",True),("WSL2-microsoft",False)):
      with self.assertRaises(RuntimeError):check_observation(env(),kernel,tty,PIN,RUN)
 def test_domain_range(self):
    for v in ("0","180","999","-1","bad"):
      with self.assertRaises(RuntimeError):check_observation(env()|{"ROS_DOMAIN_ID":v},"WSL2-microsoft",True,PIN,RUN)
 def test_owner_pin_all_execution_modes(self):
    for mode in ("--run","--preflight","--integration-test","--off-test"):
      for file,key in (("smartdish_e_product_owner_bootstrap.sh","SMARTDISH_E_BOOTSTRAP_SHA"),("smartdish_e_product_owner_once.sh","SMARTDISH_E_SOURCE_SHA")):
        p=subprocess.run(["bash",str(ROOT/"scripts"/file),mode],env=os.environ|{key:PIN,"SMARTDISH_E_OWNER_RELEASE_SHA":"b"*40},capture_output=True,text=True)
        self.assertEqual(p.returncode,2);self.assertIn("EXPLICIT",p.stdout)
 def test_owner_code_no_command_publish(self):
    for name in ("smartdish_e_arch_owner_observation.py","smartdish_e_arch_owner_manifest.py","smartdish_e_arch_owner_review.py"):
      s=(ROOT/"scripts"/name).read_text();self.assertNotIn("create_publisher(",s);self.assertNotIn("send_goal_async(",s)
if __name__=="__main__":unittest.main()
