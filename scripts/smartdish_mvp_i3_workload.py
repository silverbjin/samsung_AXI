"""MVP I3 original mixed workload manifest. Offline only; no ROS or motion authority."""
import collections,hashlib,json,re
from pathlib import Path
from smartdish_e_rtf80_spool import records,sha

SOURCE="34a27362e104d8c4b358b11e023f23012c19010d"
RUN="20261204T100315Z-306023"
ARCHIVE="c2918715b0baf5c2bcb8010353a6c0f5de369c355f8c3d7fd35cdce8891c7b11"
REVIEW="cc71e58dde967aff2880fd6c1fad297576d6c33666576ce4e974b70ed007b235"
RECEIPT="c8c7dd51215739b6b186b4b0a1f2cb64964f9d805159d984060e7e0af14d250f"
CONTACT="3407edf4d8023702d99dc2c7060a109d2b6c1951c3e20b7454001fbf53950aa9"
SPOOL="399e94b47ecdc63e84f942c87589ce36ce981441804bb42aa83a614fefd4d5e7"
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
CORE={"/clock":"rosgraph_msgs/msg/Clock","/odom":"nav_msgs/msg/Odometry","/scan":"sensor_msgs/msg/LaserScan"}
def need(ok,code):
    if not ok:raise ValueError("MVP_I3_"+code)
def load(p,expected):
    need(p.is_file() and not p.is_symlink() and sha(p)==expected,"INPUT_SHA")
    return json.loads(p.read_bytes())
def summarize(rows,schema,windows):
    need(tuple(windows)==LEGS,"WINDOWS")
    prev=-1
    for start,end in windows.values():
        need(type(start) is int and type(end) is int and prev<start<end,"WINDOW_ORDER")
        prev=end
    acc={k:collections.Counter() for k in LEGS}
    dig={k:collections.defaultdict(hashlib.sha256) for k in LEGS}
    last={k:{} for k in LEGS};gap={k:collections.Counter() for k in LEGS}
    bounds={k:{} for k in LEGS};extra=collections.Counter();total=0
    for seq,topic,typ,raw,at in rows:
        total+=1
        if topic not in schema:
            extra[topic]+=1
            continue
        need(typ==schema[topic],"TOPIC_TYPE")
        for k,(start,end) in windows.items():
            if start<=at<=end:
                acc[k][topic]+=1
                dig[k][topic].update(hashlib.sha256(raw).digest())
                if topic in last[k]:gap[k][topic]=max(gap[k][topic],at-last[k][topic])
                last[k][topic]=at
                bounds[k].setdefault(topic,[seq,seq])[1]=seq
                break
    out={}
    for k in LEGS:
        need(all(acc[k][t]>0 for t in CORE),"MISSING_CORE")
        need(any(acc[k][t]>0 for t in schema if t not in CORE),"MISSING_CONTACT")
        out[k]={"start_ns":windows[k][0],"end_ns":windows[k][1],"topics":{t:{"type":schema[t],"count":acc[k][t],"ordered_payload_digest":dig[k][t].hexdigest(),"max_original_gap_ns":gap[k][t],"source_sequence_bounds":bounds[k][t]} for t in sorted(acc[k])}}
    return out,dict(extra),total
def build(run_dir):
    d=Path(run_dir);p=d/"a04_live/session";a=p/"architecture_shadow/raw"
    rr=load(a/"native_receipt.json",RECEIPT);rv=load(d/"i2_raw_review.json",REVIEW);cs=load(p/"static/contact_sources.json",CONTACT)
    need(rr["source_sha"]==rv["source_sha"]==SOURCE and rr["run_id"]==rv["run_id"]==RUN and rv["archive_sha256"]==ARCHIVE and rv["archive_index_verified"] is True,"IDENTITY")
    need(rr["complete"] is True and rr["writer_stopped"] is True and rr["received"]==rr["written"]==497246 and rr["dropped"]==0 and rr["spool_sha256"]==SPOOL,"WRITER")
    need(len(cs)==28 and all(re.fullmatch(r"/smartdish/a04/contact/c[0-9]{3}",t) for t in cs),"CONTACT_SET")
    schema=CORE|{t:"ros_gz_interfaces/msg/Contacts" for t in cs}
    windows={}
    for k in LEGS:
        v=rv["legs"][k];need(v["terminal"]=="SUCCEEDED" and v["stop_review"]=="RAW_STOP_DWELL_REPLAY_PASS","SOURCE_STOP")
        windows[k]=(v["rtf"]["start_ns"],v["rtf"]["end_ns"])
    sp=a/"raw.spool";need(sp.is_file() and not sp.is_symlink() and sha(sp)==SPOOL,"SPOOL_SHA")
    with sp.open("rb") as f:out,extra,total=summarize(records(f,rr["written"]),schema,windows)
    need(total==rr["written"] and sha(sp)==SPOOL,"SOURCE_DRIFT")
    return dict(scope="MVP_I3_ORIGINAL_MIXED_WORKLOAD_OFFLINE_ONLY",source_sha=SOURCE,run_id=RUN,archive_sha256=ARCHIVE,spool_sha256=SPOOL,spool_records=total,source_mppi=1500,windows=out,excluded_topics=extra,qualification="NOT_RUN",dds_zero_loss="NOT_VERIFIED",product_acceptance=False,motion_authorization="NONE")
if __name__=="__main__":
    import sys
    print(json.dumps(build(sys.argv[1]),indent=2,allow_nan=False))
