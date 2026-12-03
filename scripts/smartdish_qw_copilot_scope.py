"""Pure scope admission: no execution, mutation, publication or activation."""
import re
from pathlib import PurePosixPath

REPO = "silverbjin/samsung_AXI"
BRANCH = "feat/smartdish-qw-copilot-continuation"
PRODUCT_BRANCH = "feat/smartdish-rtf-qw-recovery"
WORKFLOW = ".github/workflows/smartdish-qw-qualification.yml"
SCOPE = "P3_REVIEWER_SCHEMA_ONLY"
STAGE = "QW_TO_RETURN_PAYLOAD_PHYSICS_BOTTLENECK"
PATH = "scripts/smartdish_qw_to_return_p3_review.py"
TEST = "tests/test_smartdish_qw_to_return_p3_review.py"
IDENTITY = {"repo", "branch", "workflow_path", "scope_id", "stage_id",
            "source_sha", "ledger_head", "claim_id"}
HEX = re.compile(r"[0-9a-f]{40}")
ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}")

def require(condition, code):
    if not condition:
        raise ValueError(code)

def validate_registry(registry):
    expected = {"schema": 1, "activation": False, "repo": REPO,
                "branch": BRANCH, "product_branch": PRODUCT_BRANCH,
                "workflow_path": WORKFLOW, "scopes": {
                    SCOPE: {"stage": STAGE, "paths": [PATH],
                            "trusted_tests": [TEST],
                            "publication": "HOLD_PENDING_INDEPENDENT_SEMANTIC_VALIDATION"}}}
    require(type(registry) is dict and type(registry.get("schema")) is int
            and registry.get("activation") is False and registry == expected,
            "REGISTRY_DRIFT")
    return registry

def admit(registry, event, trusted_claim, current_head, paths):
    """Compare untrusted event with independently supplied claim and fresh HEAD.
    A successful decision is STATIC_SCOPE_ONLY, never a candidate release.
    """
    validate_registry(registry)
    require(type(event) is dict and IDENTITY <= event.keys(), "EVENT_FIELDS")
    require(type(trusted_claim) is dict and set(trusted_claim) == IDENTITY,
            "CLAIM_FIELDS")
    for identity in (event, trusted_claim):
        require(identity["repo"] == REPO, "WRONG_REPO")
        require(identity["branch"] == BRANCH, "WRONG_REF")
        require(identity["workflow_path"] == WORKFLOW, "WRONG_WORKFLOW")
        require(identity["scope_id"] == SCOPE and identity["stage_id"] == STAGE,
                "WRONG_SCOPE")
        require(all(type(identity[k]) is str and HEX.fullmatch(identity[k])
                    for k in ("source_sha", "ledger_head")), "INVALID_SHA")
        require(type(identity["claim_id"]) is str and ID.fullmatch(identity["claim_id"]),
                "INVALID_CLAIM")
    require(all(event[k] == trusted_claim[k] for k in IDENTITY), "CLAIM_MISMATCH")
    require(type(current_head) is str and HEX.fullmatch(current_head)
            and current_head == trusted_claim["ledger_head"], "STALE_HEAD")
    require(type(paths) is list and len(paths) == 1 and type(paths[0]) is str,
            "PATH_COUNT")
    path = paths[0]
    require(str(PurePosixPath(path)) == path and path == PATH, "PATH_DENIED")
    return {"status": "STATIC_SCOPE_ONLY", "activation": False,
            "publication_authorized": False, "product_acceptance": False,
            "source_sha": event["source_sha"], "claim_id": event["claim_id"],
            "paths": [PATH], "trusted_tests": [TEST]}

# The owner-approved goal-first stop is not a repairable failure or a new claim.
GOAL_FIRST_HOLD = "HOLD_P3_FORMAL_BAAB_GOAL_FOCUSED_HANDOFF"
HANDOFF_HOLD = "HOLD_GOAL_FIRST_PRODUCT_AUTHORIZATION_REQUIRED"

def goal_first_frozen(plan, product=None):
    """Keep a verified batch freeze sticky until an independently approved handoff.
    Latest product HOLD also blocks an older controller that has not imported it.
    No authority is inferred from a missing claim or a changed HEAD.
    """
    if plan.get("product_batch_handoff", {}).get("additional_retry") == "FROZEN_GOAL_FIRST":
        return True
    if product is None:
        return False
    return (product.get("next", {}).get("status") == GOAL_FIRST_HOLD or
            product.get("qw_to_return_payload_physics", {}).get("p3", {}).get(
                "final_diagnostic", {}).get("additional_retry") == "FROZEN_GOAL_FIRST")
