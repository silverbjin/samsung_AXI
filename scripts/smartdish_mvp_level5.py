"""MVP Level5 continuation: exact live receiver -> U06-style reconcile -> explicit next job.
Never grants product, AI, local motion, or main write authority.
"""
import argparse,copy,json,os,subprocess
from pathlib import Path
from smartdish_mvp_ci_relay import (api,read,decode,need,sha,head,artifact,collect,
    identity,jobs,verify_tar,number,REPO,PRODUCT,CONTROLLER,NATIVE,RECEIVER,PLAN)
from smartdish_qw_copilot_reconcile import remote_bytes
REG=".github/smartdish/qw_copilot/mvp_scope_registry.json"
CONT_REG=".github/smartdish/qw_copilot/mvp_continuation_registry.json"
SEAL_BOOT=".github/workflows/smartdish-mvp-level5-seal-bootstrap.yml"
SEAL_REQUEST=".github/smartdish/mvp_g01/level5_seal_request.json"
BOOT=".github/workflows/smartdish-mvp-reconcile-bootstrap.yml"
REQUEST=".github/smartdish/mvp_g01/reconcile_bootstrap.json"
BASE="docs/reports/smartdish/e/automation/"
def save(name,obj):Path(name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n")
def scope(pin):
    reg=decode(remote_bytes(REG,pin))
    need(reg["scope_id"]=="MVP_LIGHT_RUNTIME" and reg["controller_branch"]==CONTROLLER and reg["product_branch"]==PRODUCT and reg["activation"] is False and reg["repair_authorized"] is False and reg["dispatch_authorized"] is False,"LEGACY_SCOPE")
    need(decode(remote_bytes(CONT_REG,pin))==dict(active=True,allowed=["HISTORY_FIRST_RAW_REVIEW","NATIVE_RAW_QA"],controller_ledger_write=True,product_write=False,ai=False,local=False),"CONTINUATION_SCOPE")
def context(paths,events):
    pin=os.environ["GITHUB_SHA"];run=number(os.environ["GITHUB_RUN_ID"])
    need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF_NAME"]==CONTROLLER and os.environ["GITHUB_RUN_ATTEMPT"]=="1","CONTEXT")
    m=read(f"actions/runs/{run}");path=m["path"].split("@")[0]
    need(path in paths and m["event"] in events,"WORKFLOW")
    identity(m,run,pin,CONTROLLER,path,m["event"])
    need(head(CONTROLLER)==pin,"CONTROLLER_DRIFT")
    scope(pin)
    return pin,run,path
def proof(receiver,origin,source):
    m=read(f"actions/runs/{receiver}");identity(m,receiver,m["head_sha"],CONTROLLER,RECEIVER,"workflow_dispatch")
    need(m["display_title"]=="MVP native terminal "+str(origin) and jobs(receiver)["mvp-native-receiver"]["conclusion"]=="success","RECEIVER")
    aid,h,raw=artifact(receiver,f"mvp-native-receiver-{receiver}")
    need(set(raw)=={"mvp-relay-result.json"},"RECEIVER_MEMBER")
    rec=decode(raw["mvp-relay-result.json"])
    actual=collect(origin,source)
    need(rec["status"]=="MVP_INDEPENDENT_TERMINAL_JOIN" and rec["receiver_run"]==receiver and rec["controller_pin"]==m["head_sha"] and rec["product_head"]==source and rec["relay_run"]==origin and rec["proof"]==actual and rec["replay"] is False and rec["product_acceptance"] is False and rec["repair_authorized"] is False,"RECEIVER_PROOF")
    need(head(PRODUCT)==source,"PRODUCT_DRIFT")
    return dict(proof=actual,receiver_run=receiver,receiver_artifact_id=aid,receiver_zip_sha256=h,receiver_receipt_sha256=sha(raw["mvp-relay-result.json"]),product_acceptance=False)
def reconcile_plan(plan,event):
    need(plan["repository"]==REPO and plan["branch"]==CONTROLLER and plan["activation"] is False,"PLAN_SCOPE")
    p=copy.deepcopy(plan);m=p["mvp_runtime_lightweight"];proof=event["proof"];key=str(proof["run_id"])
    j=m.setdefault("live_reconcile_journal",{})
    if key in j:
        need(j[key]["receiver_receipt_sha256"]==event["receiver_receipt_sha256"],"CONFLICT")
        return p,"DUPLICATE_NOOP"
    active=m["active_product_ci"]
    need(active["source_sha"]==proof["source_sha"] and active["run_id"]==proof["run_id"],"ACTIVE_CI_BINDING")
    route="HISTORY_FIRST_RAW_REVIEW" if proof["result"]=="failure" else "NATIVE_RAW_QA"
    m["active_product_ci"]=active|dict(status="TERMINAL_"+proof["result"].upper()+"_JOINED",first_fault=proof["first_fault"],receiver_run=event["receiver_run"])
    j[key]=event|dict(route=route)
    m["next"]="READY_MVP_"+route
    return p,route
def atomic_report(parent,old,new,report,body):
    # Same U06 atomic non-force single-parent protocol, MVP subledger only.
    need(head(CONTROLLER)==parent and remote_bytes(PLAN,parent)==old,"STALE_PLAN")
    prev=decode(old);need({k:v for k,v in prev.items() if k!="mvp_runtime_lightweight"}=={k:v for k,v in new.items() if k!="mvp_runtime_lightweight"},"LEGACY_DRIFT")
    need(report.startswith(BASE+"MVP_LEVEL5_") and report.endswith("_EDU_KO.md"),"REPORT_PATH")
    state=json.dumps(new,ensure_ascii=False,indent=2)+"\n"
    base=read("git/commits/"+parent)["tree"]["sha"]
    tree=decode(api("git/trees",dict(base_tree=base,tree=[dict(path=PLAN,mode="100644",type="blob",content=state),dict(path=report,mode="100644",type="blob",content=body)])))["sha"]
    c=decode(api("git/commits",dict(message="docs(mvp): Level5 atomic terminal reconciliation",tree=tree,parents=[parent])))["sha"]
    m=read("commits/"+c)
    need([x["sha"] for x in m["parents"]]==[parent] and {x["filename"] for x in m["files"]}=={PLAN,report},"COMMIT_DIFF")
    need(remote_bytes(PLAN,c)==state.encode() and remote_bytes(report,c)==body.encode(),"COMMIT_BYTES")
    need(head(CONTROLLER)==parent,"STALE_BEFORE_UPDATE")
    api("git/refs/heads/"+CONTROLLER,dict(sha=c,force=False),method="PATCH")
    need(head(CONTROLLER)==c,"HEAD_UPDATE")
    return c
def reconcile(receiver,origin,source):
    pin,run,path=context((BOOT,RECEIVER),("push","workflow_dispatch"))
    if path==BOOT:
        req=decode(remote_bytes(REQUEST,pin));need(req==dict(receiver_run=receiver,origin_run=origin,source_sha=source),"BOOT_BINDING")
        need(read(f"actions/runs/{receiver}")["status"]=="completed","BOOT_RECEIVER")
    else:need(receiver==run,"LIVE_RECEIVER")
    e=proof(receiver,origin,source)
    old=remote_bytes(PLAN,pin);plan,route=reconcile_plan(decode(old),e)
    row=dict(status="RECONCILED",route=route,event=e,reconcile_run=run,controller_parent=pin,controller_head=pin,ledger_write="NOT_ATTEMPTED",product_acceptance=False)
    if route=="DUPLICATE_NOOP":return row
    report=BASE+"MVP_LEVEL5_"+str(origin)+"_EDU_KO.md"
    body="# MVP Level5 — terminal reconciliation\n- Actual receiver and raw artifact verified.\n- "+json.dumps(e,ensure_ascii=False)+"\n- Next: "+route+"; no model or motion permission.\n"
    try:
        c=atomic_report(pin,old,plan,report,body);row.update(controller_head=c,ledger_write="ATOMIC_REPORT_COMMIT_VERIFIED")
    except subprocess.CalledProcessError as exc:
        # Write denial cannot grant a different credential. A separate read-only
        # diagnostic remains permitted, provided no ref moved.
        need(head(CONTROLLER)==pin and head(PRODUCT)==source,"AMBIGUOUS_WRITE_HOLD")
        row.update(ledger_write="HOLD_API_WRITE_FAILED",write_exit=exc.returncode)
    return row
def dispatch():
    pin=os.environ["GITHUB_SHA"];run=number(os.environ["GITHUB_RUN_ID"])
    row=decode(Path("mvp-reconcile.json").read_bytes());e=row["event"];p=e["proof"]
    aid,h,files=artifact(run,f"mvp-reconcile-{run}")
    need(set(files)=={"mvp-reconcile.json"} and decode(files["mvp-reconcile.json"])==row,"INTENT")
    need(row["reconcile_run"]==run and row["controller_parent"]==pin and head(CONTROLLER)==row["controller_head"] and head(PRODUCT)==p["source_sha"],"HEAD")
    if row["route"]=="DUPLICATE_NOOP":return dict(status="DUPLICATE_NOOP",dispatch=False)
    need(row["route"] in ("HISTORY_FIRST_RAW_REVIEW","NATIVE_RAW_QA"),"ROUTE")
    title="MVP next "+str(p["run_id"])
    page=read("actions/workflows/smartdish-qw-terminal-relay.yml/runs?branch=feat%2Fsmartdish-qw-copilot-continuation&event=workflow_dispatch&per_page=100")
    need(page["total_count"]==len(page["workflow_runs"]),"DISPATCH_PAGE")
    if any(x["display_title"]==title for x in page["workflow_runs"]):return dict(status="DUPLICATE_OR_UNCERTAIN_HOLD",dispatch=False)
    api("actions/workflows/smartdish-qw-terminal-relay.yml/dispatches",dict(ref=CONTROLLER,inputs=dict(producer_kind="mvp_next",producer_run=str(p["run_id"]),producer_sha=p["source_sha"],receipt_event_id=str(run),receipt_commit=row["controller_head"],repair_event_id=str(e["receiver_run"]))))
    return dict(status="NEXT_EXPLICIT_DISPATCH_ACCEPTED",dispatch=True,route=row["route"],event_run=p["run_id"],intent_artifact_id=aid,intent_sha256=h,ledger_write=row["ledger_write"],product_acceptance=False)
def lines(raw):return [decode(x) for x in raw.splitlines()]
def window(rows,t):
    before=[x for x in rows if x["steady_ns"]<=t];after=[x for x in rows if x["steady_ns"]>t]
    need(before and after,"ODOM_BRACKET")
    a,b=before[-1],after[0]
    return dict(last_stamp_ns=a["sim_ns"],next_stamp_ns=b["sim_ns"],last_receive_ns=a["steady_ns"],next_receive_ns=b["steady_ns"],age_ns=t-a["steady_ns"],gap_ns=b["steady_ns"]-a["steady_ns"])
def audit_stop(files):
    s="a04_live/session/";fault=decode(files[s+"first-fault.json"]);t=fault["steady_ns"]
    need(fault["reason"]=="QW08_STOP_OR_AUTHORITY","FAULT_KIND")
    a=lines(files[s+"raw_stop/odom_full.jsonl"]);b=[x for x in lines(files["a04_live/stress/sensor_dds.jsonl"]) if x["topic"]=="odom"]
    own=window([x for x in a if not x["duplicate"]],t);ind=window(b,t)
    receipt=decode(files[s+"mvp_stop_odom_ingress_receipt.json"])
    need(receipt["receive_clock"]=="ORIGINAL_CALLBACK_MONOTONIC" and receipt["error"] is None and receipt["reported_lost"]==0,"INGRESS_RECEIPT")
    same=(own["last_stamp_ns"],own["next_stamp_ns"])==(ind["last_stamp_ns"],ind["next_stamp_ns"])
    classification="COMMON_RECEIVE_GAP_NOT_ISOLATED_A_ONLY" if same and own["gap_ns"]>300000000 and ind["gap_ns"]>300000000 else "DIFFERENT_OR_UNRESOLVED_RECEIVE_BOUNDARY"
    return dict(classification=classification,first_fault_ns=t,own=own,independent=ind,ingress=receipt,root_cause="UNRESOLVED_SOURCE_BRIDGE_OR_SHARED_SCHEDULING",next="READY_MVP_STOP_COMMON_GAP_SOURCE_BRIDGE_HISTORY_REVIEW",ai_calls=0,threshold_change=False,product_acceptance=False)
HISTORY=[
 ("DBG05","5cf34da80bb5e18850acfd4ed76f998698715cb1","scripts/smartdish_e_product_session.py"),
 ("DBG38","17dab54e486d760d8db6faedc7cc6e1951825f65","scripts/smartdish_e_product_odom.py"),
 ("RTF06","f20172ee8f37de987e27db4f579f1cc46edbce53","scripts/smartdish_e_rtf80_tf_ingress.py"),
 ("P4","7ad6a887ebcc5717909bbda1ab20af732fc7d6c6","scripts/smartdish_e_arch_safety_executor.py")]
def history(source):
    # Compare bounded known verified assets; no branch writes or cherry-pick.
    out=[]
    for name,pin,path in HISTORY:
        comp=read("compare/"+pin+"..."+source)
        need(comp["base_commit"]["sha"]==pin,"HISTORY_BASE")
        old=remote_bytes(path,pin);new=remote_bytes(path,source)
        out.append(dict(name=name,pin=pin,path=path,ancestor=comp["behind_by"]==0,behind_by=comp["behind_by"],old_sha256=sha(old),current_sha256=sha(new),same_bytes=old==new))
    return out
def next_job(origin,source,parent_run,receiver):
    pin,run,path=context((RECEIVER,),("workflow_dispatch",))
    meta=read(f"actions/runs/{parent_run}");identity(meta,parent_run,meta["head_sha"],CONTROLLER,meta["path"].split("@")[0],meta["event"])
    need(meta["path"].split("@")[0] in (RECEIVER,BOOT),"PARENT_WORKFLOW")
    aid,h,files=artifact(parent_run,f"mvp-reconcile-{parent_run}")
    row=decode(files["mvp-reconcile.json"]);e=proof(receiver,origin,source)
    need(row["event"]==e and row["reconcile_run"]==parent_run and row["controller_head"]==pin and row["controller_parent"]==meta["head_sha"],"RECONCILE_BIND")
    need(row["route"]==("HISTORY_FIRST_RAW_REVIEW" if e["proof"]["result"]=="failure" else "NATIVE_RAW_QA"),"NEXT_ROUTE")
    # No fabricated full physical acceptance. Run the bounded known fault audit,
    # otherwise retain the exact raw archive for independent QA implementation.
    _,_,archive=artifact(origin,f"mvp-g01-native-{origin}-1")
    raw=verify_tar(archive["a04-live.tar.gz"])
    hst=history(source) if row["route"]=="HISTORY_FIRST_RAW_REVIEW" else []
    result=audit_stop(raw) if e["proof"]["first_fault"]=="RuntimeError('QW08_STOP_OR_AUTHORITY')" and "a04_live/session/mvp_stop_odom_ingress_receipt.json" in raw else dict(classification="UNREGISTERED_BOUNDARY_REQUIRES_REVIEW",next="HOLD_UNREGISTERED_RAW_REVIEW",ai_calls=0,product_acceptance=False)
    result.update(status="MVP_LEVEL5_NEXT_EXECUTED",route=row["route"],event=e,history=hst,reconcile_run=parent_run,reconcile_artifact_id=aid,reconcile_zip_sha256=h,ledger_write=row["ledger_write"],next_run=run)
    return result
def seal_next(next_run):
    pin,run,path=context((SEAL_BOOT,RECEIVER),("push","workflow_dispatch"))
    if path==SEAL_BOOT:
        need(decode(remote_bytes(SEAL_REQUEST,pin))==dict(next_run=next_run),"SEAL_REQUEST")
        need(read(f"actions/runs/{next_run}")["status"]=="completed","NEXT_NOT_TERMINAL")
    else:need(next_run==run,"LIVE_NEXT")
    meta=read(f"actions/runs/{next_run}")
    identity(meta,next_run,meta["head_sha"],CONTROLLER,RECEIVER,"workflow_dispatch")
    need(jobs(next_run)["mvp-next"]["conclusion"]=="success","NEXT_JOB")
    aid,h,files=artifact(next_run,f"mvp-next-result-{next_run}")
    need(set(files)=={"mvp-next-result.json"},"NEXT_MEMBERS")
    result=decode(files["mvp-next-result.json"]);event=result["event"];p=event["proof"];origin=p["run_id"];source=p["source_sha"]
    need(meta["display_title"]=="MVP next "+str(origin) and result["next_run"]==next_run and result["status"]=="MVP_LEVEL5_NEXT_EXECUTED" and result["product_acceptance"] is False and result["ai_calls"]==0,"NEXT_IDENTITY")
    need(proof(event["receiver_run"],origin,source)==event,"ORIGINAL_JOIN")
    old=remote_bytes(PLAN,pin);plan=decode(old);m=plan["mvp_runtime_lightweight"]
    key=str(origin);j=m["live_reconcile_journal"];need(j[key]==event|dict(route=result["route"]),"DURABLE_RECONCILE")
    need(m["active_product_ci"]["run_id"]==origin and m["active_product_ci"]["source_sha"]==source,"ACTIVE_CI")
    journal=m.setdefault("next_result_journal",{})
    digest=sha(files["mvp-next-result.json"])
    if key in journal:
        need(journal[key]["receipt_sha256"]==digest,"NEXT_CONFLICT")
        return dict(status="DUPLICATE_NOOP",product_acceptance=False)
    # Execute the immediately required source/bridge discrimination from archived
    # independent streams. No extra Gazebo run; no assumed producer-send timestamp.
    _,_,arc=artifact(origin,f"mvp-g01-native-{origin}-1")
    raw=verify_tar(arc["a04-live.tar.gz"])
    more={}
    if result["classification"]=="COMMON_RECEIVE_GAP_NOT_ISOLATED_A_ONLY":
        recomputed=audit_stop(raw)
        need(all(result[k]==v for k,v in recomputed.items()),"AUDIT_DRIFT")
        t=result["first_fault_ns"];clock=[dict(steady_ns=round(x["steady_s"]*1e9),sim_ns=x["sim_ns"]) for x in lines(raw["a04_live/stress/clock.jsonl"])]
        scan=[x for x in lines(raw["a04_live/stress/sensor_dds.jsonl"]) if x["topic"]=="scan"]
        c=window(clock,t);s=window(scan,t)
        more=dict(clock=c,scan=s,clock_sim_delta_ns=c["next_stamp_ns"]-c["last_stamp_ns"],scan_sim_delta_ns=s["next_stamp_ns"]-s["last_stamp_ns"],classification="COMMON_CLOCK_ODOM_SCAN_RECEIVE_STALL" if c["gap_ns"]>300000000 and s["gap_ns"]>300000000 else "MULTISTREAM_UNRESOLVED",scope="INDEPENDENT_DDS_RECEIVE_NOT_SOURCE_SEND",root_cause="UNRESOLVED_GAZEBO_UPDATE_RENDER_BRIDGE_OR_SHARED_SCHEDULING")
        # Same symptom on the existing isolated ingress: avoid repeated model
        # invocation, retry or relaxing stop. Next must isolate source/bridge.
        next_work="READY_MVP_G01_CAPTURE_COMMON_STALL_EXISTING_SOURCE_DIAGNOSTIC"
    else:
        next_work="HOLD_UNREGISTERED_RAW_REVIEW"
    record=dict(result=result,receipt_sha256=digest,artifact_id=aid,artifact_zip_sha256=h,additional_source_review=more,seal_run=run,product_acceptance=False,ai_calls=0)
    journal[key]=record;m["next"]=next_work
    m["level5_continuation"].update(status="AUTOMATIC_RECONCILE_AND_NEXT_WORK_PROVEN",automatic_next_execution_verified=True,automatic_ledger_write_verified=True,history_result_sealed=True,latest_next_run=next_run,full_repair_cycles=0)
    report=BASE+"MVP_LEVEL5_NEXT_"+key+"_EDU_KO.md"
    body="# MVP Level5 — actual next task and independent source/bridge review\n- "+json.dumps(record,ensure_ascii=False)+"\n- NEXT "+next_work+"; product/AI/Local HOLD.\n"
    c=atomic_report(pin,old,plan,report,body)
    return dict(status="NEXT_RESULT_ATOMICALLY_SEALED",commit=c,report=report,source_review=more,next=next_work,product_acceptance=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("reconcile","dispatch","next","seal"));p.add_argument("--receiver");p.add_argument("--origin");p.add_argument("--source");p.add_argument("--parent-run");p.add_argument("--next-run");a=p.parse_args()
    if a.mode=="dispatch":save("mvp-next-dispatch.json",dispatch())
    elif a.mode=="seal":save("mvp-next-seal.json",seal_next(number(a.next_run)))
    elif a.mode=="reconcile":save("mvp-reconcile.json",reconcile(number(a.receiver),number(a.origin),a.source))
    else:save("mvp-next-result.json",next_job(number(a.origin),a.source,number(a.parent_run),number(a.receiver)))
if __name__=="__main__":main()
