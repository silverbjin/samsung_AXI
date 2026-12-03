import copy
import json
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from smartdish_qw_copilot_scope import admit, validate_registry, PATH, REPO, BRANCH, WORKFLOW, SCOPE, STAGE

class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads((ROOT / ".github/smartdish/qw_copilot/scope_registry.json").read_text())
        self.claim = dict(repo=REPO, branch=BRANCH, workflow_path=WORKFLOW,
                          scope_id=SCOPE, stage_id=STAGE, source_sha="a"*40,
                          ledger_head="b"*40, claim_id="claim-1")
        self.event = dict(self.claim)
    def call(self, paths=None, head=None):
        return admit(self.registry, self.event, self.claim, head or "b"*40,
                     [PATH] if paths is None else paths)
    def test_positive_is_not_release(self):
        result = self.call()
        self.assertEqual(result["status"], "STATIC_SCOPE_ONLY")
        for key in ("activation", "publication_authorized", "product_acceptance"):
            self.assertIs(result[key], False)
    def test_wrong_repo(self):
        self.event["repo"]="other/repo"
        with self.assertRaisesRegex(ValueError,"WRONG_REPO"): self.call()
    def test_wrong_ref(self):
        for ref in ("main", "feat/smartdish-rtf-qw-recovery", "refs/heads/"+BRANCH):
            with self.subTest(ref=ref):
                self.event["branch"]=ref
                with self.assertRaisesRegex(ValueError,"WRONG_REF"): self.call()
    def test_wrong_workflow(self):
        self.event["workflow_path"]=".github/workflows/other.yml"
        with self.assertRaisesRegex(ValueError,"WRONG_WORKFLOW"): self.call()
    def test_wrong_scope(self):
        self.event["scope_id"]="anything"
        with self.assertRaisesRegex(ValueError,"WRONG_SCOPE"): self.call()
    def test_wrong_stage(self):
        self.event["stage_id"]="anything"
        with self.assertRaisesRegex(ValueError,"WRONG_SCOPE"): self.call()
    def test_bad_sha(self):
        self.event["source_sha"]="x"*40
        with self.assertRaisesRegex(ValueError,"INVALID_SHA"): self.call()
    def test_wrong_source(self):
        self.event["source_sha"]="c"*40
        with self.assertRaisesRegex(ValueError,"CLAIM_MISMATCH"): self.call()
    def test_stale_claim(self):
        self.event["claim_id"]="claim-2"
        with self.assertRaisesRegex(ValueError,"CLAIM_MISMATCH"): self.call()
    def test_stale_head(self):
        with self.assertRaisesRegex(ValueError,"STALE_HEAD"): self.call(head="c"*40)
    def test_unsafe_paths(self):
        for p in ("../"+PATH, "/"+PATH, "scripts/../"+PATH,
                  "scripts/smartdish_ci_agent_patch.py", ".github/workflows/a.yml",
                  "tests/test_smartdish_qw_to_return_p3_review.py",
                  "docs/reports/smartdish/e/performance/QW_STAGE_STATE.json",
                  "scripts/smartdish_e_product_owner_once.sh"):
            with self.subTest(p=p):
                with self.assertRaisesRegex(ValueError,"PATH_DENIED"): self.call([p])
    def test_multiple_paths(self):
        with self.assertRaisesRegex(ValueError,"PATH_COUNT"): self.call([PATH,PATH])
    def test_empty_patch(self):
        with self.assertRaisesRegex(ValueError,"PATH_COUNT"): self.call([])
    def test_missing_claim(self):
        del self.claim["claim_id"]
        with self.assertRaisesRegex(ValueError,"CLAIM_FIELDS"): self.call()
    def test_registry_activation(self):
        self.registry["activation"]=True
        with self.assertRaisesRegex(ValueError,"REGISTRY_DRIFT"): self.call()
    def test_registry_extra_path(self):
        self.registry["scopes"][SCOPE]["paths"].append("scripts/other.py")
        with self.assertRaisesRegex(ValueError,"REGISTRY_DRIFT"): self.call()
    def test_registry_bool_schema(self):
        self.registry["schema"]=True
        with self.assertRaisesRegex(ValueError,"REGISTRY_DRIFT"): self.call()
if __name__ == "__main__":
    unittest.main()
