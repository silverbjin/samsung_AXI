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
    pubs={};expected={};proc=None
    try:
        for r in rows:
            cls=get_message(r["type"]);q=QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT if r["qos"]=="sensor" else ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL if r["qos"]=="transient" else DurabilityPolicy.VOLATILE)
            pubs[r["topic"]]=node.create_publisher(cls,r["topic"],q);expected[r["topic"]]=serialize_message(cls())
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);proc=subprocess.Popen([sys.argv[1],d,"--manifest51",*argv(config)])
            def wait(fn,seconds):
                stop=time.monotonic()+seconds
                while not fn():
                    assert proc.poll() is None and time.monotonic()<stop
                    time.sleep(.025)
            try:
                wait(lambda:(out/"ready").exists() and all(p.get_subscription_count()==1 for p in pubs.values()),20)
                # Discovery at the publisher does not prove initial BEST_EFFORT delivery.
                # Repeat only before begin, retaining the existing 10-second deadline.
                warm_deadline=time.monotonic()+10
                warm_rounds=0
                while not (out/"warm").exists():
                    assert proc.poll() is None and time.monotonic()<warm_deadline, "WARMUP_INCOMPLETE"
                    for t,p in pubs.items():p.publish(expected[t])
                    warm_rounds+=1
                    time.sleep(.1)
                print("RTF51_WARM_ROUNDS",warm_rounds,flush=True)
                time.sleep(.3);(out/"begin").write_text("1");wait(lambda:(out/"ack").exists(),5)
                for _ in range(3):
                    for t,p in pubs.items():
                        p.publish(expected[t])
                        time.sleep(.01)
                    time.sleep(.1)
                time.sleep(.7)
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
            bad=[dict(topic=t,original=next(x["original"] for x in rows if x["topic"]==t),count=len(got.get(t,[])),expected_bytes=len(expected[t]),expected_sha=hashlib.sha256(expected[t]).hexdigest(),received_bytes=[len(b) for b in got.get(t,[])],received_sha=[hashlib.sha256(b).hexdigest() for b in got.get(t,[])]) for t in expected if got.get(t,[])!=[expected[t]]*3]
            print("RTF51_MEASURED_DIAGNOSTIC",json.dumps(dict(received=receipt["received"],written=receipt["written"],counts={t:len(got.get(t,[])) for t in expected},mismatches=bad,unexpected=sorted(set(got)-set(expected)))),flush=True)
            assert set(got)==set(expected) and all(v==[expected[t]]*3 for t,v in got.items()),"RTF51_MEASURED_EXACT_MISMATCH"
            print(json.dumps(dict(result="RTF51_ACTUAL_DDS_PASS",topics=51,rows=153,qos=["sensor","reliable","transient"],scope="ISOLATED_FIXTURE_NOT_PRODUCT",motion_authorization="NONE")))
    finally:
        node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
