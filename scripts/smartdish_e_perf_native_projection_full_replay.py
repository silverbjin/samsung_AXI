#!/usr/bin/env python3
"""Full historical CDR projection replay plus scoped state/fault equivalence.

No live subscriptions, no native runtime admission, no authority change.
"""
import argparse,base64,collections,gzip,hashlib,json,math,struct,tarfile,time
from pathlib import Path
from types import SimpleNamespace as NS
from smartdish_e_perf_native_projection_bench import Native,python_project,need
from smartdish_e_arch_safety_inputs import SafetyInputState

PREFIX="a04_live/session/architecture_shadow/"
def apply(state,topic,at,value,sources):
    sec,ns,pairs=value;st=NS(sec=sec,nanosec=ns)
    if topic=="/clock":state.on_clock(NS(clock=st),at)
    else:
        state.on_contact(NS(header=NS(stamp=st),contacts=[
            NS(collision1=NS(name=a),collision2=NS(name=b)) for a,b in pairs]),topic,sources[topic],at)
def replay(path,sha,pin,run,native):
    with path.open("rb") as f:need(hashlib.file_digest(f,"sha256").hexdigest()==sha,"ARCHIVE_HASH")
    h=hashlib.sha256();projection_hash=hashlib.sha256();count=0;previous=-1;selected=0;checkpoints=0
    per=collections.Counter();hits=collections.Counter();times=collections.Counter()
    old=SafetyInputState();new=SafetyInputState();old.active=new.active=True
    with tarfile.open(path,"r:gz") as t:
        sources=json.load(t.extractfile("a04_live/session/static/contact_sources.json"))
        receipt=json.load(t.extractfile(PREFIX+"raw/receipt.json"))
        need(receipt["source_sha"]==pin and str(receipt["run_id"])==run and
             receipt["recorder_integrity"]=="COMPLETE" and receipt["dropped"]==0,"RAW_ID")
        with t.extractfile(PREFIX+"raw/"+receipt["raw_file"]) as f,gzip.GzipFile(fileobj=f) as g:
            for line in g:
                h.update(line);j=json.loads(line);count+=1
                now=j["receive_steady_ns"];need(j["seq"]==count and now>=previous,"RAW_ORDER");previous=now
                raw=base64.b64decode(j["cdr_base64"],validate=True)
                need(hashlib.sha256(raw).hexdigest()==j["cdr_sha256"],"RAW_CDR")
                topic=j["topic"]
                if topic!="/clock" and topic not in sources:continue
                kind=0 if topic=="/clock" else 1
                start=time.process_time_ns();a=python_project(kind,raw);times["python_ns"]+=time.process_time_ns()-start
                start=time.process_time_ns();b=native(kind,raw);times["native_ns"]+=time.process_time_ns()-start
                need(a==b,"FIELD_DRIFT:"+str(count))
                selected+=1;per[topic]+=1;hits[topic]+=len(a[2])
                projection_hash.update((json.dumps([j["seq"],topic,now,a],ensure_ascii=True,separators=(",",":"))+"\n").encode())
                apply(old,topic,now/1e9,a,sources);apply(new,topic,now/1e9,b,sources)
                if selected%1000==0:
                    need(old.snapshot()==new.snapshot(),"STATE_DRIFT:"+str(count));checkpoints+=1
        need(count==receipt["written"]==receipt["received"] and h.hexdigest()==receipt["raw_sha256"],"RAW_HASH")
    need(old.snapshot()==new.snapshot(),"FINAL_STATE_DRIFT");checkpoints+=1
    return dict(raw_rows=count,selected_rows=selected,topic_counts=dict(per),contact_hits=dict(hits),state_checkpoints=checkpoints,
                projection_sha256=projection_hash.hexdigest(),raw_sha256=h.hexdigest(),field_equal=True,state_equal=True,
                cumulative_decode_cpu_ms={k:v/1e6 for k,v in times.items()},final_state=old.snapshot())

