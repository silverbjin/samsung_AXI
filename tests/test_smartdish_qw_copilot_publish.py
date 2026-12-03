import sys,unittest,copy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_qw_copilot_publish import *
from smartdish_qw_copilot_scope import REPO,BRANCH,WORKFLOW,SCOPE,STAGE
class PublishTests(unittest.TestCase):
    def setUp(self):
        self.pin="a"*40;self.fault="FIXTURE_SCHEMA_READ"
        self.base='def transfer_identity(req,ack,nav,leg,source,run,receipt):\n    # fixture only\n    return ack["destination_id"] == nav["destination_id"]\n'
        self.good=self.base.replace('ack["destination_id"]','req["destination_id"]')
        self.contract=dict(contract_id="fixture",base_sha=self.pin,first_fault=self.fault,target_function=FUNCTION,
            before='ack["destination_id"]',after='req["destination_id"]',product_acceptance=False)
    def semantics(self,candidate=None,contract=None):
        return candidate_semantics(self.base,self.good if candidate is None else candidate,
            self.contract if contract is None else contract,self.pin,self.fault)
    def test_empty_policy(self):
        p=load_policy((ROOT/".github/smartdish/qw_copilot/repair_contracts.json").read_text())
        self.assertEqual(static_admission(p)["ai_calls"],0)
    def test_policy_activation_denied(self):
        with self.assertRaisesRegex(ValueError,"POLICY_NOT_INACTIVE"):load_policy('{"schema":1,"activation":true,"approved_contracts":[]}')
    def test_exact_rewrite(self):
        self.assertFalse(self.semantics()["publication_authorized"])
    def test_unrelated_comment(self):
        with self.assertRaisesRegex(ValueError,"UNAUTHORIZED_SOURCE_CHANGE"):self.semantics(self.good.replace("fixture only","new instruction"))
    def test_safety_weaken(self):
        with self.assertRaisesRegex(ValueError,"UNAUTHORIZED_SOURCE_CHANGE"):self.semantics(self.good.replace('req["destination_id"] == nav["destination_id"]','True'))
    def test_new_import(self):
        with self.assertRaisesRegex(ValueError,"UNAUTHORIZED_SOURCE_CHANGE"):self.semantics("import os\n"+self.good)
    def test_fault_mismatch(self):
        with self.assertRaisesRegex(ValueError,"FAULT_BINDING"):self.semantics(contract=dict(self.contract,first_fault="OTHER"))
    def test_key_change(self):
        with self.assertRaisesRegex(ValueError,"SCHEMA_CHANGE"):self.semantics(contract=dict(self.contract,after='req["goal_uuid"]'))
    def test_call_denied(self):
        with self.assertRaisesRegex(ValueError,"SCHEMA_READ"):self.semantics(contract=dict(self.contract,after="eval('x')"))
    def test_tautology(self):
        c=dict(self.contract,after='nav["destination_id"]')
        with self.assertRaisesRegex(ValueError,"TAUTOLOGY"):self.semantics(self.base.replace(c["before"],c["after"]),c)
    def test_patch_hold(self):
        r={k:"reason" for k in FIELDS};r.update(status="HOLD",patch="")
        self.assertEqual(strict_qw_patch(r),"HOLD")
    def test_patch_wrong_path(self):
        r={k:"reason" for k in FIELDS};r.update(status="PATCH",patch="diff --git a/tests/a.py b/tests/a.py\n--- a/tests/a.py\n+++ b/tests/a.py\n@@ -1 +1 @@\n-a\n+b\n")
        with self.assertRaises(ValueError):strict_qw_patch(r)
        self.assertNotIn(MODE,MODES)
    def test_patch_exact_path(self):
        r={k:"reason" for k in FIELDS};r.update(status="PATCH",patch=f"diff --git a/{PATH} b/{PATH}\n--- a/{PATH}\n+++ b/{PATH}\n@@ -1 +1 @@\n-a\n+b\n")
        self.assertEqual(strict_qw_patch(r),"STATIC_DIFF_ONLY");self.assertNotIn(MODE,MODES)
    def gates(self):
        s=dict(status="STATIC_SCOPE_ONLY",paths=[PATH],trusted_tests=[TEST],source_sha=self.pin,publication_authorized=False)
        sem=self.semantics()
        i=dict(status="INDEPENDENT_TESTS_PASS",source_sha=self.pin,candidate_sha256=sem["candidate_sha256"],
            tests=[TEST],artifact_sha256="e"*64,product_acceptance=False)
        r=dict(parent_sha=self.pin,candidate_sha256=sem["candidate_sha256"],files=[PATH],candidate_commit="c"*40,
            candidate_branch="ci/qw-copilot-123-1",remote_verified=True)
        return s,sem,i,r
    def test_gate_inactive(self):
        self.assertFalse(publication_gate(*self.gates(),self.pin,self.pin)["publication_authorized"])
    def test_gate_stale(self):
        with self.assertRaisesRegex(ValueError,"STALE_HEAD"):publication_gate(*self.gates(),self.pin,"b"*40)
    def test_gate_bad_evidence(self):
        s,sem,i,r=self.gates();i["candidate_sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"INDEPENDENT_EVIDENCE"):publication_gate(s,sem,i,r,self.pin,self.pin)
    def test_gate_main(self):
        s,sem,i,r=self.gates();r["candidate_branch"]="main"
        with self.assertRaisesRegex(ValueError,"REMOTE_CANDIDATE"):publication_gate(s,sem,i,r,self.pin,self.pin)
