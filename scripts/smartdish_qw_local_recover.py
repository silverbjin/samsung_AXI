"""Bounded restart recovery of an existing inert Local receipt. No new dispatch.
Use existing GitHub auth; no product execution, credential changes or AI.
"""
import argparse,fcntl,json,os,subprocess,time
from pathlib import Path
from urllib.parse import urlencode
from smartdish_qw_copilot_scope import REPO,BRANCH,require
from smartdish_qw_terminal import HASH,TRANSPORT_SCOPE
from smartdish_qw_ci_collect import decode,integer
from smartdish_qw_local_spool import Spool,file_sha
from smartdish_qw_local_receipt import RUN
from smartdish_qw_local_dispatch import HOST,ACK_WORKFLOW
from smartdish_qw_local_relay import api,head,refname,read_receipt,join_ack
from smartdish_qw_copilot_reconcile import PLAN,remote_bytes,journal,seal_transport

TITLE="QW local ACK "
MAX_RECORDS=64
WORKFLOW="smartdish-qw-terminal-relay.yml"

def result(route,eid=None,**fields):
    return dict(route=route,event_id=eid,dispatch_authorized=False,
                product_acceptance=False,**fields)

def discover_ack(record,get=api):
    eid=record["event_id"];source=record["mailbox"]["ledger_head"]
    require(HASH.fullmatch(eid),"EVENT_ID")
    q=urlencode(dict(branch=BRANCH,event="workflow_dispatch",head_sha=source,per_page=100))
    listing=decode(get("actions/workflows/"+WORKFLOW+"/runs?"+q))
    rows=listing["workflow_runs"]
    if listing["total_count"]!=len(rows):return result("HOLD_ACK_LIST_TRUNCATED",eid)
    matched=[r for r in rows if r.get("display_title")==TITLE+eid]
    if not matched:return result("HOLD_ACK_NOT_DISCOVERED",eid)
    if len(matched)!=1:return result("HOLD_ACK_DUPLICATE",eid)
    r=matched[0]
    if not (integer(r.get("id")) and r.get("run_attempt")==1 and
            r.get("head_sha")==source and r.get("head_branch")==BRANCH and
            r.get("event")=="workflow_dispatch" and r.get("repository",{}).get("full_name")==REPO and
            r.get("head_repository",{}).get("full_name")==REPO and
            r.get("path","").split("@")[0]==ACK_WORKFLOW):
        return result("HOLD_ACK_IDENTITY",eid)
    if r.get("status")!="completed":return result("WAIT_ACK",eid,ack_run=r["id"])
    if r.get("conclusion")!="success":return result("HOLD_ACK_RED",eid,ack_run=r["id"])
    return result("ACK_READY",eid,ack_run=r["id"])

