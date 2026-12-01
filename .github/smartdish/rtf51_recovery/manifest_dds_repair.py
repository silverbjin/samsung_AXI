"""Actual isolated 51-topic native vs separate production Python raw recorder proof."""
import base64,collections,gzip,hashlib,json,os,signal,subprocess,sys,tempfile,time
from contextlib import nullcontext
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_session_shadow import manifest
from smartdish_e_rtf80_manifest import compile_fixture,argv
from smartdish_e_rtf80_spool import records
import rclpy
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
from rclpy.serialization import serialize_message
from rosidl_runtime_py.utilities import get_message
def need(v,m):
    if not v:raise RuntimeError(m)
def scope():
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="227" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","ISOLATED_SCOPE")
def config():return manifest({"/smartdish/a04/contact/c%03d"%i:{} for i in range(28)},False)
def qos(r):
    return QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT if r["qos"]=="sensor" else ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL if r["qos"]=="transient" else DurabilityPolicy.VOLATILE)
def reference(out):
    from rclpy.signals import SignalHandlerOptions
    from rclpy.executors import SingleThreadedExecutor
    from smartdish_e_arch_observation import RawRecorder
    rows=compile_fixture(config());rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node("rtf51_independent_python_raw_reference");ex=SingleThreadedExecutor();ex.add_node(node)
    rec=RawRecorder(out/"legacy","a"*40,"rtf51_fixture",compressed=True);seen=set();subs=[];measuring=False;stop=False
    def sig(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,sig);signal.signal(signal.SIGTERM,sig)
    def cb(t,y,b):
        at=time.monotonic_ns()
        if measuring:rec.offer(t,y,b,at)
        else:
            seen.add(t)
            if len(seen)==51:(out/"warm").write_text("1")
    def callback_for(topic, typ):
        # rclpy may supply MessageInfo to callbacks accepting two arguments.
        # Bind the metadata in a closure, not optional callback arguments.
        def receive(payload):
            cb(topic,typ,payload)
        return receive
    for r in rows:
        t,y=r["topic"],r["type"]
        subs.append(node.create_subscription(get_message(y),t,callback_for(t,y),qos(r),raw=True))
    (out/"ready").write_text("1")
    try:
        while not stop and rec.writer_error is None:
            if not measuring and (out/"begin").exists():
                need(len(seen)==51,"REFERENCE_WARMUP");measuring=True;(out/"ack").write_text("1")
            ex.spin_once(timeout_sec=.02)
    finally:
        ex.remove_node(node);ex.shutdown(timeout_sec=2);node.destroy_node();rclpy.shutdown();receipt=rec.close()
    return 0 if receipt["recorder_integrity"]=="COMPLETE" else 3
