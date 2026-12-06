import copy
import os
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_mvp_off_acceptance_profile as p

class ProfileTests(unittest.TestCase):
    def fixture(self):
        r=copy.deepcopy(p.RELEASE_FIELDS)
        r["i3_route"]=p.ROUTE_FIELDS | {"claim_id":"historical"}
        r["i5_server_probe"]=dict(p.PROBE_FIELDS)
        c=copy.deepcopy(p.CLAIM_FIELDS) | {"id":"historical"}
        return r,{"next":{"status":"MVP_I3_C_I4_ROUTE_CLAIMED","claim":c}}
    def manual(self,env=None,**kwargs):
        if env is None:
            env={p.FLAG:p.PROFILE,"WSL_DISTRO_NAME":"Ubuntu-24.04","DISPLAY":":0"}
        return p.manual_request(env,**(dict(kernel="microsoft-standard-WSL2",tty=True,euid=1000)|kwargs))
    def test_exact_candidate_not_authority(self):
        m=p.historical_profile(*self.fixture())
        self.assertEqual(m["physics_step_ns"],2000000)
        self.assertEqual(m["solver_affinity"],[12,13])
        self.assertEqual(m["operator_scope"],"MANUAL_OWNER")
        self.assertFalse(m["launch_authorized"])
        self.assertFalse(m["product_acceptance"])
    def test_wrong_step(self):
        r,l=self.fixture();r["physics_step_ns"]=1000000
        with self.assertRaises(ValueError):p.historical_profile(r,l)
    def test_wrong_claim_step(self):
        r,l=self.fixture();l["next"]["claim"]["physics_step_ns"]=1000000
        with self.assertRaises(ValueError):p.historical_profile(r,l)
    def test_wrong_bridge(self):
        r,l=self.fixture();l["next"]["claim"]["bridge_partition"]="other"
        with self.assertRaises(ValueError):p.historical_profile(r,l)
    def test_wrong_affinity(self):
        r,l=self.fixture();l["next"]["claim"]["p02_solver_affinity"]=[12,13,14,15]
        with self.assertRaises(ValueError):p.historical_profile(r,l)
    def test_no_compact_qa(self):
        r,l=self.fixture();r["i3_route"]["detailed_ecm"]=False
        with self.assertRaises(ValueError):p.historical_profile(r,l)
    def test_no_relabel(self):
        r,l=self.fixture();r["product_acceptance"]=True
        with self.assertRaises(ValueError):p.historical_profile(r,l)
    def test_legacy_no_flag(self):
        self.assertFalse(self.manual({}))
    def test_manual_request_only(self):
        self.assertTrue(self.manual())
    def test_headless_or_root_denied(self):
        for kwargs in ({"tty":False},{"euid":0},{"kernel":"linux"}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):self.manual(**kwargs)
    def test_delegated_denied(self):
        for key in p.FORBIDDEN:
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.manual({p.FLAG:p.PROFILE,"WSL_DISTRO_NAME":"Ubuntu-24.04","DISPLAY":":0",key:"1"})
    def test_external_option_denied(self):
        for key,value in p.OPTIONS.items():
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.manual({p.FLAG:p.PROFILE,"WSL_DISTRO_NAME":"Ubuntu-24.04","DISPLAY":":0",key:value})
    def test_unknown_profile(self):
        with self.assertRaises(ValueError):
            self.manual({p.FLAG:"diagnostic","WSL_DISTRO_NAME":"Ubuntu-24.04","DISPLAY":":0"})
    def test_ci_denied(self):
        with self.assertRaises(ValueError):
            self.manual({p.FLAG:p.PROFILE,"WSL_DISTRO_NAME":"Ubuntu-24.04","DISPLAY":":0","CI":"true"})

    def test_owner_launcher_no_legacy_fallback(self):
        launcher=Path(__file__).resolve().parents[1]/"scripts/smartdish_e_product_owner_once.sh"
        for profile in (p.PROFILE,"","unknown"):
            for mode in ("--off-test","--run","--preflight","--integration-test"):
                with self.subTest(profile=profile,mode=mode):
                    env=dict(os.environ);env[p.FLAG]=profile
                    r=subprocess.run(["bash",str(launcher),mode],env=env,
                                     capture_output=True,text=True,timeout=5)
                    self.assertEqual(r.returncode,2)
                    self.assertEqual(r.stdout.strip(),"MVP_OFF_ACCEPTANCE_RUNTIME_NOT_RELEASED")
