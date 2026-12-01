"""Actual PERF06 RED archive admission and diagnostic-only derived input.
Never invokes ROS, changes timings, or grants motion. Full tar internal hashes.
"""
import argparse,hashlib,json,math,tarfile,zipfile,subprocess,re
from pathlib import Path,PurePosixPath
REPO="silverbjin/samsung_AXI"
RUN=46598530813
SOURCE="eef14ddc7f058710b84b76f21cf70b96edd7eaff"
ART=15463202120
ZIP_SHA="ebaa9bd58f01b24dd81d863b1e8c797925052bc107cc653fdd1508415463ceaa"
DIAG=46600976646
DIAG_ART=15463313508
DIAG_SHA="c93a0c3900e92d94693068e2a179aa0e73dc07b4c930e9d9b2dabbfdfba70d18"
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def api(path):return json.loads(subprocess.check_output(["gh","api",f"repos/{REPO}/{path}"],timeout=45))
def download(run,aid,digest,path):
    r=api(f"actions/runs/{run}")
    need(r["status"]=="completed" and r["run_attempt"]==1 and r["repository"]["full_name"]==REPO,"EVENT")
    a=[a for a in api(f"actions/runs/{run}/artifacts?per_page=100")["artifacts"] if a["id"]==aid]
    need(len(a)==1 and a[0]["expired"] is False and a[0]["digest"]=="sha256:"+digest,"ARTIFACT")
    with path.open("xb") as f:subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{aid}/zip"],stdout=f,check=True,timeout=180)
    need(sha(path)==digest,"ZIP_SHA")
def safe(n):
    p=PurePosixPath(n)
    return bool(n) and not p.is_absolute() and ".." not in p.parts and "\\" not in n and str(p)==n.rstrip("/")
