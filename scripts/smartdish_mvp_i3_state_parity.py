"""Offline decoder/state parity, separate from isolated DDS and live guard qualification."""
import argparse,hashlib,json,sys
from pathlib import Path
from smartdish_mvp_i3_workload import build,CONTACT,SPOOL,LEGS,CORE,load,need
from smartdish_e_rtf80_spool import records,sha

def contact_signature(m):
    s=m.header.stamp
    return (int(s.sec),int(s.nanosec),tuple((str(h.collision1.name),str(h.collision2.name)) for h in m.contacts))

class Pair:
    def __init__(self,python_state,native_state,decode,project,contact_sources):
        self.a=python_state;self.b=native_state;self.decode=decode;self.project=project;self.sources=contact_sources
        self.count=0;self.contacts=0
        self.a.active=True;self.b.active=True
    def feed(self,topic,raw,original_ns):
        m=self.decode(topic,raw);at=original_ns/1e9
        if topic in self.sources:
            n=self.project(raw)
            need(contact_signature(m)==contact_signature(n),"PARITY_CONTACT_SIGNATURE")
            self.a.on_contact(m,topic,self.sources[topic],at)
            self.b.on_contact(n,topic,self.sources[topic],at);self.contacts+=1
        else:
            need(topic in CORE,"PARITY_TOPIC")
            # Both deployed paths use the official Python deserializer for core CDR.
            getattr(self.a,"on_"+topic[1:])(m,at)
            getattr(self.b,"on_"+topic[1:])(self.decode(topic,raw),at)
        self.count+=1
        if self.count%1000==0:self.check()
    def check(self):
        a=self.a.snapshot();b=self.b.snapshot()
        need(a==b,"PARITY_STATE")
        return a
    def finish(self,expected):
        need(self.count==expected and self.contacts>0,"PARITY_COUNT")
        return dict(count=self.count,contact_count=self.contacts,state=self.check(),equal=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--run-dir",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--projection",type=Path,required=True);p.add_argument("--projection-sha",required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    from smartdish_e_arch_safety_inputs import SafetyInputState
    from smartdish_e_arch_contact_projection import Projection
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message
    m=build(a.run_dir);need(json.loads(a.manifest.read_bytes())==m,"PARITY_MANIFEST")
    root=a.run_dir/"a04_live";sources=load(root/"session/static/contact_sources.json",CONTACT)
    need(a.projection.is_file() and not a.projection.is_symlink() and sha(a.projection)==a.projection_sha,"PARITY_PROJECTION_HASH")
    # The supplied projection must be an exact indexed member of the sealed original archive tree.
    index={}
    for line in (root/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1);n=n.removeprefix("./")
        need(n not in index,"PARITY_ARCHIVE_INDEX_DUPLICATE");index[n]=h
    key=a.projection.resolve().relative_to(root.resolve()).as_posix()
    need(index.get(key)==a.projection_sha,"PARITY_PROJECTION_ARCHIVE_BINDING")
    schema=CORE|{t:"ros_gz_interfaces/msg/Contacts" for t in sources};types={t:get_message(y) for t,y in schema.items()}
    project=Projection(a.projection,a.projection_sha)
    pairs={leg:Pair(SafetyInputState(),SafetyInputState(),lambda t,b:deserialize_message(b,types[t]),project.decode,sources) for leg in LEGS}
    sp=root/"session/architecture_shadow/raw/raw.spool"
    with sp.open("rb") as f:
        for _,t,y,b,at in records(f,m["spool_records"]):
            if t not in schema:continue
            need(y==schema[t],"PARITY_TYPE")
            for leg,w in m["windows"].items():
                if w["start_ns"]<=at<=w["end_ns"]:
                    pairs[leg].feed(t,b,at);break
    need(sha(sp)==SPOOL,"PARITY_SOURCE_DRIFT")
    windows={k:pairs[k].finish(sum(v["count"] for v in m["windows"][k]["topics"].values())) for k in LEGS}
    result=dict(scope="MVP_I3_OFFLINE_DECODER_STATE_PARITY_ONLY",source_sha=m["source_sha"],run_id=m["run_id"],
        archive_sha256=m["archive_sha256"],spool_sha256=SPOOL,projection_sha256=a.projection_sha,windows=windows,
        projection_receipt=project.receipt(m["source_sha"],m["run_id"],{k:v["contact_count"] for k,v in windows.items()}),
        dds_transport="SEPARATE_RECEIPT_REQUIRED",live_safety="NOT_RUN",product_acceptance=False,motion_authorization="NONE")
    with a.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps({"scope":result["scope"],"windows":{k:v["count"] for k,v in windows.items()},"sha256":sha(a.out)}))
if __name__=="__main__":main()
