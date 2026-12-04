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
class I2AdmissionTest(unittest.TestCase):
    def test_default_no_implicit_1500(self):
        from smartdish_mvp_i2_mppi_profile import admission
        self.assertIsNone(admission({"mppi_batch":2000},None,None,None))
        with self.assertRaisesRegex(ValueError,"RELEASE_REQUIRED"):
            admission({"mppi_batch":1500},None,None,None)
    def test_release_requires_exact_reference_and_equivalence(self):
        import hashlib,shutil
        from smartdish_mvp_i2_mppi_profile import (admission,I2_SCOPE,BASELINE_SOURCE,BASELINE_RUN,
            BASELINE_ARCHIVE,BASELINE_PARAMS,CANDIDATE_PARAMS,BASELINE_PHYSICAL,CONFIG_PREFLIGHT,EQUIVALENCE_RECEIPT)
        pin="a"*40;tested="b"*40;run="20261204T100000Z-306030"
        row=dict(scope=I2_SCOPE,sentinelx_profile="MVP_LIGHT_INTEGRATED",run_id=run,local_dispatch_authorized=True,
                 product_acceptance=False,owner_acceptance="HOLD",strict_b="NOT_RUN",mppi_batch=1500,
                 native_ingress="HOLD_FULL_ROUTE",odom_boundary="I1_SHARED_ORIGINAL_ODOM",tested_source_sha=tested,
                 i2_mppi=dict(baseline_source_sha=BASELINE_SOURCE,baseline_run_id=BASELINE_RUN,
                     baseline_archive_sha256=BASELINE_ARCHIVE,baseline_params=BASELINE_PARAMS,
                     candidate_params=CANDIDATE_PARAMS,detailed_ecm=True,equivalence_receipt_sha256="0"*64))
        repo=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in (BASELINE_PHYSICAL,CONFIG_PREFLIGHT):
                dst=root/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(repo/name,dst)
            with self.assertRaisesRegex(ValueError,"EQUIVALENCE_MISSING"):
                admission(row,pin,run,root)
            # Synthetic proof tests binding only, never actual runtime equivalence.
            proof=dict(scope="MVP_I2_BASELINE_RUNTIME_EQUIVALENCE_ONLY",baseline_source_sha=BASELINE_SOURCE,
                       baseline_run_id=BASELINE_RUN,baseline_archive_sha256=BASELINE_ARCHIVE,
                       candidate_tested_source_sha=tested,decision="RUNTIME_EQUIVALENCE_VERIFIED",
                       observer_semantic_parity="PASS",observer_parity_receipt_sha256="c"*64,product_acceptance=False)
            dst=root/EQUIVALENCE_RECEIPT;dst.parent.mkdir(parents=True);dst.write_text(json.dumps(proof))
            row["i2_mppi"]["equivalence_receipt_sha256"]=hashlib.sha256(dst.read_bytes()).hexdigest()
            self.assertEqual(admission(row,pin,run,root)["scope"],I2_SCOPE)
            for patch_row in ({"local_dispatch_authorized":False},{"mppi_batch":2000},{"ecm_comparison":{}},
                              {"scope":"P3"},{"run_id":BASELINE_RUN},{"strict_b":"PASS"}):
                with self.assertRaises(ValueError):admission(row|patch_row,pin,run,root)
            dst.write_text(json.dumps(proof|{"candidate_tested_source_sha":"d"*40}))
            with self.assertRaisesRegex(ValueError,"EQUIVALENCE_SHA"):admission(row,pin,run,root)
            row["i2_mppi"]["equivalence_receipt_sha256"]=hashlib.sha256(dst.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,"EQUIVALENCE_HOLD"):admission(row,pin,run,root)
    def test_runtime_exact_config_and_live_batch(self):
        import smartdish_mvp_i2_mppi_profile as i2
        from test_smartdish_qw06_profile_candidate import base
        config=base();config["bt_navigator"]={"ros__parameters":{"default_nav_to_pose_bt_xml":"/a/bt.xml"}}
        recovery={"generated_path":"/a/bt.xml","generated_sha256":"b"*64}
        pin="a"*40;run="20261204T100000Z-306030"
        _,rec=i2.prepare(config,recovery,pin,run)
        with patch.object(i2,"BASELINE_PARAMS",rec["baseline_params"]),patch.object(i2,"CANDIDATE_PARAMS",rec["candidate_params"]):
            a=dict(scope=i2.I2_SCOPE,detailed_ecm=True,source_sha=pin,run_id=run,
                   baseline_params=rec["baseline_params"],candidate_params=rec["candidate_params"])
            c,r=i2.apply_runtime(config,recovery,a)
            self.assertEqual(i2.review_runtime(c,recovery,r,a,1500)["live"]["actual"],1500)
            with self.assertRaises(ValueError):i2.review_runtime(c,recovery,r,a,2000)
            config["collision_monitor"]["ros__parameters"]["enabled"]=False
            with self.assertRaises(ValueError):i2.apply_runtime(config,recovery,a)
if __name__=="__main__":unittest.main()
