"""Actual isolated 51-topic native subscription QoS/CDR proof; no robot."""
import collections,json,os,signal,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_session_shadow import manifest
from smartdish_e_rtf80_manifest import compile_fixture,argv
from smartdish_e_rtf80_spool import records
import rclpy
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
from rclpy.serialization import serialize_message
from rosidl_runtime_py.utilities import get_message
def main():
    assert os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="227" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
    config=manifest({"/smartdish/a04/contact/c%03d"%i:{} for i in range(28)},False);rows=compile_fixture(config)
    rclpy.init();node=rclpy.create_node("rtf80_full_manifest_fixture")
    pubs={};expected={};proc=None;refs={};reference=collections.defaultdict(list)
    def spin_for(seconds):
        until=time.monotonic()+seconds
        while time.monotonic()<until:rclpy.spin_once(node,timeout_sec=.01)
    try:
        for r in rows:
            cls=get_message(r["type"]);q=QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT if r["qos"]=="sensor" else ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL if r["qos"]=="transient" else DurabilityPolicy.VOLATILE)
            pubs[r["topic"]]=node.create_publisher(cls,r["topic"],q);expected[r["topic"]]=serialize_message(cls())
            refs[r["topic"]]=node.create_subscription(cls,r["topic"],lambda b,t=r["topic"]:reference[t].append(bytes(b)),q,raw=True)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);proc=subprocess.Popen([sys.argv[1],d,"--manifest51",*argv(config)])
            def wait(fn,seconds):
                stop=time.monotonic()+seconds
                while not fn():
                    assert proc.poll() is None and time.monotonic()<stop
                    time.sleep(.025)
            try:
                wait(lambda:(out/"ready").exists() and all(p.get_subscription_count()==2 for p in pubs.values()),20)
                # Discovery at the publisher does not prove initial BEST_EFFORT delivery.
                # Repeat only before begin, retaining the existing 10-second deadline.
                warm_deadline=time.monotonic()+10
                warm_rounds=0
                while not (out/"warm").exists() or not all(reference.get(t) for t in expected):
                    assert proc.poll() is None and time.monotonic()<warm_deadline, "WARMUP_INCOMPLETE"
                    for t,p in pubs.items():p.publish(expected[t])
                    warm_rounds+=1
                    spin_for(.1)
                print("RTF51_WARM_ROUNDS",warm_rounds,flush=True)
                spin_for(.3);(out/"begin").write_text("1");wait(lambda:(out/"ack").exists(),5);reference.clear()
                for _ in range(3):
                    for t,p in pubs.items():
                        p.publish(expected[t])
                        spin_for(.01)
                    spin_for(.1)
                spin_for(.7)
            finally:
                if proc.poll() is None:proc.send_signal(signal.SIGINT)
                try:rc=proc.wait(timeout=20)
                except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
            receipt=json.loads((out/"receipt.json").read_text());assert rc==0 and receipt["complete"] and receipt["dropped"]==0
            got=collections.defaultdict(list);types={r["topic"]:r["type"] for r in rows}
            with (out/"raw.spool").open("rb") as f:
                for _,t,y,b,_ in records(f,receipt["written"]):
                    assert types[t]==y;got[t].append(b)
            import hashlib
            # Compare the original raw reception on both independent subscribers.
            # String transport padding is preserved, not stripped or normalized.
            wire={}
            for t,b in expected.items():
                if types[t]=="std_msgs/msg/String":
                    assert b==bytes.fromhex("000100000100000000")
                    wire[t]=b+b"\x00"*3
                else:wire[t]=b
            bad=[dict(topic=t,original=next(x["original"] for x in rows if x["topic"]==t),native_count=len(got.get(t,[])),reference_count=len(reference.get(t,[])),publisher_bytes=len(expected[t]),wire_bytes=len(wire[t]),wire_sha=hashlib.sha256(wire[t]).hexdigest(),native_sha=[hashlib.sha256(b).hexdigest() for b in got.get(t,[])],reference_sha=[hashlib.sha256(b).hexdigest() for b in reference.get(t,[])]) for t in expected if got.get(t,[])!=[wire[t]]*3 or reference.get(t,[])!=[wire[t]]*3]
            print("RTF51_RAW_REFERENCE_DIAGNOSTIC",json.dumps(dict(received=receipt["received"],written=receipt["written"],native_counts={t:len(got.get(t,[])) for t in expected},reference_counts={t:len(reference.get(t,[])) for t in expected},mismatches=bad)),flush=True)
            assert set(got)==set(reference)==set(expected) and receipt["received"]==receipt["written"]==153 and not bad,"RTF51_RAW_REFERENCE_MISMATCH"
            print(json.dumps(dict(result="RTF51_ACTUAL_DDS_PASS",topics=51,rows=153,qos=["sensor","reliable","transient"],raw_reference_exact=True,publisher_transport_verified=True,string_transport_padding_bytes=3,fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope="ISOLATED_FIXTURE_NOT_PRODUCT",motion_authorization="NONE")))
    finally:
        node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