def recover_one(root,eid,get=api,join=join_ack,seal=seal_transport):
    """Recover only already published transport receipts. No blind redispatch.
    New code uses the existing read/ACK/report validators, not a second validator.
    """
    root=Path(root)
    require(root.is_dir() and not root.is_symlink() and RUN.fullmatch(root.name),"ROOT")
    require(type(eid) is str and HASH.fullmatch(eid),"EVENT_ID")
    spool=Spool(root/"spool")
    fd=os.open(spool.root/".recovery-lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return result("WAIT_RECOVERY_LOCK",eid)
        with spool.locked():
            local=spool._load(spool._path(eid))
        event=local["event"]
        require(event["scope_id"]==TRANSPORT_SCOPE and event["run_id"]==root.name,
                "TRANSPORT_ONLY")
        if local["state"]=="REJECTED":return result("HOLD_REJECTED",eid)
        current=head(get);plan=decode(remote_bytes(PLAN,current,get));j=journal(plan)
        processed=j["processed"].get(eid)
        if processed is not None:
            if processed["digest"]!=local["digest"]:return result("HOLD_CONFLICT",eid)
            if local["state"]=="ACKED":
                return result("ALREADY_SEALED_NOOP",eid)
        for name,key in (("transport.tar","artifact_sha256"),("terminal_receipt.json","receipt_sha256")):
            f=root/name
            require(f.is_file() and not f.is_symlink() and file_sha(f)==event[key],"RAW_HASH")
        # A missing, inaccessible or ambiguous ref is a HOLD, not a permission to POST.
        try:commit=decode(get("git/ref/"+refname(eid).removeprefix("refs/")))["object"]["sha"]
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,OSError):
            return result("HOLD_RECEIPT_UNPROVEN",eid)
        record=read_receipt(eid,commit,get)
        require(record["event"]==event and record["digest"]==local["digest"],"RECEIPT_CONFLICT")
        # For legacy events use the exact ACK run already stored in the verified plan.
        known={x["ack_run"] for x in plan["units"][4]["evidence"]
               if type(x) is dict and x.get("event_id")==eid
               and x.get("receipt_commit")==commit and integer(x.get("ack_run"))}
        if len(known)>1:return result("HOLD_ACK_DUPLICATE",eid)
        if known:ack_run=next(iter(known))
        else:
            d=discover_ack(record,get)
            if d["route"]!="ACK_READY":return d
            ack_run=d["ack_run"]
        verified=join(spool,eid,commit,ack_run,get)
        require(verified["status"] in ("ACKED","DUPLICATE_NOOP"),"ACK_RESULT")
        # Re-read current HEAD; seal uses exact parent and non-force update.
        latest=head(get)
        sealed=seal(latest,eid,commit,ack_run,root.name,get)
        require(sealed.get("status")=="ATOMIC_REPORT_COMMIT_VERIFIED" or
                sealed.get("route")=="DUPLICATE_NOOP","REPORT_RESULT")
        return result("RECOVERED_EXISTING_EVENT",eid,ack_run=ack_run,seal=sealed)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired,OSError):
        return result("HOLD_IO_OR_API_UNAVAILABLE",eid)
    finally:os.close(fd)

def scan_once(base):
    base=Path(base)
    if not base.exists():return [result("NO_EXISTING_TRANSPORT")]
    require(base.is_dir() and not base.is_symlink() and base.stat().st_uid==os.getuid()
            and base.stat().st_mode & 0o077==0,"BASE")
    roots=sorted(p for p in base.iterdir() if RUN.fullmatch(p.name))
    require(len(roots)<=MAX_RECORDS,"SCAN_LIMIT")
    outcomes=[]
    for root in roots:
        require(root.is_dir() and not root.is_symlink(),"ROOT")
        sp=root/"spool"
        if not sp.is_dir() or sp.is_symlink():
            outcomes.append(result("HOLD_MISSING_SPOOL",run_id=root.name));continue
        spool=Spool(sp)
        with spool.locked():records=sorted(p for p in sp.glob("*.json"))
        require(len(records)<=MAX_RECORDS,"SCAN_LIMIT")
        for p in records:
            require(HASH.fullmatch(p.stem),"EVENT_ID")
            try:outcomes.append(recover_one(root,p.stem))
            except (ValueError,KeyError,TypeError):outcomes.append(result("HOLD_INVALID_EVIDENCE",p.stem))
    return outcomes or [result("NO_EXISTING_TRANSPORT")]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--watch-seconds",type=int,default=0)
    p.add_argument("--interval",type=int,default=5)
    a=p.parse_args()
    require(0<=a.watch_seconds<=300 and 5<=a.interval<=60,"WATCH_BOUND")
    require(os.geteuid()!=0 and os.uname().nodename.lower()==HOST and
            os.environ.get("WSL_DISTRO_NAME")=="Ubuntu-24.04" and
            "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower(),"HOST_SCOPE")
    base=Path.home()/".local/state/smartdish-qw-copilot-transport"
    deadline=time.monotonic()+a.watch_seconds
    while True:
        print(json.dumps(scan_once(base),sort_keys=True),flush=True)
        if a.watch_seconds==0 or time.monotonic()+a.interval>deadline:break
        time.sleep(a.interval)
if __name__=="__main__":main()
