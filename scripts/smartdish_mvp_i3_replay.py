"""Isolated original I2 mixed DDS workload. No product node, command or motion authority."""
import argparse,collections,hashlib,json,os,sys,threading,time
from pathlib import Path
from smartdish_mvp_i3_workload import build,LEGS,CORE,SPOOL,SOURCE,RUN,need
from smartdish_e_rtf80_spool import records,sha
from smartdish_mvp_i3_trace import Trace

PREFIX="/p4_contract/mvp_i3"
MAX_BYTES=512*1024*1024

class Ledger:
    def __init__(self,topics):
        self.expected=topics
        self.count=collections.Counter()
        self.digest={t:hashlib.sha256() for t in topics}
        self.last_ns=0
    def accept(self,topic,raw,at):
        need(topic in self.expected,"REPLAY_TOPIC")
        need(type(at) is int and at>=self.last_ns,"REPLAY_RECEIPT_ORDER")
        need(self.count[topic]<self.expected[topic]["count"],"REPLAY_EXTRA")
        self.last_ns=at;self.count[topic]+=1
        self.digest[topic].update(hashlib.sha256(raw).digest())
    def result(self):
        return {t:dict(count=self.count[t],ordered_payload_digest=self.digest[t].hexdigest(),
            exact=self.count[t]==v["count"] and self.digest[t].hexdigest()==v["ordered_payload_digest"])
            for t,v in self.expected.items()}

def select(rows,w):
    wanted=w["topics"];out=[];size=0;check=Ledger(wanted)
    for seq,t,typ,raw,at in rows:
        if t not in wanted or not w["start_ns"]<=at<=w["end_ns"]:continue
        need(typ==wanted[t]["type"],"REPLAY_TYPE")
        size+=len(raw);need(size<=MAX_BYTES,"REPLAY_MEMORY_CAP")
        check.accept(t,raw,at);out.append((t,raw,at))
    need(all(v["exact"] for v in check.result().values()),"REPLAY_SOURCE_COUNTS_DIGEST")
    return out

def startup_settle(drain,now=time.monotonic,sleep=time.sleep):
    # HISTORY_FIRST: P4 targeted runner's 250 ms startup barrier.
    # No input is published or discarded during this interval.
    started=now();deadline=started+0.25
    while now()<deadline:
        drain();sleep(min(0.005,max(0,deadline-now())))
    drain()
    return now()-started

