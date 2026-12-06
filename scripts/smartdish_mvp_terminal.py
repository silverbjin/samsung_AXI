"""Read-only MVP scope adapter. Existing P3 validator/repair registry is unchanged.
No claim issuance, motion, publication, billing, or automatic ACK authority.
"""
import base64
from smartdish_qw_copilot_scope import REPO, BRANCH, HEX, ID, require
from smartdish_qw_terminal import FIELDS, HASH, canonical, sha, stamp
from smartdish_qw_ci_collect import decode, read_api

PRODUCT = "feat/smartdish-mvp-runtime-lightweight"
LEDGER = "docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
SCOPE = "MVP_LIGHT_RUNTIME"
WORKFLOW = ".github/workflows/smartdish-mvp-g01.yml"
STAGES = tuple("G%02d" % i for i in range(1,8))
IDENTITY = ("repo","branch","workflow_path","stage_id","scope_id","source_sha",
            "ledger_head","claim_id","event_kind","run_id","run_attempt","job_id")

def expected_registry():
    return dict(schema=1, activation=False, repo=REPO, controller_branch=BRANCH,
        product_branch=PRODUCT, product_ledger=LEDGER, scope_id=SCOPE,
        stages={k:dict(status="READ_ONLY_COMPONENT" if k=="G01" else "PENDING_IMPLEMENTATION",
                       workflow_path=WORKFLOW if k=="G01" else None) for k in STAGES},
        dispatch_authorized=False, repair_authorized=False, local_timeout_s=1200,
        product_acceptance=False)

def snapshot(registry, plan, product, *, product_head, current_head, active_ci, running_jobs, lock_proven_free):
    require(registry==expected_registry(), "MVP_REGISTRY_DRIFT")
    require(plan.get("repository")==REPO and plan.get("branch")==BRANCH and plan.get("activation") is False, "MVP_PLAN")
    require(type(product_head) is str and HEX.fullmatch(product_head) and product_head==current_head, "MVP_STALE_HEAD")
    require(product.get("branch")==PRODUCT and product.get("product_acceptance") is False
            and product.get("owner_acceptance")=="HOLD" and product.get("goal_pass") is False
            and product.get("automation_activation") is False, "MVP_PRODUCT")
    policy=product["policy"]
    require(policy["qa_full"]=="PRESERVE" and policy["dynamic_dishes"]==3 and policy["gui"] is True
            and policy["sentinelx_job_timeout_s"]==1200 and policy["paid_fallback"] is False, "MVP_POLICY")
    require(type(active_ci) is int and active_ci>=0 and type(running_jobs) is int and running_jobs>=0
            and type(lock_proven_free) is bool, "MVP_HOST_STATE")
    n=product["next"]; claim=n.get("claim"); job=n.get("job")
    status=("WAIT_EXISTING_CLAIM_TERMINAL" if claim is not None or job is not None else
            "WAIT_ACTIVE_CI_OR_HOST" if active_ci or running_jobs else
            "HOLD_HOST_LOCK_UNVERIFIED" if not lock_proven_free else "READONLY_NEXT_ELIGIBLE")
    return dict(scope=SCOPE, product_head=product_head, next_status=n["status"], claim=claim, job=job,
        active_ci=active_ci, running_jobs=running_jobs, status=status,
        dispatch_authorized=False, ack=False, repair_authorized=False, product_acceptance=False)

def fetch_snapshot(registry, plan, *, running_jobs, lock_proven_free, get=read_api):
    """Use the existing read-only GitHub API transport; pin and re-read the ref."""
    ref="git/ref/heads/"+PRODUCT
    pin=decode(get(ref))["object"]["sha"]
    require(type(pin) is str and HEX.fullmatch(pin), "MVP_PIN")
    obj=decode(get("contents/"+LEDGER+"?ref="+pin))
    require(obj["encoding"]=="base64" and obj["size"]<=1_000_000, "MVP_REMOTE_CONTENT")
    raw=base64.b64decode(obj["content"])
    require(len(raw)==obj["size"], "MVP_REMOTE_SIZE")
    product=decode(raw)
    active=0
    for status in ("queued","in_progress","waiting","requested","pending"):
        page=decode(get("actions/runs?branch=feat%2Fsmartdish-mvp-runtime-lightweight&status="+status+"&per_page=1"))
        require(type(page["total_count"]) is int and page["total_count"]>=0,"MVP_CI_COUNT")
        active+=page["total_count"]
    return snapshot(registry,plan,product,product_head=pin,current_head=decode(get(ref))["object"]["sha"],
        active_ci=active,running_jobs=running_jobs,lock_proven_free=lock_proven_free)