def number(x):return type(x) in (float,int) and math.isfinite(x) and x>=0
def read_archive(zpath,out):
    need(sha(zpath)==ZIP_SHA,"ORIGINAL_ZIP")
    with zipfile.ZipFile(zpath) as z:
        names=z.namelist()
        need(len(names)==2 and set(names)=={"a04-live.tar.gz","a04-live.tar.gz.sha256"} and z.testzip() is None,"ZIP_SET_CRC")
        tar=out/"original.tar.gz"
        with z.open("a04-live.tar.gz") as src,tar.open("xb") as dst:
            while chunk:=src.read(1024*1024):dst.write(chunk)
        digest=sha(tar)
        need(z.read("a04-live.tar.gz.sha256").decode().split()[0]==digest,"TAR_SHA")
    seen=set();hashes={};selected={};total=0
    wanted={"SHA256SUMS","session/first-fault.json","session/architecture_shadow/startup_admitted.json","session/raw_stop/nav_events.jsonl","session/raw_stop/odom_full.jsonl","session/raw_stop/odom_manifest.json"}
    with tarfile.open(tar,"r:gz") as t:
        for m in t:
            need(safe(m.name) and m.name not in seen and (m.isfile() or m.isdir()) and not m.issparse() and m.name.split("/")[0]=="a04_live","TAR_MEMBER")
            seen.add(m.name);total+=m.size
            need(total<1_000_000_000 and len(seen)<3000 and m.size<=400_000_000,"TAR_LIMIT")
            if not m.isfile():continue
            n=m.name.removeprefix("a04_live/")
            f=t.extractfile(m);h=hashlib.sha256();buf=bytearray()
            while chunk:=f.read(1024*1024):
                h.update(chunk)
                if n in wanted:buf.extend(chunk);need(len(buf)<=40_000_000,"SELECTED_LIMIT")
            hashes[n]=h.hexdigest()
            if n in wanted:selected[n]=bytes(buf)
    index={}
    for l in selected["SHA256SUMS"].decode().splitlines():
        h,n=l.split("  ",1);n=n.removeprefix("./")
        need(safe(n) and n not in index and re.fullmatch("[0-9a-f]{64}",h),"INDEX")
        index[n]=h
    need(index=={k:v for k,v in hashes.items() if k!="SHA256SUMS"},"INTERNAL_HASH_SET")
    fault=json.loads(selected["session/first-fault.json"]);c=fault["context"]
    need(fault["reason"]=="E_MOVING_SENSOR_OR_GRAPH" and c["source_sha"]==SOURCE and str(c["run_id"])==str(RUN),"FAULT_ID")
    keys=("graph_ok","scan_age_s","odom_age_s","scan_limit_s","odom_limit_s")
    values={k:c[k] for k in keys}
    need(type(values["graph_ok"]) is bool and all(number(values[k]) for k in keys[1:]) and values["scan_limit_s"]==.8 and values["odom_limit_s"]==.3,"GATE_INPUT")
    need(not values["graph_ok"] or values["scan_age_s"]>values["scan_limit_s"] or values["odom_age_s"]>values["odom_limit_s"],"FAULT_NOT_REPRODUCED")
    startup=json.loads(selected["session/architecture_shadow/startup_admitted.json"])
    need(startup["source_sha"]==SOURCE and startup["run_id"]==str(RUN) and startup["motion_authorization"]=="NONE","STARTUP_ID")
    manifest=json.loads(selected["session/raw_stop/odom_manifest.json"])
    need(manifest["source_sha"]==SOURCE and manifest["run_id"]==str(RUN) and manifest["odom_sha256"]==hashes["session/raw_stop/odom_full.jsonl"] and manifest["nav_sha256"]==hashes["session/raw_stop/nav_events.jsonl"],"TRACE_HASH")
    events=[json.loads(x) for x in selected["session/raw_stop/nav_events.jsonl"].splitlines()]
    odom=[json.loads(x) for x in selected["session/raw_stop/odom_full.jsonl"].splitlines()]
    need(len(events)==manifest["nav_events"] and len(odom)==manifest["odom_callbacks"],"TRACE_COUNT")
    for rows in (events,odom):
        need(all(r["seq"]==i and r["source_sha"]==SOURCE and r["run_id"]==str(RUN) for i,r in enumerate(rows,1)) and all(a["steady_ns"]<=b["steady_ns"] for a,b in zip(rows,rows[1:])),"TRACE_ID_ORDER")
    accepted=[r for r in events if r["kind"]=="accepted" and r["steady_ns"]<=fault["steady_ns"]]
    need(accepted and startup["admitted_steady_s"]*1e9<accepted[0]["steady_ns"],"STARTUP_BEFORE_ACCEPT")
    latest=accepted[-1];before=[r for r in odom if r["steady_ns"]<=fault["steady_ns"]];after=[r for r in odom if r["steady_ns"]>fault["steady_ns"]]
    need(before,"TRACE_BEFORE")
    return dict(scope="READ_ONLY_ACTUAL_RED_GATE_INPUT_NOT_CAUSAL_PROOF",source_sha=SOURCE,run_id=str(RUN),artifact_id=ART,zip_sha256=ZIP_SHA,tar_sha256=digest,internal_files=len(index),first_fault_ns=fault["steady_ns"],gate_input=values,leg=latest["leg"],goal_uuid=latest["goal_uuid"],accepted_to_fault_ms=(fault["steady_ns"]-latest["steady_ns"])/1e6,
      startup_admitted_ns=round(startup["admitted_steady_s"]*1e9),last_stop_odom_before_fault_ms=(fault["steady_ns"]-before[-1]["steady_ns"])/1e6,next_stop_odom_after_fault_ms=(after[0]["steady_ns"]-fault["steady_ns"])/1e6 if after else None,
      original_first_fault_sha256=hashes["session/first-fault.json"],motion_authorization="NONE",owner_acceptance="HOLD")
def main(out):
    out.mkdir(parents=True,exist_ok=False)
    d=out/"diagnosis.zip";download(DIAG,DIAG_ART,DIAG_SHA,d)
    with zipfile.ZipFile(d) as z:
        need(z.testzip() is None,"DIAG_CRC")
        r=json.loads(z.read("result.json"))
        need(r["status"]=="HOLD" and not r["patch"].strip() and z.read("exit.txt").strip()==b"0","DIAG_SCOPE")
    original=out/"actual.zip";download(RUN,ART,ZIP_SHA,original)
    result=read_archive(original,out)
    (out/"fault_input.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    original.unlink();(out/"original.tar.gz").unlink();d.unlink()
    print(json.dumps(result,allow_nan=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);main(p.parse_args().out)
