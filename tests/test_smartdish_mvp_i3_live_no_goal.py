import sys,unittest,tempfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_mvp_i3_live_no_goal import *
from smartdish_mvp_i3_live_admission import prepare
PIN="a"*40;PARENT="b"*40;R="20261204T235500Z-306024";DIGEST=hashlib.sha256(b"bin").hexdigest()
class Tests(unittest.TestCase):
    def env(self):
        return {FLAG:"1","SMARTDISH_QW_P3_PHASE":"NO_GOAL","SMARTDISH_E_SOURCE_SHA":PIN,"SMARTDISH_E_OWNER_RELEASE_SHA":PIN,"SMARTDISH_E_OWNER_PRODUCT_RUN":R,"GZ_PARTITION":"smartdish_a04_owner_"+R,"SMARTDISH_E_MODEL_MODE":"off","ROS_AUTOMATIC_DISCOVERY_RANGE":"LOCALHOST","WSL_DISTRO_NAME":"Ubuntu-24.04","ROS_DOMAIN_ID":"100"}
    def rows(self):
        prior=prepare(ROOT);l=json.loads((ROOT/LEDGER).read_bytes())
        c=dict(id="i3-stationary-test",run_id=R,tested_source_sha=PARENT,scope=SCOPE,motion_authorized=False)
        l["next"]=dict(status="MVP_I3_LIVE_NO_GOAL_CLAIMED",claim=c,job=None)
        row=dict(scope=SCOPE,tested_source_sha=PARENT,run_id=R,claim_id=c["id"],component_conclusion="success",component_artifact_verified=True,component_run=1,component_receipt_sha256="c"*64,isolated_review_sha256=COMBINED,offline_parity_sha256=PARITY_RESULT,mppi_batch=1500,depth=16,settle_s=.25,duration_s=30,native_binary_sha256=DIGEST,local_dispatch_authorized=True,motion_authorized=False,product_acceptance=False,owner_acceptance="HOLD")
        return row,l,prior
    def test_default_off(self):self.assertIsNone(admit({},PIN,R))
    def test_stationary(self):
        check_env(self.env(),PIN,R);r=check_release(*self.rows(),PIN,R,PARENT);self.assertFalse(r["motion_authorized"]);self.assertEqual(r["depth"],16)
    def test_route_denied(self):
        e=self.env();e["SMARTDISH_QW_P3_PHASE"]="ROUTE"
        with self.assertRaisesRegex(ValueError,"FLAG"):check_env(e,PIN,R)
    def test_old_p4_denied(self):
        e=self.env();e["SMARTDISH_P4_NATIVE_MODE"]="B_NATIVE"
        with self.assertRaisesRegex(ValueError,"FLAG"):check_env(e,PIN,R)
    def test_diagnostic_depth_denied(self):
        e=self.env();e["SMARTDISH_MVP_I3_DIAGNOSTIC_DEPTH"]="16"
        with self.assertRaisesRegex(ValueError,"FLAG"):check_env(e,PIN,R)
    def test_wrong_domain(self):
        e=self.env();e["ROS_DOMAIN_ID"]="231"
        with self.assertRaisesRegex(ValueError,"ENV_SCOPE"):check_env(e,PIN,R)
    def test_release_motion_denied(self):
        row,l,p=self.rows();row["motion_authorized"]=True
        with self.assertRaisesRegex(ValueError,"AUTHORITY"):check_release(row,l,p,PIN,R,PARENT)
    def test_claim_drift(self):
        row,l,p=self.rows();l["next"]["claim"]["id"]="other"
        with self.assertRaisesRegex(ValueError,"CLAIM"):check_release(row,l,p,PIN,R,PARENT)
    def test_old_depth_denied(self):
        row,l,p=self.rows();row["depth"]=5
        with self.assertRaisesRegex(ValueError,"PROFILE"):check_release(row,l,p,PIN,R,PARENT)
    def test_binary(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"binary";p.write_bytes(b"bin")
            self.assertEqual(require_binary(p,{"native_binary_sha256":DIGEST}),p);p.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError,"BINARY_SHA"):require_binary(p,{"native_binary_sha256":DIGEST})
if __name__=="__main__":unittest.main()
