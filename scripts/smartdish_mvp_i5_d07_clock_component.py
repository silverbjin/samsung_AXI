#!/usr/bin/env python3
"""D07 bounded actual C++ IPC replay of P05 pre-goal archived CDR, no motion."""
import argparse,collections,hashlib,io,json,os,pathlib,sys,tarfile,threading,time
import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records,sha
from p4_native_sensor_contact.continuous_ingress import ContinuousIngress

SOURCE="3eb3198d1eaa4fa69a9a6d96393ed7de5d2d3e0f"
RUN="20261206T065100Z-432"
ARCHIVE="bd246d2621b6f95491ef292fb20e5a9663213dd7a83b0d56a0857f86916228a7"
SPOOL="a0e56417d63e49ce9a2863c30b37aa1ff467470fe758b0f391d097cc420523b1"
PREFIX="/p4_contract/mvp_i3/d07"
CORE={"/clock":"rosgraph_msgs/msg/Clock","/odom":"nav_msgs/msg/Odometry","/scan":"sensor_msgs/msg/LaserScan","/smartdish/a04/contact/c000":"ros_gz_interfaces/msg/Contacts"}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def load():
    archive=pathlib.Path.home()/".local/state/smartdish-e-product"/SOURCE/"runs"/RUN/"a04-live.tar.gz"
    need(sha(archive)==ARCHIVE,"archive hash")
    with tarfile.open(archive) as tf:
        def read(suffix):
            m=[m for m in tf.getmembers() if m.isfile() and m.name.endswith(suffix)]
            need(len(m)==1,"archive member")
            return tf.extractfile(m[0]).read()
        r=json.loads(read("/architecture_shadow/raw/native_receipt.json"))
        b=read("/architecture_shadow/raw/raw.spool")
    need(r["written"]==r["received"]==7106 and r["dropped"]==0 and hashlib.sha256(b).hexdigest()==r["spool_sha256"]==SPOOL,"spool")
    rows=[(t,raw,at) for _,t,typ,raw,at in records(io.BytesIO(b),r["written"]) if t in CORE and typ==CORE[t]]
    need(collections.Counter(t for t,_,_ in rows)=={"/clock":3281,"/odom":167,"/scan":33,"/smartdish/a04/contact/c000":3323},"counts")
    return rows

def arm(node,root,binary,rows,candidate):
    root.mkdir()
    os.environ.pop("SMARTDISH_MVP_D07_CLOCK_COMPONENT",None)
    if candidate:os.environ["SMARTDISH_MVP_D07_CLOCK_COMPONENT"]="1"
    os.environ["SMARTDISH_MVP_I3_DIAGNOSTIC_DEPTH"]="16"
    topics={PREFIX+t:typ for t,typ in CORE.items()}
    expected=collections.defaultdict(list);actual=collections.defaultdict(list);times=collections.defaultdict(list)
    sent=collections.Counter();errors=[];faults=[];stop=threading.Event();pubs={}
    ing=None;thread=None
    for t,raw,_ in rows:expected[t].append(hashlib.sha256(raw).hexdigest())
    def accept(full,b,at):
        t=full[len(PREFIX):];actual[t].append(hashlib.sha256(b).hexdigest());times[t].append(at)
    try:
        for t,typ in CORE.items():
            # Writer reliability is grounded in actual P05 graph; depth 10 is
            # a fixture assumption, not a measurement of the actual bridge.
            q=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE) if t=="/clock" else qos_profile_sensor_data
            pubs[t]=node.create_publisher(get_message(typ),PREFIX+t,q)
        ing=ContinuousIngress(binary,topics,234567894,root,accept,faults.append,use_pump=True)
        deadline=time.monotonic()+10
        while not (root/"ready").exists() or not all(p.get_subscription_count()==1 for p in pubs.values()):
            need(ing.child.poll() is None and time.monotonic()<deadline,"discovery")
            time.sleep(.02)
        need(node.count_publishers("/cmd_vel")==0 and node.count_publishers("/cmd_vel_smoothed")==0,"no motion")
        ing.start()
        # Reuse the actual product startup settle duration before replay.
        end=time.monotonic()+.25
        while time.monotonic()<end:
            ing.drain();time.sleep(.001)
        def publish():
            origin=rows[0][2];start=time.monotonic_ns()
            try:
                for t,b,at in rows:
                    if stop.is_set():break
                    delay=(start+at-origin-time.monotonic_ns())/1e9
                    if delay>0:time.sleep(delay)
                    pubs[t].publish(b);sent[t]+=1
            except Exception as e:errors.append(repr(e))
        thread=threading.Thread(target=publish);thread.start()
        deadline=time.monotonic()+14
        while thread.is_alive() or ing.reader.sequence<sum(sent.values()):
            ing.drain()
            need(time.monotonic()<deadline,"replay receipt timeout")
            time.sleep(.001)
        ing.close(len(rows))
    except Exception as e:errors.append(repr(e))
    finally:
        stop.set()
        if thread:thread.join(3)
        if ing:ing.abort()
        for pub in pubs.values():node.destroy_publisher(pub)
    native=json.loads((root/"native.json").read_text()) if (root/"native.json").exists() else None
    log=(root/"native.log").read_text() if (root/"native.log").exists() else ""
    exact=dict(actual)==dict(expected)
    result=dict(candidate=candidate,source_records=len(rows),sent=dict(sent),accepted={t:len(v) for t,v in actual.items()},ordered_cdr_exact=exact,native=native,native_log=log,faults=faults,errors=errors,clock_max_receive_gap_ns=max((b-a for a,b in zip(times["/clock"],times["/clock"][1:])),default=0),effective_clock_qos_verified="D07_CLOCK_QOS RELIABLE KEEP_LAST 16" in log,scope="ISOLATED_COMPONENT_NOT_ACTUAL_GAZEBO_STARTUP",motion_authorized=False,product_acceptance=False)
    result["pass"]=bool(exact and not errors and not faults and native and native["status"]=="COMPLETE" and native["received"]==native["committed"]==len(rows) and native["qos_events"]==0 and (not candidate or result["effective_clock_qos_verified"]))
    (root/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("binary",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);p.add_argument("--candidate-only",action="store_true");a=p.parse_args()
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="231" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","isolated scope")
    import fcntl
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
    x,y=lock.stat(),os.fstat(9);need((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock")
    fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    rows=load();a.out.mkdir(parents=True,exist_ok=False)
    rclpy.init();node=rclpy.create_node("d07_component_writer")
    try:
        time.sleep(.5)
        need(node.get_node_names_and_namespaces()==[("d07_component_writer","/")],"foreign participant")
        result={"scope":"P05_PRE_GOAL_CDR_REPLAY_ONLY","archive_sha256":ARCHIVE,"spool_sha256":SPOOL,"binary_sha256":sha(a.binary),"startup_settle_s":.25,"writer_clock_depth_assumption":10,"writer_clock_reliability":"RELIABLE","baseline":None if a.candidate_only else arm(node,a.out/"baseline",a.binary,rows,False),"candidate":arm(node,a.out/"candidate",a.binary,rows,True),"root_cause":"UNPROVEN","product_acceptance":False,"motion_authorized":False}
        (a.out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result),flush=True)
        need(result["candidate"]["pass"],"D07 candidate HOLD")
    finally:node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
