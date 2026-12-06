import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_product_admission import *
class ProductAdmission(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]
        self.plan=json.loads((root/PLAN).read_text())
        self.product=json.loads((root/PRODUCT_PLAN).read_text())
        self.raw=(root/self.plan["product_b1_handoff"]["receipt_path"]).read_bytes()
        self.latest=copy.deepcopy(self.product);self.latest_plan=copy.deepcopy(self.plan)
        # Historical admission regression uses the immutable retired cohort, not the current ledger.
        self.plan.pop("product_batch_handoff",None)
        self.plan.pop("product_p4_handoff",None)
        p3=self.product["qw_to_return_payload_physics"]["p3"]
        self.r=copy.deepcopy(p3["previous_route_runtime_releases"][0]);p3["route_runtime_release"]=self.r
        p3.pop("final_diagnostic",None)
        self.product["next"]=dict(task=TASK,status="READY_P3_A1_EMPTY_ADMISSION",arm="A1_EMPTY",
            source_sha=self.plan["product_b1_handoff"]["runtime_sha"],claim=None,job=None)
    def go(self,busy=0):return evaluate(self.plan,self.product,self.raw,"a"*40,"b"*40,active_ci=busy)
    def test_actual_pinned_b1_fixture(self):
        j=self.go();self.assertEqual(j["status"],"READY_PRODUCT_OWNER_ADMISSION_REQUEST")
        self.assertEqual(j["request"]["arm"],"A1_EMPTY");self.assertEqual(j["ai_calls"],0)
        self.assertFalse(j["motion_authorized"]);self.assertFalse(j["dispatch_authorized"])
    def test_busy_ci(self):self.assertEqual(self.go(1)["status"],"WAIT_ACTIVE_PRODUCT_CI")
    def test_existing_claim(self):
        self.product["next"]["claim"]={"id":"existing"}
        self.assertEqual(self.go()["status"],"WAIT_EXISTING_PRODUCT_CLAIM")
    def test_existing_job(self):
        self.product["next"]["job"]="job_1";self.assertEqual(self.go()["status"],"WAIT_EXISTING_PRODUCT_CLAIM")
    def test_active_arm(self):
        self.r["active_arm"]={"arm":"A1_EMPTY"};self.assertEqual(self.go()["status"],"WAIT_EXISTING_PRODUCT_CLAIM")
    def test_wrong_arm(self):
        self.product["next"]["arm"]="B1_LOADED";self.assertEqual(self.go()["status"],"HOLD_PRODUCT_STAGE_NOT_READY")
    def test_receipt_tamper(self):
        self.raw+=b" "
        with self.assertRaisesRegex(ValueError,"RECEIPT_HASH"):self.go()
    def test_missing_claim_close(self):
        self.r["completed_arms"][0]["claim_status"]="HOLD"
        with self.assertRaisesRegex(ValueError,"B1_CLAIM"):self.go()
    def test_b1_duplicate(self):
        self.r["joined_arms"].append(copy.deepcopy(self.r["joined_arms"][0]))
        with self.assertRaisesRegex(ValueError,"ARM_ORDER"):self.go()
    def test_unsafe_contract(self):
        self.product["qw_to_return_payload_physics"]["frozen"].remove("SAFETY_CONTRACT")
        with self.assertRaisesRegex(ValueError,"PRODUCT_POLICY"):self.go()
    def test_runtime_drift(self):
        self.r["source_sha"]="c"*40
        with self.assertRaisesRegex(ValueError,"RELEASE"):self.go()
    def test_receipt_route_conflict(self):
        self.r["joined_arms"][0]["route"]["length_m"]=1
        with self.assertRaisesRegex(ValueError,"B1_JOIN"):self.go()

    def test_actual_latest_frozen_handoff(self):
        j=evaluate(self.latest_plan,self.latest,b"","a"*40,"b"*40,active_ci=0)
        self.assertEqual(j["status"],"WAIT_P4_EXISTING_PRODUCT_CLAIM_TERMINAL_JOIN");self.assertEqual(j["joined_count"],3)
        self.assertEqual(j["p4_job"],"job_db1d16176dd8")
        self.assertTrue(j["p3_frozen"]);self.assertNotIn("request",j);self.assertFalse(j["dispatch_authorized"])
    def test_p4_mismatched_claim_no_dispatch(self):
        self.latest["next"]["claim"]["id"]="wrong"
        j=evaluate(self.latest_plan,self.latest,b"","a"*40,"b"*40,active_ci=0)
        self.assertEqual(j["status"],"HOLD_P4_PRODUCT_OWNER_HANDOFF_REFRESH_REQUIRED")
        self.assertFalse(j["dispatch_authorized"])
    def test_p4_no_owner_authorization_no_dispatch(self):
        del self.latest_plan["product_p4_handoff"]
        j=evaluate(self.latest_plan,self.latest,b"","a"*40,"b"*40,active_ci=0)
        self.assertEqual(j["status"],HANDOFF_HOLD)
    def test_old_plan_cannot_launch_current_frozen_product(self):
        j=evaluate(self.plan,self.latest,b"","a"*40,"b"*40,active_ci=0)
        self.assertEqual(j["status"],HANDOFF_HOLD);self.assertNotIn("request",j)
    def test_sticky_freeze_prevents_stale_a1_request(self):
        j=evaluate(self.latest_plan,self.product,b"","a"*40,"b"*40,active_ci=0)
        self.assertEqual(j["status"],HANDOFF_HOLD);self.assertNotIn("request",j)
