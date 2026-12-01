"""Actual DDS + installed D + E Tk UI subprocess + raw recorder, OFF only.
A responses/UUIDs and accelerated wait clock are fixtures; no Nav2 or Gazebo.
"""
import base64,collections,gzip,hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_product_mode import off_ci,AI_TOPICS,OFF_MODEL,no_ai_session
from smartdish_e_arch_session_shadow import manifest
from smartdish_service.product_recovery_transport import make_recovery_node
from smartdish_service.product_recovery_fsm import PROFILE
from smartdish_service import product_recovery_fsm
import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
from rclpy.serialization import deserialize_message
from std_msgs.msg import String

def main():
    off_ci(os.environ,container=Path("/.dockerenv").is_file())
    assert os.environ.get("SMARTDISH_E_ARCH_LIVE_SHADOW")=="1"
    assert "install" in str(Path(product_recovery_fsm.__file__).resolve())
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
    source=os.environ["GITHUB_SHA"];run=os.environ["GITHUB_RUN_ID"]
    topics=[x for x in manifest({"/contact/fixture":{}},False) if x["topic"].startswith("/collection/")]
    cfg=out/"manifest.json";cfg.write_text(json.dumps(topics,indent=2)+"\n")
    rclpy.init()
    d=make_recovery_node(owner_ai_requested=False)
    assert d.logic.model_version is None
    a=Node("smartdish_navigation_adapter")
    ex=SingleThreadedExecutor()
    for n in (d,a):ex.add_node(n)
    qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.VOLATILE)
    goals=[];transfers=[];requests=[];statuses=[];d_events=[];rec=ui=None
    clock=[0.];d.logic.clock=lambda:clock[0]
    original=d.logic.emit
    def emit(topic,**kw):
        original(topic,**kw)
        full,body=d.logic.events[-1]
        d_events.append(dict(topic=full,body=body,steady_ns=time.monotonic_ns()))
    d.logic.emit=emit
    for key,arr in (("request",requests),("nav_goal",goals),("dish_transfer_request",transfers),("status",statuses)):
        a.create_subscription(String,"/collection/"+key,lambda m,arr=arr:arr.append(json.loads(m.data)),qos)
    pubs={k:a.create_publisher(String,"/collection/"+k,qos) for k in ("nav_result","dish_transfer_result")}
    def send(key,**kw):
        msg=String();msg.data=json.dumps(dict(schema_version=2,profile=PROFILE,request_id=requests[0]["request_id"],**kw));pubs[key].publish(msg)
    def until(check,seconds=15,allow_ui_exit=False):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            assert rec is None or rec.poll() is None,"RECORDER_EARLY_EXIT"
            if not allow_ui_exit:assert ui is None or ui.poll() is None,"UI_EARLY_EXIT"
            ex.spin_once(timeout_sec=.02)
            if check():return
        raise AssertionError("OFF_DDS_TIMEOUT:"+d.logic.state)
    def nav(leg,uid):
        assert d.bind_accepted_goal(requests[0]["request_id"],leg,uid)
        send("nav_result",leg=leg,goal_uuid=uid,result="SUCCEEDED",terminal_status="SUCCEEDED",stop_verified=True,reason="L1_FIXTURE_NO_NAV2")
    ids=["159","164","169"]
    with (out/"recorder.log").open("w") as rec_log,(out/"ui.log").open("w") as ui_log:
        try:
            rec=subprocess.Popen([sys.executable,"-u",str(ROOT/"scripts/smartdish_e_arch_recorder_node.py"),"--manifest",str(cfg),"--out",str(out/"raw"),"--source-sha",source,"--run-id",run,"--gzip"],stdout=rec_log,stderr=subprocess.STDOUT)
            until(lambda:(out/"raw/ready.json").exists() and all(p.get_subscription_count()>=2 for p in pubs.values()))
            assert d.arm_verified("fixture:T03",(0.,0.))
            ui=subprocess.Popen([sys.executable,"-u",str(ROOT/"scripts/smartdish_e_product_ui_ci.py"),str(out),"--ai-off"],stdout=ui_log,stderr=subprocess.STDOUT)
            until(lambda:len(goals)==1 and len(requests)==1)
            assert requests[0]["ai_enabled"] is False and d.logic.ai_enabled is False
            nav("TO_TABLE","1"*32)
            until(lambda:d.logic.state=="WAIT_LOADING")
            clock[0]+=10
            until(lambda:len(transfers)==1)
            send("dish_transfer_result",stack_id="fixture:T03",transfer_id=transfers[0]["transfer_id"],operation="LOAD",status="ACK",reason="L1_FIXTURE_NO_PHYSICS",entity_ids=ids,location="ON_ROBOT",tray_count=3,table_count=0,receipt_sha256="a"*64,event_sim_ns=100)
            until(lambda:len(goals)==2)
            assert d.logic.state=="TO_RETURN"
            nav("TO_RETURN","2"*32)
            until(lambda:d.logic.state=="WAIT_UNLOADING")
            clock[0]+=5
            until(lambda:len(transfers)==2)
            send("dish_transfer_result",stack_id="fixture:T03",transfer_id=transfers[1]["transfer_id"],operation="UNLOAD",status="ACK",reason="L1_FIXTURE_NO_PHYSICS",entity_ids=ids,location="RETURNED",tray_count=0,table_count=0,receipt_sha256="b"*64,event_sim_ns=200)
            until(lambda:len(goals)==3)
            nav("TO_HOME","3"*32)
            until(lambda:ui.poll() is not None,allow_ui_exit=True)
            assert ui.returncode==0 and d.logic.state=="COMPLETED"
            assert [x["leg"] for x in goals]==["TO_TABLE","TO_RETURN","TO_HOME"]
            assert [x["operation"] for x in transfers]==["LOAD","UNLOAD"]
            # Drain actual DDS without extending the product contract.
            until(lambda:a.count_publishers("/collection/stability")==0 and a.count_publishers("/collection/capture_result")==0,allow_ui_exit=True)
            t=time.monotonic()+.3
            while time.monotonic()<t:ex.spin_once(timeout_sec=.02)
            rec.send_signal(signal.SIGINT);assert rec.wait(timeout=10)==0
            receipt=json.loads((out/"raw/receipt.json").read_text())
            assert receipt["recorder_integrity"]=="COMPLETE" and receipt["dropped"]==0
            dds=[];h=hashlib.sha256();counts=collections.Counter()
            with gzip.open(out/"raw/raw_dds.jsonl.gz","rb") as f:
                for i,line in enumerate(f,1):
                    h.update(line);row=json.loads(line)
                    raw=base64.b64decode(row["cdr_base64"],validate=True)
                    assert row["seq"]==i and hashlib.sha256(raw).hexdigest()==row["cdr_sha256"]
                    key=row["topic"].rsplit("/",1)[-1];counts[key]+=1
                    dds.append(dict(topic=key,body=json.loads(deserialize_message(raw,String).data)))
            assert h.hexdigest()==receipt["raw_sha256"] and sum(counts.values())==receipt["received"]==receipt["written"]
            assert all(counts[x["topic"].rsplit("/",1)[-1]]>0 for x in topics if x["required"])
            assert not any(counts[k] for k in AI_TOPICS)
            ev=dict(ai_enabled=False,model_scope=OFF_MODEL,private_model_loaded=False,synthetic_model_loaded=False,model_performance_pass=False)
            review=no_ai_session(out,ev,dds,d_events,json.loads((out/"ui_events.json").read_text()),json.loads((out/"ui_result.json").read_text()),requests[0]["request_id"])
            (out/"evidence.json").write_text(json.dumps(dict(result="E_OFF_ACTUAL_DDS_TK_RECORDER_FIXTURE_PASS",scope="L1_FIXTURE_NO_GAZEBO_NO_NAV2_NO_PHYSICS_NO_MODEL",source_sha=source,run_id=run,dds_counts=dict(counts),mode_review=review,fixture_goals=goals,fixture_transfers=transfers,raw_receipt=receipt,installed_fsm=product_recovery_fsm.__file__),indent=2)+"\n")
            print("E_OFF_ACTUAL_DDS_TK_RECORDER_FIXTURE_PASS",flush=True)
        finally:
            for child in (ui,rec):
                if child is not None and child.poll() is None:
                    child.send_signal(signal.SIGINT)
                    try:child.wait(timeout=10)
                    except subprocess.TimeoutExpired:child.kill();child.wait()
            for n in (a,d):ex.remove_node(n);n.destroy_node()
            ex.shutdown();rclpy.shutdown()
if __name__=="__main__":main()
