"""Inactive QW reconcile and atomic report seal. Level5-style fail-closed routing.
No AI, motion, product ledger update, merge, or live successor dispatch.
"""
import argparse,base64,copy,json,os,subprocess
from pathlib import Path
from smartdish_qw_copilot_scope import REPO,BRANCH,HEX,require,goal_first_frozen,HANDOFF_HOLD
from smartdish_qw_terminal import canonical,sha,HASH,validate,event_id,TRANSPORT_SCOPE
from smartdish_qw_ci_collect import decode
from smartdish_qw_local_spool import Spool,file_sha
from smartdish_qw_local_dispatch import artifact_json
from smartdish_qw_local_relay import api as post_api,head,read_receipt,receive,RECEIPT_PATH

PLAN="docs/plans/qw_copilot_continuation/PLAN_STATE.json"
REPORT_BASE="docs/reports/smartdish/e/automation/QW_COPILOT_U06_"
JOURNAL="reconcile_journal"

def journal(plan):
    require(type(plan) is dict and plan["repository"]==REPO and plan["branch"]==BRANCH
            and plan["activation"] is False,"INACTIVE_PLAN_ONLY")
    j=plan.get(JOURNAL,{"schema":1,"processed":{},"pending_report":None})
    require(type(j) is dict and set(j)=={"schema","processed","pending_report"} and
            type(j["schema"]) is int and j["schema"]==1 and type(j["processed"]) is dict,"JOURNAL_SCHEMA")
    for k,v in j["processed"].items():
        require(HASH.fullmatch(k) and type(v) is dict and set(v)=={"digest","report","route"}
                and HASH.fullmatch(v["digest"]) and v["report"]==REPORT_BASE+k+"_EDU_KO.md",
                "JOURNAL_RECORD")
    return j

def decide(plan,event,proof,current_head):
    validate(event);j=journal(plan);eid=event_id(event);digest=sha(canonical(event))
    require(type(current_head) is str and HEX.fullmatch(current_head),"HEAD")
    if eid in j["processed"]:
        return dict(route="DUPLICATE_NOOP" if j["processed"][eid]["digest"]==digest else "HOLD_CONFLICT",
                    event_id=eid,digest=digest,dispatch_authorized=False)
    if j["pending_report"] is not None:
        p=j["pending_report"]
        require(type(p) is dict and set(p)=={"event_id","digest","parent_head"} and
                HASH.fullmatch(p["event_id"]) and HASH.fullmatch(p["digest"]) and
                HEX.fullmatch(p["parent_head"]),"PENDING_SCHEMA")
        if p["event_id"]!=eid or p["digest"]!=digest:
            return dict(route="HOLD_PENDING_REPORT",event_id=eid,digest=digest,dispatch_authorized=False)
        if p["parent_head"]!=current_head:
            return dict(route="HOLD_STALE_REPORT",event_id=eid,digest=digest,dispatch_authorized=False)
    require(type(proof) is dict and proof.get("event_id")==eid and proof.get("digest")==digest
            and proof.get("source_sha")==event["source_sha"] and
            proof.get("artifact_sha256")==event["artifact_sha256"] and
            proof.get("receipt_sha256")==event["receipt_sha256"] and
            proof.get("product_acceptance") is False,"INDEPENDENT_PROOF")
    if event["scope_id"]==TRANSPORT_SCOPE:
        require(proof.get("status")=="TRANSPORT_ACK_ONLY" and proof.get("raw_qa") is False
                and type(proof.get("ack_artifact_sha256")) is str
                and HASH.fullmatch(proof["ack_artifact_sha256"]),"TRANSPORT_ACK")
        route="REPORT_TRANSPORT_ONLY"
    elif current_head!=event["ledger_head"]:
        route="HOLD_STALE_HEAD"
    elif proof.get("status") not in ("VERIFIED_CI","VERIFIED_LOCAL_RAW"):
        route="HOLD_UNVERIFIED"
    elif event["status"]=="HOLD":
        route="REPORT_HOLD"
    elif event["status"]=="FAIL":
        # An approved fault and budget are still required; inactive mode cannot dispatch.
        route="HOLD_REPAIR_SCOPE_AND_BUDGET"
    elif event["event_kind"]=="CI" and proof["status"]=="VERIFIED_CI":
        route="HOLD_LOCAL_ACTIVATION"
    elif event["event_kind"]=="LOCAL" and proof["status"]=="VERIFIED_LOCAL_RAW" and proof.get("raw_qa") is True:
        route="REPORT_LOCAL_INACTIVE"
    else:route="HOLD_UNVERIFIED"
    return dict(route=route,event_id=eid,digest=digest,dispatch_authorized=False)

