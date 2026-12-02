"""RTF05 bounded offline TF evidence reconstruction; no ROS or motion authority."""
import gzip,hashlib,json,math,os,tempfile
from pathlib import Path
MAX_LOGICAL=2_000_000_000
MAX_ROW=16_000_000
def need(ok,code):
    if not ok:raise ValueError(code)
def reconstruct(safety,tf,*,source,run):
    safety=Path(safety);tf=Path(tf)
    receipt=json.loads((safety/"writer_receipt.json").read_text())
    need(receipt["scope"]=="DERIVED_SHADOW_HISTORY_NOT_RAW_CDR" and receipt["complete"] is True and receipt["stopped"] is True and receipt["dropped"]==0 and receipt["error"] is None and receipt["motion_authorization"]=="NONE" and type(receipt["written"]) is int and receipt["written"]==receipt["received"]>0,"RTF05_WRITER")
    need(tf.is_dir() and not tf.is_symlink() and not any((tf/n).exists() for n in ("history.jsonl","snapshot.json","offline_receipt.json")),"RTF05_DESTINATION")
    h=hashlib.sha256();hh=hashlib.sha256();last=-1.;prev=-1.;count=selected=total=0;snapshot=None
    with tempfile.TemporaryDirectory(dir=tf) as tmp:
        tmp=Path(tmp)
        with gzip.open(safety/"history.jsonl.gz","rb") as f,(tmp/"history.jsonl").open("xb") as dest:
            while True:
                line=f.readline(MAX_ROW+1)
                if not line:break
                total+=len(line);need(len(line)<=MAX_ROW and total<=MAX_LOGICAL and line.endswith(b"\n"),"RTF05_LIMIT")
                h.update(line);row=json.loads(line);count+=1
                at=row["steady_s"];pose=row["pose_tf"]
                need(type(at) in (int,float) and math.isfinite(at) and at>=prev and row["health_seq"]==count and row["source_sha"]==source and str(row["run_id"])==str(run) and row["motion_authorization"]=="NONE" and pose["motion_authorization"]=="NONE" and pose["now_steady_s"]==at,"RTF05_ROW_ID")
                prev=at
                if at-last>=.1:
                    snapshot=json.dumps(pose,allow_nan=False,separators=(",",":")).encode()
                    b=snapshot+b"\n";dest.write(b);hh.update(b);selected+=1;last=at
            dest.flush();os.fsync(dest.fileno())
        need(count==receipt["written"] and h.hexdigest()==receipt["logical_sha256"] and selected>0,"RTF05_LOGICAL_HASH")
        (tmp/"snapshot.json").write_bytes(snapshot)
        r=dict(result="RTF05_OFFLINE_TF_RECONSTRUCTION_PASS",source_sha=source,run_id=str(run),safety_rows=count,tf_rows=selected,logical_sha256=h.hexdigest(),history_sha256=hh.hexdigest(),snapshot_sha256=hashlib.sha256(snapshot).hexdigest(),motion_authorization="NONE",runtime_activation=False,goal_pass=False)
        (tmp/"offline_receipt.json").write_text(json.dumps(r,indent=2)+"\n")
        # Receipt is last; incomplete publication never constitutes PASS.
        for name in ("history.jsonl","snapshot.json","offline_receipt.json"):
            os.link(tmp/name,tf/name)
    return r
