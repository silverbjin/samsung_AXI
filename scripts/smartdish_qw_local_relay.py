"""Inert local receipt/ACK transport using existing gh auth. No raw archive upload."""
import argparse,base64,json,os,subprocess,tarfile,time
from datetime import datetime,timezone
from pathlib import Path
from smartdish_qw_copilot_scope import REPO,BRANCH,HEX,require
from smartdish_qw_terminal import canonical,sha,HASH
from smartdish_qw_ci_collect import decode,read_api
from smartdish_qw_local_spool import Spool,atomic_json,file_sha
from smartdish_qw_local_receipt import start,finish,enqueue_terminal
from smartdish_qw_local_dispatch import (HOST,ACK_WORKFLOW,artifact_json,build_mailbox,
    admit_mailbox,envelope,check_envelope)

RECEIPT_PATH=".github/smartdish/qw_copilot/local_transport_receipt.json"
def now():return datetime.now(timezone.utc).isoformat()
def api(path,body=None):
    cmd=["gh","api","-X","GET" if body is None else "POST","repos/"+REPO+"/"+path]
    if body is not None:cmd+=["--input","-"]
    return subprocess.check_output(cmd,input=None if body is None else json.dumps(body).encode(),
                                   timeout=25,stderr=subprocess.DEVNULL)
def refname(eid):
    require(type(eid) is str and HASH.fullmatch(eid),"EVENT_ID")
    return "refs/heads/ci/qw-copilot-local-"+eid
def head(get=api):return decode(get("git/ref/heads/"+BRANCH))["object"]["sha"]

def publish(mailbox,event,get=api):
    eid,digest=check_envelope(mailbox,event);parent=mailbox["ledger_head"]
    require(head(get)==parent,"STALE_HEAD")
    # Existing durable marker means no blind repeat dispatch after uncertain POST.
    try:
        existing=decode(get("git/ref/"+refname(eid).removeprefix("refs/")))
    except subprocess.CalledProcessError:
        existing=None
    if existing is not None:
        old=read_receipt(eid,existing["object"]["sha"],get)
        require(old["digest"]==digest,"RECEIPT_CONFLICT")
        return dict(status="EXISTING_RECEIPT_HOLD",event_id=eid,receipt_commit=existing["object"]["sha"])
    record=dict(schema=1,mailbox=mailbox,event=event,event_id=eid,digest=digest)
    base=decode(get("git/commits/"+parent))["tree"]["sha"]
    tree=decode(get("git/trees",{"base_tree":base,"tree":[dict(path=RECEIPT_PATH,
         mode="100644",type="blob",content=canonical(record).decode()+"\n")]}))["sha"]
    commit=decode(get("git/commits",{"message":"test: inert local transport receipt "+eid,
          "tree":tree,"parents":[parent]}))["sha"]
    require(HEX.fullmatch(commit),"COMMIT")
    # Atomic create only, no ref replacement. Exception means stop and reconcile.
    created=decode(get("git/refs",{"ref":refname(eid),"sha":commit}))
    require(created["ref"]==refname(eid) and created["object"]["sha"]==commit,"REF")
    require(read_receipt(eid,commit,get)==record,"REMOTE_RECEIPT_MISMATCH")
    require(head(get)==parent,"STALE_AFTER_RECEIPT")
    get("actions/workflows/smartdish-qw-terminal-relay.yml/dispatches",
        {"ref":BRANCH,"inputs":{"producer_kind":"local_ack","receipt_event_id":eid,"receipt_commit":commit}})
    return dict(status="INERT_LOCAL_RECEIPT_DISPATCH_ACCEPTED",event_id=eid,receipt_commit=commit)

def read_receipt(eid,commit,get=api):
    require(type(commit) is str and HEX.fullmatch(commit),"COMMIT")
    ref=decode(get("git/ref/"+refname(eid).removeprefix("refs/")))
    require(ref["object"]["sha"]==commit,"RECEIPT_REF")
    info=decode(get("commits/"+commit))
    require(info["sha"]==commit and len(info["parents"])==1 and
            len(info["files"])==1 and info["files"][0]["filename"]==RECEIPT_PATH and
            info["files"][0]["status"]=="added","RECEIPT_DIFF")
    obj=decode(get("contents/"+RECEIPT_PATH+"?ref="+commit))
    require(obj["encoding"]=="base64" and obj["size"]<=65536,"RECEIPT_SIZE")
    record=decode(base64.b64decode(obj["content"]))
    require(set(record)=={"schema","mailbox","event","event_id","digest"} and record["schema"]==1,
            "RECORD_SCHEMA")
    ident,digest=check_envelope(record["mailbox"],record["event"])
    require(eid==ident==record["event_id"] and digest==record["digest"] and
            info["parents"][0]["sha"]==record["mailbox"]["ledger_head"],"RECORD_IDENTITY")
    return record

