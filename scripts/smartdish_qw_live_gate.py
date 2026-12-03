"""Read-only live admission snapshot. Owner cost attestation is not billing API telemetry.
No model call, claim acquisition, product launch, or publication authority.
"""
import argparse,json
from smartdish_qw_copilot_scope import REPO,BRANCH,PRODUCT_BRANCH,HEX,require,goal_first_frozen,HANDOFF_HOLD
from smartdish_qw_local_relay import api,head
from smartdish_qw_copilot_reconcile import PLAN,remote_bytes
from smartdish_qw_ci_collect import decode
PRODUCT_PLAN="docs/reports/smartdish/e/performance/QW_STAGE_STATE.json"
POLICY=".github/smartdish/qw_copilot/repair_contracts.json"

def evaluate(plan,product,policy,controller_pin,product_pin):
    require(all(type(x) is str and HEX.fullmatch(x) for x in (controller_pin,product_pin)),"PINS")
    require(plan["repository"]==REPO and plan["branch"]==BRANCH and
            plan["activation"] is False,"INACTIVE_ONLY")
    owner=plan.get("owner_cost_attestation",{})
    cost=(owner.get("status")=="OWNER_CONFIRMED_NO_CHARGE_AND_REMAINING_QUOTA" and
          owner.get("paid_fallback") is False and owner.get("source")=="OWNER_CHAT" and
          owner.get("independent_api_verified") is False)
    n=product["next"];claim=n.get("claim")
    require(type(n) is dict and type(n.get("status")) is str,"PRODUCT_NEXT")
    frozen=goal_first_frozen(plan,product)
    blockers=["GOAL_FIRST_PRODUCT_AUTHORIZATION_REQUIRED"] if frozen else []
    if not cost:blockers.append("OWNER_COST_CONFIRMATION_REQUIRED")
    if claim is not None:blockers.append("PRODUCT_CLAIM_UNRESOLVED")
    if not claim and product.get("owner_acceptance")!="HOLD":
        blockers.append("PRODUCT_STATE_REVIEW_REQUIRED")
    require(type(policy) is dict and policy.get("schema")==1 and
            type(policy.get("approved_contracts")) is list,"REPAIR_POLICY")
    # Empty registry is not a failure and known solved faults must not be reintroduced.
    if not policy["approved_contracts"]:blockers.append("NO_APPROVED_UNRESOLVED_REPAIR_CONTRACT")
    if policy.get("activation") is not True:blockers.append("REPAIR_POLICY_INACTIVE")
    blockers.append("PRODUCT_DISPATCHER_LOCK_AND_AUTONOMOUS_ADMISSION_UNPROVEN")
    return dict(status=HANDOFF_HOLD if frozen else "HOLD_LIVE_REPAIR_SCOPE_AND_PRODUCT_CLAIM",
        controller_sha=controller_pin,product_sha=product_pin,product_next=n["status"],
        claim_id=claim.get("id") if type(claim) is dict else None,
        owner_cost_confirmed=cost,independent_billing_api_verified=False,
        approved_contract_count=len(policy["approved_contracts"]),
        blockers=blockers,ai_calls=0,dispatch_authorized=False,
        publication_authorized=False,product_acceptance=False)

def inspect(get=api):
    a=head(get);p=decode(get("git/ref/heads/"+PRODUCT_BRANCH))["object"]["sha"]
    plan=decode(remote_bytes(PLAN,a,get));product=decode(remote_bytes(PRODUCT_PLAN,p,get))
    policy=decode(remote_bytes(POLICY,a,get))
    r=evaluate(plan,product,policy,a,p)
    require(head(get)==a and decode(get("git/ref/heads/"+PRODUCT_BRANCH))["object"]["sha"]==p,
            "HEAD_DRIFT")
    return r

if __name__=="__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(inspect(),sort_keys=True))
