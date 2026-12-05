import sys,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_mvp_i3_live_route import *
from smartdish_mvp_owner_ecm_diag import OPT_FLAGS
P="a"*40;H="b"*40;R="20261205T000000Z-306026"
class Tests(unittest.TestCase):
    def env(self):
        return {FLAG:"1","SMARTDISH_E_MVP_OWNER_ECM_DIAG":"1","SMARTDISH_E_SENTINELX_DEV_OFF":"1","SMARTDISH_E_SENTINELX_OFF_PROFILE":"MVP_LIGHT_INTEGRATED",**OPT_FLAGS}
    def rows(self):
        l=json.loads((ROOT/LEDGER).read_bytes());prior=prepare(ROOT)
        c=dict(id="route-fixture",scope=SCOPE,run_id=R,tested_source_sha=H,product_acceptance=False)
        l["next"]=dict(status="MVP_I3_C_I4_ROUTE_CLAIMED",claim=c,job=None)
        l["integrated_profile"]["native_ingress"]="STATIONARY_LIVE_PASS_FULL_ROUTE_PENDING"
        s=dict(claim_id=c["id"],stationary_review_sha256=STATIONARY,isolated_review_sha256=COMBINED,offline_parity_sha256=PARITY_RESULT,native_binary_sha256="c"*64,depth=16,settle_s=.25,detailed_ecm=True,teardown_policy="OWNER_20261205_GAZEBO_TEARDOWN_DIAGNOSTIC_ONLY")
        row=dict(tested_source_sha=H,run_id=R,scope=SCOPE,status="COMPONENT_QUALIFIED_EXPLICIT_DIAGNOSTIC_ONLY",component_conclusion="success",component_artifact_verified=True,component_run=1,component_receipt_sha256="d"*64,local_dispatch_authorized=True,product_acceptance=False,owner_acceptance="HOLD",strict_b="NOT_RUN",sentinelx_profile="MVP_LIGHT_INTEGRATED",optimization_flags=OPT_FLAGS.copy(),mppi_batch=1500,native_ingress="B_NATIVE_DEPTH16",odom_boundary="I1_SHARED_ORIGINAL_ODOM",i3_route=s)
        return row,l,prior
    def test_default(self):self.assertIsNone(admit_native({},P,R))
    def test_exact(self):
        self.assertTrue(requested(self.env()));self.assertEqual(check_release(*self.rows(),P,R,H)["depth"],16)
    def test_legacy_conflict(self):
        e=self.env();e["SMARTDISH_QW_P3_PHASE"]="ROUTE"
        with self.assertRaisesRegex(ValueError,"FLAG"):requested(e)
    def test_stationary_conflict(self):
        e=self.env();e["SMARTDISH_MVP_I3_LIVE_NO_GOAL"]="1"
        with self.assertRaisesRegex(ValueError,"FLAG"):requested(e)
    def test_missing_flag(self):
        e=self.env();e.pop("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER")
        with self.assertRaisesRegex(ValueError,"FLAG"):requested(e)
    def test_no_physical_evidence(self):
        row,l,p=self.rows();row["i3_route"]["detailed_ecm"]=False
        with self.assertRaisesRegex(ValueError,"PRIOR"):check_release(row,l,p,P,R,H)
    def test_no_stationary_pass(self):
        row,l,p=self.rows();l["integrated_profile"]["i3_preparation"]["stationary_wiring"]["actual"]["decision"]="HOLD"
        with self.assertRaisesRegex(ValueError,"STATIONARY"):check_release(row,l,p,P,R,H)
    def test_claim(self):
        row,l,p=self.rows();l["next"]["claim"]["id"]="bad"
        with self.assertRaisesRegex(ValueError,"CLAIM"):check_release(row,l,p,P,R,H)
    def test_promotion(self):
        row,l,p=self.rows();row["product_acceptance"]=True
        with self.assertRaisesRegex(ValueError,"AUTHORITY"):check_release(row,l,p,P,R,H)
    def test_env_not_consent(self):
        with self.assertRaisesRegex(ValueError,"ENV_ID|ENV_SCOPE"):admit(self.env(),P,R)
if __name__=="__main__":unittest.main()