def negatives(native):
    from rclpy.serialization import serialize_message
    from ros_gz_interfaces.msg import Contacts,Contact
    from rosgraph_msgs.msg import Clock
    from copy import deepcopy
    topic="/fixture/contact";source={"model":"floor","link":"body","collision":"floor_collision"}
    sources={topic:source}
    def contact(sec,ns,pairs):
        m=Contacts();m.header.stamp.sec=sec;m.header.stamp.nanosec=ns
        for a,b in pairs:
            c=Contact();c.collision1.name=a;c.collision2.name=b;m.contacts.append(c)
        return serialize_message(m)
    def clock(sec,ns):
        m=Clock();m.clock.sec=sec;m.clock.nanosec=ns;return serialize_message(m)
    ground=("floor::body::floor_collision","waffle_pi::wheel_left_link::wheel_left_collision")
    wrong=("obstacle::body::collision","waffle_pi::wheel_left_link::wheel_left_collision")
    empty=("",ground[1])
    cases=[
      ("ordered_duplicate_hits",topic,contact(8,0,[ground,ground,ground[::-1]]),True,None),
      ("unicode_unknown",topic,contact(8,1,[("장애물::リンク::collision",ground[1])]),True,"CONTACT_UNEXPECTED"),
      ("unidentified",topic,contact(8,2,[empty]),True,"CONTACT_UNIDENTIFIED"),
      ("zero_stamp_active",topic,contact(0,0,[ground]),True,"ARCH_CONTACT_HEADER_INVALID"),
      ("zero_stamp_idle",topic,contact(0,0,[ground]),False,None),
      ("empty_contacts",topic,contact(8,3,[]),True,None),
      ("unexpected_order",topic,contact(8,4,[ground,wrong,empty]),True,"CONTACT_UNEXPECTED"),
    ]
    results=[]
    for name,t,raw,active,expected in cases:
        a=python_project(1,raw);b=native(1,raw);need(a==b,"NEGATIVE_FIELDS:"+name)
        old=SafetyInputState();new=SafetyInputState();old.active=new.active=active
        apply(old,t,1.,a,sources);apply(new,t,1.,b,sources)
        snap=old.snapshot();need(snap==new.snapshot(),"NEGATIVE_STATE:"+name)
        if expected is not None:need(snap["contact"]["fault"]==expected,"NEGATIVE_EXPECTED:"+name)
        else:need(snap["contact"]["fault"] is None,"UNEXPECTED_FAULT:"+name)
        results.append(dict(name=name,expected=expected,actual=snap["contact"]["fault"],equal=True))
    # Same timestamp and source mutation preserve old fault precedence.
    a=SafetyInputState();b=SafetyInputState();a.active=b.active=True
    raw=contact(8,0,[ground])
    for changed in (source,source|{"collision":"changed"}):
        apply(a,topic,1.,python_project(1,raw),{topic:changed});apply(b,topic,1.,native(1,raw),{topic:changed})
    need(a.snapshot()==b.snapshot() and a.contact_fault=="ARCH_CONTACT_SOURCE_DRIFT","SOURCE_DRIFT")
    results.append(dict(name="source_drift",expected=a.contact_fault,actual=b.contact_fault,equal=True))
    a=SafetyInputState();b=SafetyInputState()
    for i,(sec,ns) in enumerate(((0,0),(1,0),(1,1),(1,1),(0,1))):
        raw=clock(sec,ns);apply(a,"/clock",i+1.,python_project(0,raw),sources);apply(b,"/clock",i+1.,native(0,raw),sources)
        need(a.snapshot()==b.snapshot(),"CLOCK_STATE")
    need(a.faults.get("ARCH_CLOCK_EPOCH_REVERSED")==1,"CLOCK_EPOCH")
    results.append(dict(name="clock_duplicate_and_reverse",expected="ARCH_CLOCK_EPOCH_REVERSED",actual="ARCH_CLOCK_EPOCH_REVERSED",equal=True))
    return results

def main():
    p=argparse.ArgumentParser()
    for name in ("archive","archive-sha","source-sha","run-id","library","out"):p.add_argument("--"+name,required=True)
    a=p.parse_args();native=Native(Path(a.library))
    tests=negatives(native);actual=replay(Path(a.archive),a.archive_sha,a.source_sha,a.run_id,native)
    result=dict(scope="FULL_HISTORICAL_NATIVE_PROJECTION_REPLAY_NOT_PRODUCT",source_sha=a.source_sha,run_id=a.run_id,
                archive_sha256=a.archive_sha,library_sha256=hashlib.sha256(Path(a.library).read_bytes()).hexdigest(),
                negative_cases=tests,replay=actual,notes=["All clock and contact rows, not every ROS message type.",
                  "Counterfactual replay uses Recorder timestamps and active=True; not actual Safety Observer received stream or motion decision.",
                  "Cumulative sequential CPU times are diagnostic, not ABBA whole-system measurements."],motion_authorization="NONE",acceptance=False)
    with Path(a.out).open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,separators=(",",":")))
if __name__=="__main__":main()