def validate_terminal(registry, event, claim, *, current_head):
    """Separate MVP envelope: require a real preissued claim, never manufacture one
    for an already-ended component run. Later stages remain unregistered.
    """
    require(registry==expected_registry(),"MVP_REGISTRY_DRIFT")
    require(type(event) is dict and set(event)==FIELDS, "MVP_FIELDS")
    require(type(claim) is dict and set(claim)==set(IDENTITY), "MVP_CLAIM_REQUIRED")
    require(event["repo"]==REPO and event["branch"]==PRODUCT and event["scope_id"]==SCOPE, "MVP_SCOPE")
    stage=registry["stages"].get(event["stage_id"])
    require(stage is not None and stage["workflow_path"]==event["workflow_path"]==WORKFLOW, "MVP_STAGE_UNREGISTERED")
    require(all(event[k]==claim[k] for k in IDENTITY), "MVP_CLAIM_MISMATCH")
    for k in ("source_sha","ledger_head","reviewer_sha"):
        require(type(event[k]) is str and HEX.fullmatch(event[k]),"MVP_PIN")
    require(current_head==event["ledger_head"],"MVP_STALE_HEAD")
    for k in ("artifact_sha256","receipt_sha256"):
        require(type(event[k]) is str and HASH.fullmatch(event[k]), "MVP_DIGEST")
    for k in ("run_id","job_id","claim_id"):
        require(type(event[k]) is str and ID.fullmatch(event[k]), "MVP_ID")
    require(type(event["run_attempt"]) is int and event["run_attempt"]>=1 and
            event["event_kind"] in ("CI","LOCAL"), "MVP_EVENT")
    require(type(event["exit_code"]) is int and -255<=event["exit_code"]<=255 and
            event["status"] in ("PASS","FAIL","HOLD") and event["product_acceptance"] is False,
            "MVP_STATUS")
    f=event["first_fault"]
    require(type(f) is str and len(f)<=256 and
            (event["exit_code"]==0 and f=="" if event["status"]=="PASS" else bool(f.strip())), "MVP_FAULT")
    require(stamp(event["started_at"])<=stamp(event["finished_at"]) and
            type(event["evidence_summary"]) is dict and len(canonical(event))<=1_000_000, "MVP_TIME_SUMMARY")
    return sha(canonical({k:event[k] for k in IDENTITY})), sha(canonical(event))

def classify_delivery(registry,event,claim,*,current_head,previous_digest=None):
    eid,digest=validate_terminal(registry,event,claim,current_head=current_head)
    return dict(event_id=eid,digest=digest,
        status="PENDING_INDEPENDENT_JOIN" if previous_digest is None else
               "DUPLICATE_NOOP" if previous_digest==digest else "HOLD_CONFLICT",
        dispatch_authorized=False,ack=False,product_acceptance=False)

def compare_raw_join(registry,event,claim,*,current_head,trusted,artifact_bytes,receipt_bytes):
    """Compare independently collected metadata, raw bytes and CRC/index evidence.
    This is a static JOIN result, not an ACK, independent QA, or dispatch.
    """
    eid,digest=validate_terminal(registry,event,claim,current_head=current_head)
    keys=IDENTITY+("status","exit_code","first_fault","artifact_sha256","reviewer_sha")
    require(type(trusted) is dict and all(trusted.get(k)==event[k] for k in keys)
            and trusted.get("terminal") is True and trusted.get("raw_integrity_verified") is True,
            "MVP_TRUSTED_TERMINAL")
    require(type(artifact_bytes) is bytes and type(receipt_bytes) is bytes
            and sha(artifact_bytes)==event["artifact_sha256"]
            and sha(receipt_bytes)==event["receipt_sha256"],"MVP_RAW_HASH")
    return dict(status="MVP_STATIC_JOIN_MATCH",event_id=eid,digest=digest,
                dispatch_authorized=False,ack=False,product_acceptance=False)