def prepare_report(plan,event,proof,current_head):
    decision=decide(plan,event,proof,current_head)
    route=decision["route"];eid=decision["event_id"];digest=decision["digest"]
    require(route in ("REPORT_TRANSPORT_ONLY","REPORT_HOLD","REPORT_LOCAL_INACTIVE",
                     "HOLD_REPAIR_SCOPE_AND_BUDGET","HOLD_LOCAL_ACTIVATION","HOLD_UNVERIFIED",
                     "HOLD_STALE_HEAD"),"NO_NEW_REPORT")
    p=copy.deepcopy(plan);j=copy.deepcopy(journal(p));report=REPORT_BASE+eid+"_EDU_KO.md"
    j["processed"][eid]=dict(digest=digest,report=report,route=route)
    j["pending_report"]=None;p[JOURNAL]=j
    # The returned plan is not durable until MD + PLAN are committed together.
    p["units"][6]["status"]="INACTIVE_RECONCILE_REPORT_CONTRACT_MATCH"
    p["units"][6]["report"]=report
    p["units"][6]["evidence"].append(dict(event_id=eid,digest=digest,route=route,
        ack_artifact_sha256=proof.get("ack_artifact_sha256"),product_acceptance=False))
    if goal_first_frozen(p):
        # An unrelated ACK can seal evidence, not roll back a separate P4 handoff.
        if (p.get("product_p4_handoff",{}).get("owner_authorization")=="OWNER_APPROVED_P3_FREEZE_P4_TRANSITION_20261203" and
            p.get("next")=={"unit":"U04","status":"WAIT_P4_EXISTING_PRODUCT_CLAIM_TERMINAL_JOIN"}):
            pass
        else:
            p["next"]={"unit":"U04","status":HANDOFF_HOLD}
    else:
        p["next"]={"unit":"U05","status":"HOLD_LIVE_REPAIR_SCOPE_BILLING_AND_PRODUCT_CLAIM"}
    body=("# U06 — deterministic inactive reconciliation\n"
          "- WHY: independent event → deterministic route → report + PLAN atomic seal.\n"
          "- Parent HEAD: "+current_head+"\n"
          "- Decision: "+route+"; event "+eid+"; digest "+digest+"\n"
          "- Independent proof: "+canonical(proof).decode()+"\n"
          "- Scope: no product acceptance, AI call, live motion, or successor dispatch.\n"
          "- NEXT: "+p["next"]["status"]+"; no successor dispatch.\n")
    return p,report,body

def remote_bytes(path,ref,get=post_api):
    obj=decode(get("contents/"+path+"?ref="+ref))
    require(obj["encoding"]=="base64" and obj["size"]<=1_000_000,"REMOTE_CONTENT")
    return base64.b64decode(obj["content"])