def main():
    rows=compile_fixture(config());rclpy.init();node=rclpy.create_node("rtf80_full_manifest_fixture")
    pubs={};expected={};types={r["topic"]:r["type"] for r in rows}
    try:
        for r in rows:
            cls=get_message(r["type"]);pubs[r["topic"]]=node.create_publisher(cls,r["topic"],qos(r));expected[r["topic"]]=serialize_message(cls())
        evidence=os.environ.get("RTF51_PROOF_DIR")
        with (nullcontext(evidence) if evidence else tempfile.TemporaryDirectory()) as d:
            native=Path(d)/"native";ref=Path(d)/"reference";native.mkdir();ref.mkdir()
            p=subprocess.Popen([sys.argv[1],str(native),"--manifest51",*argv(config())])
            q=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),"--reference",str(ref)])
            def wait(fn,seconds):
                stop=time.monotonic()+seconds
                while not fn():
                    need(p.poll() is None and q.poll() is None and time.monotonic()<stop,"FIXTURE_TIMEOUT");time.sleep(.025)
            def reap(proc):
                try:return proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
                    return -signal.SIGKILL
            try:
                wait(lambda:(native/"ready").exists() and (ref/"ready").exists() and all(x.get_subscription_count()==2 for x in pubs.values()),20)
                until=time.monotonic()+10;rounds=0
                while not ((native/"warm").exists() and (ref/"warm").exists()):
                    need(p.poll() is None and q.poll() is None and time.monotonic()<until,"WARMUP_INCOMPLETE")
                    for t,pub in pubs.items():pub.publish(expected[t])
                    rounds+=1;time.sleep(.1)
                print("RTF51_WARM_ROUNDS",rounds,flush=True);time.sleep(.3)
                (native/"begin").write_text("1");(ref/"begin").write_text("1")
                wait(lambda:(native/"ack").exists() and (ref/"ack").exists(),5)
                for _ in range(3):
                    for t,pub in pubs.items():
                        pub.publish(expected[t]);time.sleep(.01)
                    time.sleep(.1)
                time.sleep(.7)
            finally:
                if p.poll() is None:p.send_signal(signal.SIGINT)
                if q.poll() is None:q.send_signal(signal.SIGINT)
                rc=reap(p);qc=reap(q)
                print("RTF51_PROCESS_EXIT",json.dumps(dict(native_rc=rc,reference_rc=qc)),flush=True)
            def receipt(path):
                try:return json.loads(path.read_text())
                except (OSError,ValueError) as exc:
                    return {"read_error":type(exc).__name__+":"+str(exc)}
            nr=receipt(native/"receipt.json");pr=receipt(ref/"legacy/receipt.json")
            print("RTF51_RECORDER_RECEIPTS",json.dumps(dict(native=nr,reference=pr),default=str),flush=True)
            need(rc==0,"NATIVE_EXIT");need(qc==0,"REFERENCE_EXIT")
            need(nr.get("complete") is True,"NATIVE_INCOMPLETE")
            need(nr.get("dropped")==0,"NATIVE_DROP")
            need(pr.get("recorder_integrity")=="COMPLETE","REFERENCE_INCOMPLETE")
            need(pr.get("dropped")==0,"REFERENCE_DROP")
            got=collections.defaultdict(list);reference=collections.defaultdict(list)
            with (native/"raw.spool").open("rb") as fp:
                for _,t,y,b,_ in records(fp,nr["written"]):
                    need(types[t]==y,"NATIVE_TYPE");got[t].append(b)
            h=hashlib.sha256();n=0;last=-1
            with gzip.open(ref/"legacy/raw_dds.jsonl.gz","rb") as fp:
                for line in fp:
                    h.update(line);r=json.loads(line);n+=1;b=base64.b64decode(r["cdr_base64"],validate=True)
                    need(r["seq"]==n and r["receive_steady_ns"]>=last and types[r["topic"]]==r["ros_type"] and hashlib.sha256(b).hexdigest()==r["cdr_sha256"],"REFERENCE_ROW")
                    last=r["receive_steady_ns"];reference[r["topic"]].append(b)
            need(n==pr["written"] and h.hexdigest()==pr["raw_sha256"],"REFERENCE_HASH")
            wire={t:(b+b"\x00"*3 if types[t]=="std_msgs/msg/String" else b) for t,b in expected.items()}
            need(all(b==bytes.fromhex("000100000100000000") for t,b in expected.items() if types[t]=="std_msgs/msg/String"),"FIXTURE_STRING")
            bad=[dict(topic=t,original=next(x["original"] for x in rows if x["topic"]==t),native_count=len(got.get(t,[])),reference_count=len(reference.get(t,[])),publisher_bytes=len(expected[t]),wire_bytes=len(wire[t]),native_sha=[hashlib.sha256(b).hexdigest() for b in got.get(t,[])],reference_sha=[hashlib.sha256(b).hexdigest() for b in reference.get(t,[])]) for t in expected if got.get(t,[])!=[wire[t]]*3 or reference.get(t,[])!=[wire[t]]*3]
            print("RTF51_REMOTE_REFERENCE_DIAGNOSTIC",json.dumps(dict(native_received=nr["received"],reference_received=pr["received"],native_counts={t:len(got.get(t,[])) for t in expected},reference_counts={t:len(reference.get(t,[])) for t in expected},mismatches=bad)),flush=True)
            need(set(got)==set(reference)==set(expected) and nr["received"]==nr["written"]==pr["received"]==pr["written"]==153 and not bad,"RTF51_REMOTE_REFERENCE_MISMATCH")
            print(json.dumps(dict(result="RTF51_ACTUAL_DDS_PASS",topics=51,rows=153,qos=["sensor","reliable","transient"],raw_reference_exact=True,publisher_transport_verified=True,separate_python_raw_recorder=True,string_transport_padding_bytes=3,fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope="ISOLATED_FIXTURE_NOT_PRODUCT",motion_authorization="NONE")))
    finally:node.destroy_node();rclpy.shutdown()
if __name__=="__main__":
    scope()
    if sys.argv[1]=="--reference":raise SystemExit(reference(Path(sys.argv[2])))
    main()