def receive(eid,commit,current_run,current_sha,get=api):
    record=read_receipt(eid,commit,get);m=record["mailbox"]
    require(current_sha==m["ledger_head"],"RECEIVER_PIN")
    r=decode(get("actions/runs/"+str(current_run)))
    require(r["id"]==current_run and r["run_attempt"]==1 and r["event"]=="workflow_dispatch"
            and r["head_sha"]==current_sha and r["head_branch"]==BRANCH and
            r["path"].split("@")[0]==ACK_WORKFLOW and r["head_repository"]["full_name"]==REPO and
            r["repository"]["full_name"]==REPO,"ACK_RUN_IDENTITY")
    trusted=build_mailbox(m["qualification_run"],m["receiver_run"],m["source_sha"],current_sha,get)
    admit_mailbox(m,trusted,current_sha,HOST)
    return dict(status="TRANSPORT_ACK_ONLY",event_id=eid,digest=record["digest"],
        receipt_commit=commit,source_sha=m["source_sha"],ledger_head=current_sha,ack_run=current_run,
        raw_qa=False,ai_calls=0,local_dispatch=False,product_acceptance=False)

def join_ack(spool,eid,commit,run,get=api):
    record=read_receipt(eid,commit,get);m=record["mailbox"]
    meta=decode(get("actions/runs/"+str(run)))
    require(meta["status"]=="completed" and meta["conclusion"]=="success","ACK_NOT_GREEN")
    expected=receive(eid,commit,run,m["ledger_head"],get)
    payload,ack_sha=artifact_json(run,f"qw-local-transport-ack-{run}","ack.json",get)
    require(payload==expected,"ACK_PAYLOAD")
    result=spool.acknowledge(eid,record["digest"],ack_sha)
    return dict(status=result,ack_artifact_sha256=ack_sha,ack_run=run,raw_qa=False,product_acceptance=False)

def local_probe(qualification,receiver,source,controller):
    require(os.geteuid()!=0 and os.uname().nodename.lower()==HOST and
        os.environ.get("WSL_DISTRO_NAME")=="Ubuntu-24.04" and
        "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower(),"HOST_SCOPE")
    m=build_mailbox(qualification,receiver,source,controller)
    admit_mailbox(m,m,head(),os.uname().nodename.lower())
    base=Path.home()/".local/state/smartdish-qw-copilot-transport"
    base.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(not base.is_symlink() and base.stat().st_uid==os.getuid() and
            base.stat().st_mode & 0o077==0,"BASE")
    root=base/m["run_id"];root.mkdir(mode=0o700,exist_ok=False)
    s=start(root,source,m["run_id"])
    atomic_json(root/"fixture.json",dict(scope="INERT_LOCAL_TRANSPORT",mailbox_sha256=sha(canonical(m)),
            product_acceptance=False,simulation_started=False))
    archive=root/"transport.tar"
    with tarfile.open(archive,"x") as t:t.add(root/"fixture.json",arcname="fixture.json")
    finish(root,source,m["run_id"],0,False)
    e=envelope(m,s["started_at"],now(),file_sha(archive),file_sha(root/"terminal_receipt.json"))
    spool=Spool(root/"spool");require(enqueue_terminal(spool,root,e,archive)=="PENDING","SPOOL")
    return dict(publish(m,e),run_id=m["run_id"],artifact_sha256=e["artifact_sha256"],
                receipt_sha256=e["receipt_sha256"],spool_state="PENDING")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("probe","receive","ack"))
    p.add_argument("--qualification",type=int);p.add_argument("--receiver",type=int)
    p.add_argument("--source");p.add_argument("--controller");p.add_argument("--event-id")
    p.add_argument("--receipt-commit");p.add_argument("--ack-run",type=int);p.add_argument("--run-id")
    a=p.parse_args()
    if a.mode=="probe":result=local_probe(a.qualification,a.receiver,a.source,a.controller)
    elif a.mode=="receive":
        require(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF_NAME"]==BRANCH
            and os.environ["GITHUB_EVENT_NAME"]=="workflow_dispatch" and
            os.environ["GITHUB_RUN_ATTEMPT"]=="1","CONTEXT")
        result=receive(a.event_id,a.receipt_commit,int(os.environ["GITHUB_RUN_ID"]),os.environ["GITHUB_SHA"])
        Path("ack.json").write_bytes(canonical(result)+b"\n")
    else:
        from smartdish_qw_local_receipt import RUN
        require(type(a.run_id) is str and RUN.fullmatch(a.run_id),"RUN_ID")
        root=Path.home()/".local/state/smartdish-qw-copilot-transport"/a.run_id
        require(root.is_dir() and not root.is_symlink(),"RAW_ROOT")
        record=read_receipt(a.event_id,a.receipt_commit)
        require(file_sha(root/"transport.tar")==record["event"]["artifact_sha256"] and
            file_sha(root/"terminal_receipt.json")==record["event"]["receipt_sha256"],"RAW_HASH")
        result=join_ack(Spool(root/"spool"),a.event_id,a.receipt_commit,a.ack_run)
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