def run_window(rows,w,out,binary,session,trace_enabled=False,settle_enabled=False):
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from rosidl_runtime_py.utilities import get_message
    from p4_native_sensor_contact.continuous_ingress import ContinuousIngress
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="231"
         and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
         and not any(os.environ.get(k) for k in ("SMARTDISH_QW_P3_PHASE","SMARTDISH_P4_NATIVE_MODE","SMARTDISH_P4_DIAGNOSTIC_BATCH","SMARTDISH_E_OWNER_PRODUCT_RUN")),"REPLAY_ISOLATION")
    topics=w["topics"];ledger=Ledger(topics);sent=collections.Counter();errors=[];faults=[];stop=threading.Event()
    out.mkdir(parents=True,exist_ok=False);ing=None;node=None;thread=None;native=None
    trace=Trace(rows) if trace_enabled else None
    settle_elapsed_s=None
    def accept(t,b,at):
        t=t[len(PREFIX):];ledger.accept(t,b,at)
        if trace:trace.receive(t,hashlib.sha256(b).digest(),at)
    rclpy.init()
    try:
        node=rclpy.create_node("mvp_i3_original_replay")
        pubs={t:node.create_publisher(get_message(v["type"]),PREFIX+t,qos_profile_sensor_data) for t,v in topics.items()}
        need(node.count_publishers("/cmd_vel")==0,"REPLAY_COMMAND_PUBLISHER")
        ing=ContinuousIngress(binary,{PREFIX+t:v["type"] for t,v in topics.items()},session,out,
            accept,faults.append,use_pump=True)
        deadline=time.monotonic()+15
        while not (out/"ready").exists() or not all(p.get_subscription_count()==1 for p in pubs.values()):
            need(ing.child.poll() is None and time.monotonic()<deadline,"REPLAY_DISCOVERY")
            time.sleep(.02)
        ing.start()
        if settle_enabled:settle_elapsed_s=startup_settle(ing.drain)
        def publish():
            try:
                origin=rows[0][2];start=time.monotonic_ns()
                for i,(t,b,at) in enumerate(rows):
                    if stop.is_set():break
                    delay=(start+at-origin-time.monotonic_ns())/1e9
                    if delay>0 and stop.wait(delay):break
                    before=time.monotonic_ns();pubs[t].publish(b);after=time.monotonic_ns();sent[t]+=1
                    if trace:trace.publish(i,before,after)
            except Exception as e:errors.append(repr(e))
        thread=threading.Thread(target=publish);thread.start()
        deadline=time.monotonic()+(w["end_ns"]-w["start_ns"])/1e9+20
        while thread.is_alive() or sum(ledger.count.values())<sum(sent.values()):
            need(time.monotonic()<deadline,"REPLAY_DRAIN_TIMEOUT")
            ing.drain();time.sleep(.001)
        thread.join()
        need(not errors and sum(sent.values())==len(rows),"REPLAY_PUBLISH_COUNT")
        ing.close(len(rows))
        native=json.loads((out/"native.json").read_text())
        need(native["status"]=="COMPLETE" and native["received"]==native["committed"]==len(rows)
             and native["qos_events"]==0,"REPLAY_NATIVE_TERMINAL")
        need(all(v["exact"] for v in ledger.result().values()),"REPLAY_PAYLOAD_PARITY")
    except Exception as e:
        errors.append(repr(e))
    finally:
        stop.set()
        if thread:thread.join(3)
        if ing:ing.abort()
        if node:node.destroy_node()
        rclpy.shutdown()
        if (out/"native.json").is_file():native=json.loads((out/"native.json").read_text())
        result=dict(scope="MVP_I3_ISOLATED_DDS_TRANSPORT_ONLY",source_records=len(rows),sent=dict(sent),
            received=ledger.result(),native=native,errors=errors,faults=faults,
            pump_high_water=ing.pump.high_water if ing and ing.pump else None,
            transport_pass=not errors and not faults and all(v["exact"] for v in ledger.result().values()),
            safety_state_parity="NOT_RUN",product_acceptance=False,motion_authorization="NONE",startup_settle_enabled=settle_enabled,startup_settle_elapsed_s=settle_elapsed_s)
        if trace:
            path=out/"trace.tsv";trace.export(path)
            result["trace_sha256"]=sha(path);result["trace_summary"]=trace.summarize()
        (out/"result.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--run-dir",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--binary",type=Path,required=True);p.add_argument("--binary-sha",required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--leg",choices=LEGS,required=True);p.add_argument("--trace",action="store_true");p.add_argument("--startup-settle",action="store_true");a=p.parse_args()
    need(a.binary.is_file() and sha(a.binary)==a.binary_sha,"REPLAY_BINARY_SHA")
    m=build(a.run_dir);need(json.loads(a.manifest.read_bytes())==m,"REPLAY_MANIFEST")
    w=m["windows"][a.leg];sp=a.run_dir/"a04_live/session/architecture_shadow/raw/raw.spool"
    with sp.open("rb") as f:rows=select(records(f,m["spool_records"]),w)
    need(sha(sp)==SPOOL,"REPLAY_SOURCE_DRIFT")
    result=run_window(rows,w,a.out,a.binary,30602300+LEGS.index(a.leg)+1,a.trace,a.startup_settle)
    print(json.dumps(result,allow_nan=False))
    return 0 if result["transport_pass"] else 2
if __name__=="__main__":sys.exit(main())
