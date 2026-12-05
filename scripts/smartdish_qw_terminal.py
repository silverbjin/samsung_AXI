"""Inactive terminal identity primitives. No API calls or dispatch."""
import hashlib
import json
import re
from datetime import datetime
from smartdish_qw_copilot_scope import REPO, BRANCH, WORKFLOW, SCOPE, STAGE, require, HEX, ID

FIELDS = {"repo","branch","workflow_path","event_kind","source_sha","ledger_head",
          "stage_id","scope_id","claim_id","run_id","run_attempt","job_id","status",
          "exit_code","first_fault","started_at","finished_at","artifact_sha256",
          "receipt_sha256","reviewer_sha","evidence_summary","product_acceptance"}
HASH = re.compile(r"[0-9a-f]{64}")
TRANSPORT_SCOPE = "QW_LOCAL_TRANSPORT_ONLY"
TRANSPORT_STAGE = "AUTOMATION_U04"

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                      allow_nan=False).encode("utf-8")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def stamp(s):
    require(type(s) is str,"TIME_TYPE")
    x = datetime.fromisoformat(s.replace("Z","+00:00"))
    require(x.tzinfo is not None and x.utcoffset() is not None,"TIME_ZONE")
    return x

def validate(event):
    require(type(event) is dict and set(event)==FIELDS,"ENVELOPE_FIELDS")
    require(event["repo"]==REPO and event["branch"]==BRANCH
            and event["workflow_path"]==WORKFLOW,"PRODUCER_SCOPE")
    regular=event["scope_id"]==SCOPE and event["stage_id"]==STAGE
    transport=(event["scope_id"]==TRANSPORT_SCOPE and event["stage_id"]==TRANSPORT_STAGE
               and event["event_kind"]=="LOCAL" and event["status"]=="HOLD"
               and type(event["evidence_summary"]) is dict
               and event["evidence_summary"].get("transport_only") is True)
    require(regular or transport,"STAGE_SCOPE")
    require(event["event_kind"] in ("CI","LOCAL"),"KIND")
    require(event["product_acceptance"] is False,"PRODUCT_ACCEPTANCE")
    for k in ("source_sha","ledger_head","reviewer_sha"):
        require(type(event[k]) is str and HEX.fullmatch(event[k]),"PIN")
    for k in ("artifact_sha256","receipt_sha256"):
        require(type(event[k]) is str and HASH.fullmatch(event[k]),"DIGEST")
    for k in ("run_id","job_id","claim_id"):
        require(type(event[k]) is str and ID.fullmatch(event[k]),"ID")
    require(type(event["run_attempt"]) is int and event["run_attempt"]>=1,"ATTEMPT")
    require(type(event["exit_code"]) is int and -255<=event["exit_code"]<=255,"EXIT")
    require(event["status"] in ("PASS","FAIL","HOLD"),"STATUS")
    require(type(event["first_fault"]) is str and len(event["first_fault"])<=256,"FAULT")
    if event["status"]=="PASS":
        require(event["exit_code"]==0 and event["first_fault"]=="","PASS_CONFLICT")
    else:
        require(bool(event["first_fault"].strip()),"MISSING_FAULT")
    require(stamp(event["started_at"])<=stamp(event["finished_at"]),"TIME_ORDER")
    require(type(event["evidence_summary"]) is dict,"SUMMARY")
    require(len(canonical(event))<=1_000_000,"SIZE")
    return event

def event_id(event):
    validate(event)
    return sha(canonical({"repo":event["repo"],"kind":event["event_kind"],
        "source_sha":event["source_sha"],"run_id":event["run_id"],
        "attempt":event["run_attempt"],"job_id":event["job_id"],"claim_id":event["claim_id"]}))

def compare_delivery(event, previous_digest=None):
    """Classification only; caller must durably persist under a claim lock."""
    eid=event_id(event)
    digest=sha(canonical(event))
    return {"event_id":eid,"digest":digest,
            "status":"PENDING_JOIN" if previous_digest is None else
            ("DUPLICATE_NOOP" if previous_digest==digest else "HOLD_CONFLICT"),
            "dispatch_authorized":False}

def join_ci(event, trusted, artifact_bytes, receipt_bytes):
    """Independent collector must obtain trusted API metadata and verified ZIP.
    This function only compares inputs; it never trusts PASS to dispatch.
    """
    validate(event)
    require(event["event_kind"]=="CI","NOT_CI")
    keys=("repo","branch","workflow_path","source_sha","ledger_head","claim_id",
          "run_id","run_attempt","job_id","status","exit_code","first_fault")
    require(type(trusted) is dict and all(k in trusted and trusted[k]==event[k] for k in keys),
            "TRUSTED_IDENTITY_MISMATCH")
    require(trusted.get("terminal") is True and trusted.get("expired") is False
            and trusted.get("zip_crc_verified") is True,"TRUSTED_ARTIFACT_NOT_READY")
    require(type(artifact_bytes) is bytes and type(receipt_bytes) is bytes,"BYTES")
    require(sha(artifact_bytes)==event["artifact_sha256"]==trusted.get("artifact_sha256")
            and sha(receipt_bytes)==event["receipt_sha256"],"HASH_MISMATCH")
    return {"status":"STATIC_JOIN_MATCH","event_id":event_id(event),
            "dispatch_authorized":False,"product_acceptance":False}
