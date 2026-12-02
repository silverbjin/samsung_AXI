"""Actual ROS 2 product protocol in isolated CI domain; no Gazebo or robot."""
import base64,collections,gzip,hashlib,json,os,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_session_shadow import manifest
from smartdish_e_rtf80_native_lifecycle import NativeChild
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_startup_data import TOPICS
import rclpy
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
from rclpy.serialization import serialize_message
from rosidl_runtime_py.utilities import get_message
def need(v,c):
    if not v:raise RuntimeError(c)
def main():
    need(os.getuid()!=0 and os.environ["ROS_DOMAIN_ID"]=="229" and os.environ["ROS_AUTOMATIC_DISCOVERY_RANGE"]=="LOCALHOST","FIXTURE_SCOPE")
    source=os.environ["GITHUB_SHA"];run=os.environ["GITHUB_RUN_ID"]
    rows=manifest({"/smartdish/a04/contact/c%03d"%i:{} for i in range(28)},False)
    rclpy.init();node=rclpy.create_node("rtf04_protocol_fixture_publisher")
    pubs={};expected={}
    root=Path(os.environ["RTF04_EVIDENCE"])/"raw"
    try:
        for row in rows:
            t=row["topic"];cls=get_message(row["type"]);q=QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT if row["qos"]=="sensor" else ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL if row["qos"]=="transient" else DurabilityPolicy.VOLATILE)
            pubs[t]=node.create_publisher(cls,t,q);expected[t]=serialize_message(cls())
        cmd=[str(Path(sys.argv[1]).resolve()),str(root),source,run,*[v for row in rows for v in (row["topic"],row["type"],row["qos"])]]
        child=NativeChild(root,rows,source,run,cmd,scope="RTF04_ISOLATED_PRODUCT_PROTOCOL",startup_timeout=20)
        child.start()
        try:
            until=time.monotonic()+20
            while not all(p.get_subscription_count()==1 for p in pubs.values()):
                need(time.monotonic()<until and child.proc.poll() is None,"DISCOVERY");time.sleep(.05)
            # Discovery count alone does not guarantee first best-effort delivery.
            # Stabilize the fixture transport before any measured publish; no
            # warm-up messages are discarded and the recorder captures from startup.
            time.sleep(1.0)
            need(all(p.get_subscription_count()==1 for p in pubs.values()) and child.proc.poll() is None,"DISCOVERY_STABILITY")
            # The existing CI UI requires exactly one recorder endpoint with
            # this product graph identity. Check actual DDS, not just counts.
            from smartdish_e_arch_request_transport import RECORDER
            endpoints=node.get_subscriptions_info_by_topic("/collection/request")
            need(len(endpoints)==1 and endpoints[0].node_name==RECORDER and endpoints[0].node_namespace=="/"
                 and endpoints[0].topic_type=="std_msgs/msg/String"
                 and endpoints[0].qos_profile.reliability==ReliabilityPolicy.RELIABLE
                 and endpoints[0].qos_profile.durability==DurabilityPolicy.VOLATILE,"PRODUCT_REQUEST_RECORDER_ENDPOINT")
            # All original product topics, including optional AI topics, carry synthetic
            # samples ONLY in isolated domain 229. This is not an OFF mission.
            for _ in range(3):
                for t,p in pubs.items():p.publish(expected[t]);time.sleep(.01)
                time.sleep(.05)
            until=time.monotonic()+5
            while True:
                row=json.loads((root/"startup_data.json").read_text())
                if all(row["topics"].get(t,{}).get("count",0)>=3 for t in TOPICS):break
                if time.monotonic()>=until:
                    print("RTF04_STARTUP_RED",json.dumps(row),flush=True)
                    raise RuntimeError("STARTUP_DATA")
                time.sleep(.02)
            need(row["source_sha"]==source and row["run_id"]==run and row["kind"]=="RAW" and row["dropped"]==0 and row["writer_error"] is None and row["motion_authorization"]=="NONE","STARTUP_RECEIPT")
            need(all(0<=row["steady_s"]-row["topics"][t]["at"]<3 for t in TOPICS),"STARTUP_CLOCK")
        finally:
            receipt=child.close()
        nr=json.loads((root/"native_receipt.json").read_text());need(nr["scope"]=="RTF04_ISOLATED_PRODUCT_PROTOCOL" and nr["written"]==nr["received"]==153 and nr["dropped"]==0 and nr["writer_stopped"] is True,"NATIVE_RECEIPT")
        got=collections.defaultdict(list);prefix={}
        with (root/"raw.spool").open("rb") as f:
            for _,t,y,b,at in records(f,153):
                got[t].append(b)
                received=at/1e9
                if t in row["topics"] and received<=row["steady_s"]:
                    prefix[t]=dict(count=prefix.get(t,{}).get("count",0)+1,at=received)
        need(prefix==row["topics"],"STARTUP_EXACT_ORIGINAL_PREFIX")
        wire={t:b+(b"\x00"*3 if next(x["type"] for x in rows if x["topic"]==t)=="std_msgs/msg/String" else b"") for t,b in expected.items()}
        need(set(got)==set(wire) and all(got[t]==[b]*3 for t,b in wire.items()),"WIRE_PARITY")
        digest=hashlib.sha256();count=0
        with gzip.open(root/"raw_dds.jsonl.gz","rb") as f:
            for line in f:
                digest.update(line);count+=1;x=json.loads(line);need(base64.b64decode(x["cdr_base64"])==wire[x["topic"]],"CANONICAL_BYTES")
        need(count==153 and digest.hexdigest()==receipt["raw_sha256"] and receipt["recorder_integrity"]=="COMPLETE","CANONICAL_HASH")
        result=dict(result="RTF04_ACTUAL_NATIVE_PRODUCT_PROTOCOL_PASS",scope="ISOLATED_PRODUCT_PROTOCOL_NOT_OWNER",topics=51,rows=153,drop=0,raw_exact=True,startup_data=True,clean_shutdown=True,request_recorder_endpoint=True,source_sha=source,run_id=run,motion_authorization="NONE",goal_pass=False)
        (root.parent/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
    finally:node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