def commit_report(parent,old,new,report,body,get=post_api,update=None):
    require(type(parent) is str and HEX.fullmatch(parent) and head(get)==parent,"STALE_HEAD")
    require(report.startswith(REPORT_BASE) and report.endswith("_EDU_KO.md")
            and HASH.fullmatch(report[len(REPORT_BASE):-len("_EDU_KO.md")]),"REPORT_PATH")
    require(remote_bytes(PLAN,parent,get)==old,"PLAN_DRIFT")
    require(new["activation"] is False and new["repository"]==REPO and new["branch"]==BRANCH,
            "INACTIVE_ONLY")
    state=json.dumps(new,ensure_ascii=False,indent=2)+"\n"
    base=decode(get("git/commits/"+parent))["tree"]["sha"]
    t=decode(get("git/trees",{"base_tree":base,"tree":[
        dict(path=PLAN,mode="100644",type="blob",content=state),
        dict(path=report,mode="100644",type="blob",content=body)]}))["sha"]
    c=decode(get("git/commits",{"message":"docs: atomically seal inactive QW event report",
        "tree":t,"parents":[parent]}))["sha"]
    require(type(c) is str and HEX.fullmatch(c),"COMMIT")
    info=decode(get("commits/"+c))
    require(info["sha"]==c and len(info["parents"])==1 and info["parents"][0]["sha"]==parent
            and {f["filename"] for f in info["files"]}=={PLAN,report}
            and len(info["files"])==2,"COMMIT_DIFF")
    require(remote_bytes(PLAN,c,get)==state.encode() and remote_bytes(report,c,get)==body.encode(),
            "REMOTE_CONTENT_MISMATCH")
    require(head(get)==parent,"STALE_BEFORE_UPDATE")
    if update is None:
        def update(sha):
            subprocess.check_output(["gh","api","-X","PATCH","repos/"+REPO+"/git/refs/heads/"+BRANCH,
                "--input","-"],input=json.dumps({"sha":sha,"force":False}).encode(),timeout=25,
                stderr=subprocess.DEVNULL)
    # Non-force update of a commit with exact parent: competing forward commit cannot be overwritten.
    update(c)
    require(head(get)==c,"REMOTE_HEAD_MISMATCH")
    return dict(status="ATOMIC_REPORT_COMMIT_VERIFIED",commit=c,parent=parent,report=report,
                product_acceptance=False)

def seal_transport(parent,eid,receipt_commit,ack_run,run_id,get=post_api):
    require(head(get)==parent,"STALE_HEAD")
    record=read_receipt(eid,receipt_commit,get);m=record["mailbox"];e=record["event"]
    require(e["scope_id"]==TRANSPORT_SCOPE and e["run_id"]==run_id,"TRANSPORT_ONLY")
    meta=decode(get("actions/runs/"+str(ack_run)))
    require(meta["status"]=="completed" and meta["conclusion"]=="success","ACK_NOT_GREEN")
    expected=receive(eid,receipt_commit,ack_run,m["ledger_head"],get)
    payload,ack_digest=artifact_json(ack_run,f"qw-local-transport-ack-{ack_run}","ack.json",get)
    require(payload==expected,"ACK_PAYLOAD")
    from smartdish_qw_local_receipt import RUN
    require(RUN.fullmatch(run_id),"RUN_ID")
    root=Path.home()/".local/state/smartdish-qw-copilot-transport"/run_id
    require(root.is_dir() and not root.is_symlink() and file_sha(root/"transport.tar")==e["artifact_sha256"]
            and file_sha(root/"terminal_receipt.json")==e["receipt_sha256"],"LOCAL_RAW")
    spool=Spool(root/"spool")
    with spool.locked():
        r=spool._load(spool._path(eid))
        require(r["event"]==e and r["state"]=="ACKED" and r["ack_digest"]==ack_digest,"DURABLE_ACK")
    proof=dict(status="TRANSPORT_ACK_ONLY",event_id=eid,digest=record["digest"],
        source_sha=e["source_sha"],artifact_sha256=e["artifact_sha256"],
        receipt_sha256=e["receipt_sha256"],ack_artifact_sha256=ack_digest,
        ack_run=ack_run,receipt_commit=receipt_commit,raw_qa=False,product_acceptance=False)
    old=remote_bytes(PLAN,parent,get);plan=decode(old)
    d=decide(plan,e,proof,parent)
    if d["route"]=="DUPLICATE_NOOP":return d
    new,report,body=prepare_report(plan,e,proof,parent)
    return commit_report(parent,old,new,report,body,get)

def main():
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--event-id",required=True)
    p.add_argument("--receipt-commit",required=True);p.add_argument("--ack-run",type=int,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    print(json.dumps(seal_transport(a.parent,a.event_id,a.receipt_commit,a.ack_run,a.run_id),sort_keys=True))
if __name__=="__main__":main()
