import sys,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_owner_ecm_diag import selected,check,release,FLAG,RELEASE
class OwnerDiagTest(unittest.TestCase):
    def test_default_and_conflicts(self):
        self.assertFalse(selected({}))
        self.assertTrue(selected({FLAG:"1"}))
        for extra in ({"SMARTDISH_E_MVP_PROFILE":"MVP_LIGHT"},{"SMARTDISH_E_MVP_QA_COMPACT":"1"},{"SMARTDISH_E_SENTINELX_DEV_OFF":"1"},{"SMARTDISH_QW_P3_PHASE":"ROUTE"}):
            with self.assertRaisesRegex(ValueError,"FLAG"):selected({FLAG:"1",**extra})
    def test_scope_and_probe(self):
        owner={"off":True,"fixture":False,"checkpoint":None};kw=dict(product=True,ai_off=True,p3=False,fixture=False,container=False)
        env={FLAG:"1","SMARTDISH_E_PERF_NATIVE":"1","SMARTDISH_E_RTF80_MEASURE":"1"}
        with patch("smartdish_e_perf_owner_admission.check_candidate",return_value={"mode":"off"}):
            self.assertTrue(check(env,"Microsoft",True,owner,**kw))
            for d in ({"ai_off":False},{"p3":True},{"fixture":True},{"container":True},{"product":False}):
                with self.assertRaisesRegex(ValueError,"SCOPE"):check(env,"Microsoft",True,owner,**(kw|d))
            with self.assertRaisesRegex(ValueError,"PROBE"):check({FLAG:"1"},"Microsoft",True,owner,**kw)
    def test_named_delegation(self):
        from smartdish_e_sentinelx_off_profile import profile
        env={FLAG:"1","SMARTDISH_E_SENTINELX_DEV_OFF":"1","SMARTDISH_E_SENTINELX_OFF_PROFILE":"MVP_ECM_DIAG"}
        self.assertTrue(selected(env));self.assertEqual(profile(env),"MVP_ECM_DIAG")
        for k in ("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER","SMARTDISH_E_MVP_QA_COMPACT","SMARTDISH_QW_P3_PHASE"):
            with self.assertRaises(ValueError):profile(env|{k:"1"})
        with self.assertRaises(RuntimeError):profile({"SMARTDISH_E_SENTINELX_OFF_PROFILE":"MVP_ECM_DIAG"})
    def test_integrated_exact_flags(self):
        from smartdish_mvp_owner_ecm_diag import INTEGRATED,OPT_FLAGS
        from smartdish_e_sentinelx_off_profile import profile
        env={FLAG:"1","SMARTDISH_E_SENTINELX_DEV_OFF":"1","SMARTDISH_E_SENTINELX_OFF_PROFILE":INTEGRATED,**OPT_FLAGS}
        self.assertEqual(profile(env),INTEGRATED)
        for k in OPT_FLAGS:
            with self.assertRaises(ValueError):profile({a:b for a,b in env.items() if a!=k})
        for k in ("SMARTDISH_QW_P4_FACTOR","SMARTDISH_P4_NATIVE_MODE","SMARTDISH_E_RTF06_TF_INGRESS","SMARTDISH_E_MVP_QA_COMPACT","SMARTDISH_E_ARCH_CONTACT_NATIVE"):
            with self.assertRaises(ValueError):profile(env|{k:"1"})
        with self.assertRaises(ValueError):profile(env|{"SMARTDISH_E_SENTINELX_OFF_PROFILE":"MVP_ECM_DIAG"})
    def test_release_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/RELEASE;p.parent.mkdir(parents=True);p.write_text(json.dumps({"status":"HOLD"}))
            with self.assertRaisesRegex(ValueError,"RELEASE_HOLD"):release(Path(d),"a"*40)
if __name__=="__main__":unittest.main()
