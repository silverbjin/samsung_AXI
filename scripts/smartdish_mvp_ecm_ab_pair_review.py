"""Offline I1-E pair reviewer: reuse verified per-arm receipts, normalize only exact BT path.

No motion, no change to the immutable runtime, no QA_FULL promotion.
"""
import argparse,copy,hashlib,json,tarfile
from pathlib import Path
import yaml
from smartdish_mvp_ecm_ab import compare,need,arm_for_run
from smartdish_qw_p4_mppi import normalized_digest
from smartdish_qw_to_return_p0 import sha256

PREFIX="a04_live/"
STATIC="session/static/"
SELECT={"SHA256SUMS","session/evidence.json",STATIC+"live_nav2.yaml",
        STATIC+"nav_recovery.safe.xml",STATIC+"nav_recovery.original.xml",
        STATIC+"nav_recovery_manifest.json"}

def digest(b):return hashlib.sha256(b).hexdigest()
def load_selected(archive,expected):
    need(sha256(archive)==expected,"SEALED_ARCHIVE_SHA")
    files={}
    with tarfile.open(archive,"r|gz") as stream:
        for member in stream:
            if not member.name.startswith(PREFIX):continue
            rel=member.name[len(PREFIX):]
            if rel not in SELECT:continue
            need(member.isfile() and not member.issparse() and rel not in files and 0<member.size<=20_000_000,"SELECTED_MEMBER")
            b=stream.extractfile(member).read()
            need(len(b)==member.size,"SELECTED_SIZE");files[rel]=b
    need(set(files)==SELECT,"SELECTED_SET")
    idx={}
    for line in files["SHA256SUMS"].decode().splitlines():
        h,n=line.split("  ",1);n=n.removeprefix("./")
        need(n not in idx,"INDEX_DUP");idx[n]=h
    for rel in SELECT-{"SHA256SUMS"}:
        need(idx.get(rel)==digest(files[rel]),"SELECTED_SHA")
    return files

def normalized_params(files,receipt):
    e=json.loads(files["session/evidence.json"])
    need(e["source_sha"]==receipt["source_sha"] and e["run_id"]==receipt["run_id"],"PARAM_ID")
    raw=files[STATIC+"live_nav2.yaml"];cfg=yaml.safe_load(raw)
    recovery=json.loads(files[STATIC+"nav_recovery_manifest.json"])
    need(recovery==e["nav_recovery_policy"],"BT_MANIFEST")
    live=e["live_nav_recovery_policy"]
    suffix="/"+receipt["source_sha"]+"/runs/"+receipt["run_id"]+"/a04_live/session/static/nav_recovery.safe.xml"
    need(recovery["generated_path"].endswith(suffix) and recovery["backup_removed"] is True,"BT_PATH")
    need(digest(files[STATIC+"nav_recovery.safe.xml"])==recovery["generated_sha256"]==live["bt_sha256"]
         and digest(files[STATIC+"nav_recovery.original.xml"])==recovery["original_sha256"]
         and live["bt_path"]==recovery["generated_path"],"BT_CONTENT")
    need(live["controller"]==recovery["expected_controller_params"],"BT_LIVE_CONTROLLER")
    need(digest(raw)==e["params_sha256"]==receipt["fingerprint"]["params"],"RAW_PARAMS_SHA")
    need(cfg["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"]==2000,"MPPI_BASELINE")
    return normalized_digest(cfg,recovery)

def transfer_scope(files):
    """Only gate the leg that needs a transfer, retaining valid earlier legs."""
    moving=json.loads(files["session/evidence.json"])["moving"]
    events=moving["transfers"]
    load=[x for x in events if x.get("operation")=="LOAD"]
    unload=[x for x in events if x.get("operation")=="UNLOAD"]
    loaded=[x for x in moving["legs"] if x.get("leg")=="TO_RETURN"]
    ids=load[0].get("entity_ids",[]) if len(load)==1 else []
    load_ok=(len(load)==1 and load[0].get("status")=="ACK"
             and len(ids)==len(set(ids))==3 and len(loaded)==1
             and set(map(str,loaded[0].get("loaded_entity_ids") or []))==set(ids))
    unload_ok=(load_ok and len(unload)==1 and unload[0].get("status")=="ACK"
               and unload[0].get("entity_ids")==ids
               and events.index(load[0])<events.index(unload[0]))
    return {"TO_TABLE":"NOT_REQUIRED","TO_RETURN":"PASS" if load_ok else "HOLD_LOAD_ID",
            "TO_HOME":"PASS" if unload_ok else "HOLD_UNLOAD_ID"}

def joined(directory,receipt_sha,release):
    d=Path(directory);raw=(d/"i1_e_raw_review.json").read_bytes()
    need(digest(raw)==receipt_sha,"REVIEW_SHA")
    r=json.loads(raw)
    need(r["archive_index_verified"] is True and r["arm"]==arm_for_run(release,r["run_id"])["arm"],"REVIEW_SCOPE")
    arc=d/"a04-live.tar.gz"
    need((d/"a04-live.tar.gz.sha256").read_text().split()[0]==r["archive_sha256"],"SIDECAR")
    files=load_selected(arc,r["archive_sha256"])
    normalized=normalized_params(files,r)
    x=copy.deepcopy(r);x["fingerprint"]["params"]=normalized
    transfer=transfer_scope(files)
    for leg,status in transfer.items():
        if status.startswith("HOLD") and x["legs"][leg].get("terminal")=="SUCCEEDED":
            x["legs"][leg]["safety_review"]=status
    return x,dict(source_sha=r["source_sha"],run_id=r["run_id"],archive_sha256=r["archive_sha256"],
        original_review_sha256=receipt_sha,raw_params_sha256=r["fingerprint"]["params"],normalized_params_sha256=normalized,transfer_review=transfer)

def main():
    p=argparse.ArgumentParser()
    for k in ("a-dir","b-dir","release","out"):p.add_argument("--"+k,required=True,type=Path)
    for k in ("a-review-sha","b-review-sha"):p.add_argument("--"+k,required=True)
    a=p.parse_args();release=json.loads(a.release.read_text())
    ra,pa=joined(a.a_dir,a.a_review_sha,release);rb,pb=joined(a.b_dir,a.b_review_sha,release)
    result=compare(ra,rb)
    result.update(reviewer_scope="OFFLINE_EXACT_BT_PATH_NORMALIZATION_ONLY",input_receipts=[pa,pb])
    with a.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
