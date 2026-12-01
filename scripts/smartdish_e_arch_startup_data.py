"""CI nominal observer startup evidence only; no control or safety authority.
Original callback times; no threshold relaxation, no motion command, no latch reset.
"""
import json
import math
import os
import time
from pathlib import Path

FLAG="SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE"
TOPICS={"/clock":(.3,3),"/odom":(.3,3),"/scan":(.8,1),
        "/smartdish/product/gz_pose/waffle_pi":(.5,1)}
CHECKS=("E_MOVING_SENSOR_OR_GRAPH","SCAN_FRESHNESS","ODOM_FRESHNESS",
        "CLOCK_EPOCH","CONTACT_OBSERVATION","RAW_ROBOT_POSE_STALE_OR_INVALID",
        "ARCH_REQUIRED_SENSOR_INPUT_HEALTH","ARCH_CONTACT_GRAPH")

def enabled():
    return os.environ.get(FLAG)=="1"

def atomic(path,data):
    path=Path(path)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,sort_keys=True,allow_nan=False)+"\n")
    os.replace(tmp,path)

def fresh(now,at,limit):
    return type(at) in (int,float) and math.isfinite(at) and 0<=now-at<=limit

class RawStartup:
    def __init__(self,path,source,run):
        self.path=Path(path);self.source=source;self.run=str(run)
        self.rows={};self.last=0.;self.finished=False
    def receive(self,topic,at):
        if topic in TOPICS or topic.startswith("/smartdish/a04/contact/") or topic=="/arch_fixture/contact":
            old=self.rows.get(topic,{"count":0})
            self.rows[topic]={"count":old["count"]+1,"at":at}
    def publish(self,now,recorder):
        if (self.path.parent.parent/"startup_admitted.json").exists():
            self.finished=True;return
        if now-self.last<.1:return
        self.last=now
        atomic(self.path,dict(source_sha=self.source,run_id=self.run,kind="RAW",
            steady_s=now,topics=self.rows,dropped=recorder.buffer.dropped,
            writer_error=recorder.writer_error,motion_authorization="NONE"))

def safety_record(row):
    i=row["inputs"]
    return dict(source_sha=row["source_sha"],run_id=row["run_id"],kind="SAFETY",
        steady_s=row["steady_s"],identity=row["identity"],motion_authorization="NONE",
        checks={k:row["verdict"]["checks"][k]["status"] for k in CHECKS},
        scan_at=i["scan_at"],odom_at=i["odom_at"],clock=i["clock_observation"],
        robot_at=(i["robot"] or {}).get("steady_s"),contact_seen=i["contact"]["seen"],
        contact_fault=i["contact"]["fault"],input_faults=i["input_faults"])

def safety_publish(path,row,writer=None):
    path=Path(path)
    if (path.parent.parent/"startup_admitted.json").exists():return True
    record=safety_record(row)
    if writer is not None:
        record["writer_dropped"]=writer.dropped;record["writer_error"]=writer.error
    atomic(path,record)
    return False

def evaluate(raw,safety,source,run,now):
    """Both independent streams must have actual received data before first arm."""
    try:
        for kind,row in (("RAW",raw),("SAFETY",safety)):
            if row["kind"]!=kind or row["source_sha"]!=source or row["run_id"]!=str(run) or row["motion_authorization"]!="NONE" or not fresh(now,row["steady_s"],.3):
                return False
        if raw["dropped"]!=0 or raw["writer_error"] is not None:return False
        for topic,(age,count) in TOPICS.items():
            item=raw["topics"][topic]
            if type(item["count"]) is not int or item["count"]<count or not fresh(now,item["at"],age):return False
        if not any((t.startswith("/smartdish/a04/contact/") or t=="/arch_fixture/contact") and type(v["count"]) is int and v["count"]>0 for t,v in raw["topics"].items()):return False
        if safety.get("writer_dropped",0)!=0 or safety.get("writer_error") is not None:return False
        if safety["identity"] is not None or safety["input_faults"] or safety["contact_fault"] is not None or safety["contact_seen"] is not True:return False
        if set(safety["checks"])!=set(CHECKS) or any(v!="PASS" for v in safety["checks"].values()):return False
        return (fresh(now,safety["scan_at"],.8) and fresh(now,safety["odom_at"],.3)
            and fresh(now,safety["robot_at"],.5) and safety["clock"]["unique"]>=3
            and fresh(now,safety["clock"]["at"],.3))
    except (KeyError,TypeError,ValueError,AttributeError):
        return False

def read_pair(root,source,run,now=None):
    root=Path(root)
    try:
        raw=json.loads((root/"raw/startup_data.json").read_text())
        safety=json.loads((root/"safety/startup_data.json").read_text())
    except (OSError,ValueError):
        return None
    now=time.monotonic() if now is None else now
    if not evaluate(raw,safety,source,run,now):return None
    return dict(scope="CI_NOMINAL_OBSERVATION_STARTUP_ONLY",source_sha=source,
                run_id=str(run),admitted_steady_s=now,raw=raw,safety=safety,
                motion_authorization="NONE")
