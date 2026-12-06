import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_live_gate import *
class LiveGate(unittest.TestCase):
    def setUp(self):
        self.plan=dict(repository=REPO,branch=BRANCH,activation=False,
            owner_cost_attestation=dict(status="OWNER_CONFIRMED_NO_CHARGE_AND_REMAINING_QUOTA",
            source="OWNER_CHAT",paid_fallback=False,independent_api_verified=False))
        self.product=dict(next=dict(status="READY_P3_B1_REVIEWER_SCHEMA_FIX_CI_JOIN",claim={"id":"B1"}),
            owner_acceptance="HOLD")
        self.policy=dict(schema=1,activation=False,approved_contracts=[])
    def evaluate(self):return evaluate(self.plan,self.product,self.policy,"a"*40,"b"*40)
    def test_owner_confirmation(self):
        r=self.evaluate();self.assertTrue(r["owner_cost_confirmed"]);self.assertFalse(r["independent_billing_api_verified"])
        self.assertNotIn("OWNER_COST_CONFIRMATION_REQUIRED",r["blockers"])
    def test_missing_confirmation(self):
        del self.plan["owner_cost_attestation"];self.assertIn("OWNER_COST_CONFIRMATION_REQUIRED",self.evaluate()["blockers"])
    def test_no_paid_fallback(self):
        self.plan["owner_cost_attestation"]["paid_fallback"]=True
        self.assertIn("OWNER_COST_CONFIRMATION_REQUIRED",self.evaluate()["blockers"])
    def test_claim(self):self.assertIn("PRODUCT_CLAIM_UNRESOLVED",self.evaluate()["blockers"])
    def test_empty_scope(self):self.assertIn("NO_APPROVED_UNRESOLVED_REPAIR_CONTRACT",self.evaluate()["blockers"])
    def test_no_implicit_permission(self):
        self.product["next"].pop("claim");self.policy.update(activation=True,approved_contracts=[{}])
        r=self.evaluate();self.assertFalse(r["dispatch_authorized"]);self.assertFalse(r["publication_authorized"]);self.assertEqual(r["ai_calls"],0)
    def test_active_plan_rejected(self):
        self.plan["activation"]=True
        with self.assertRaisesRegex(ValueError,"INACTIVE_ONLY"):self.evaluate()
    def test_wrong_repo(self):
        self.plan["repository"]="other/repo"
        with self.assertRaisesRegex(ValueError,"INACTIVE_ONLY"):self.evaluate()

    def test_goal_first_freeze_even_with_policy(self):
        self.product["next"]["status"]="HOLD_P3_FORMAL_BAAB_GOAL_FOCUSED_HANDOFF"
        self.product["next"]["claim"]=None;self.policy.update(activation=True,approved_contracts=[{}])
        r=self.evaluate();self.assertEqual(r["status"],HANDOFF_HOLD)
        self.assertFalse(r["dispatch_authorized"]);self.assertFalse(r["publication_authorized"])
