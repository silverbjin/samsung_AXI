"""Actual production shadow child + real DDS + inherited socket.
Isolated CI fixture; no Gazebo, action endpoint or velocity messages.
"""
import gzip,hashlib,json,math,os,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_robot")]
from smartdish_e_arch_identity_channel import pair,send,MAX_PACKET,heartbeat_state
from smartdish_e_arch_health_gate import HealthGate
from smartdish_a04_clearance import NOMINAL
from smartdish_e_arch_tf_inputs import POSE_PREFIX
from smartdish_robot.product_physics import ROBOT
CASES=("normal_prepare","contact_before_accept","initial_tf_pending","contact_before_dispatch_withdraw")
from smartdish_e_arch_preaccept import PreparedGate
from smartdish_e_arch_preaccept_channel import CHANNEL
from smartdish_e_arch_preaccept_parent import PreacceptParent
def need(ok,code):
    if not ok:raise RuntimeError(code)
def save(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(case,out):
    need(case in CASES and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
        and os.environ.get("SMARTDISH_E_ARCH_SAFETY_SHADOW")=="1"
        and os.environ.get("SMARTDISH_E_ARCH_PREACCEPT_CHILD_FIXTURE")=="1" and Path("/.dockerenv").is_file()
        and not os.environ.get("WSL_DISTRO_NAME") and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
        and os.environ.get("ROS_DOMAIN_ID")==str(210+CASES.index(case)),"ARCH_PROCESS_FIXTURE_SCOPE")
    import rclpy
    from rclpy.qos import QoSProfile,ReliabilityPolicy,qos_profile_sensor_data
    from geometry_msgs.msg import TransformStamped,Twist
    from tf2_msgs.msg import TFMessage
    from sensor_msgs.msg import LaserScan
    from nav_msgs.msg import Odometry
    from rosgraph_msgs.msg import Clock
    from ros_gz_interfaces.msg import Contacts,Contact
    from lifecycle_msgs.srv import GetState
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    source=os.environ["GITHUB_SHA"];run=os.environ["GITHUB_RUN_ID"]
    geom=out/"geometry.json";contacts=out/"contact_sources.json";cfg=out/"config.json"
    save(geom,{"floor":{"lo":[-10,-10,0],"hi":[10,10,0]},"obstacles":[]})
    save(contacts,{"/arch_fixture/contact":{"model":"floor","link":"body","collision":"floor_collision"}})
    save(cfg,dict(source_sha=source,run_id=run,geometry_path=str(geom),geometry_sha256=sha(geom),
        contact_sources_path=str(contacts),contact_sources_sha256=sha(contacts)))
    ident=dict(source_sha=source,run_id=run,request_id="fixture-"+case,leg="TO_TABLE",goal_uuid="a"*32)
    gate=HealthGate(source,run);prepared=PreparedGate(source,run);a,b=pair();rclpy.init();nodes=[]
    pre_rows=[];pre_events=[];request={k:v for k,v in ident.items() if k!="goal_uuid"};request["loaded_ids"]=[]
    parent=PreacceptParent(source,run,lambda v:send(a,v)) if case=="contact_before_dispatch_withdraw" else None
    if parent is not None:prepared=parent.gate;pre_events=parent.events
    def node(name):
        n=rclpy.create_node(name);nodes.append(n);return n
    src=node("arch_process_fixture_source");cm=node("collision_monitor");smooth=node("velocity_smoother")
    qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
    # Endpoints only; no Twist publication.
    cm.create_publisher(Twist,"/cmd_vel",qos);smooth.create_publisher(Twist,"/cmd_vel_smoothed",qos)
    def get_state(_,res):res.current_state.id=3;res.current_state.label="active";return res
    cm.create_service(GetState,"/collision_monitor/get_state",get_state)
    pubs={k:src.create_publisher(t,k,qos_profile_sensor_data) for k,t in (
        ("/scan",LaserScan),("/odom",Odometry),("/clock",Clock),("/arch_fixture/contact",Contacts),
        (POSE_PREFIX+ROBOT,TFMessage))}
    pubs["/tf"]=src.create_publisher(TFMessage,"/tf",qos)
    rows=[];events=[];sent=[];sim=80_000_000_000;last_pose=None;last_pub=0;seq=0;last_hb_seq=0;proc=None
    def stamp(obj,s):obj.sec=s//1_000_000_000;obj.nanosec=s%1_000_000_000
    def tf(pa,ch,s,xyz):
        t=TransformStamped();t.header.frame_id=pa;t.child_frame_id=ch;stamp(t.header.stamp,s)
        t.transform.translation.x,t.transform.translation.y,t.transform.translation.z=xyz;t.transform.rotation.w=1.
        return t
    def pub_cycle(*,odom=True,contact_bad=False,freeze_pose=False,tf_gap=False):
        nonlocal sim,last_pose
        sim+=50_000_000
        clk=Clock();stamp(clk.clock,sim);pubs["/clock"].publish(clk)
        s=LaserScan();s.header.frame_id="base_scan";stamp(s.header.stamp,sim)
        s.angle_min=-1.;s.angle_max=1.;s.angle_increment=.1;s.range_min=.12;s.range_max=3.5;s.ranges=[1.5]*21;pubs["/scan"].publish(s)
        if odom:
            o=Odometry();o.header.frame_id="odom";o.child_frame_id="base_footprint";stamp(o.header.stamp,sim)
            o.pose.pose.orientation.w=1.;pubs["/odom"].publish(o)
        # TF is sent ahead of the pose header, reducing unrelated first-pair
        # races. Freeze only briefly while binding; never restamp old input.
        transforms=[tf("map","odom",sim,[0.,0.,0.])]
        if not tf_gap:transforms.append(tf("odom","base_footprint",sim,[0.,0.,0.]))
        pubs["/tf"].publish(TFMessage(transforms=transforms))
        if last_pose is not None and not freeze_pose:
            pubs[POSE_PREFIX+ROBOT].publish(TFMessage(transforms=[tf("world",ROBOT,last_pose,[*NOMINAL[:2],0.])]))
        last_pose=sim
        ct=Contacts();stamp(ct.header.stamp,sim);h=Contact()
        h.collision1.name="obstacle::body::collision" if contact_bad else "floor::body::floor_collision"
        h.collision2.name="waffle_pi::wheel_left_link::wheel_left_collision";h.collision1.id=7;h.collision2.id=127;ct.contacts=[h]
        pubs["/arch_fixture/contact"].publish(ct)
        sent.append(dict(steady_ns=time.monotonic_ns(),sim_ns=sim,odom=odom,contact_bad=contact_bad,freeze_pose=freeze_pose,tf_gap=tf_gap))
    def drain():
        nonlocal last_hb_seq
        while True:
            try:payload=a.recv(MAX_PACKET+1)
            except BlockingIOError:break
            t=time.monotonic_ns();h=json.loads(payload)
            if h.get("channel")==CHANNEL:
                q=dict(received_ns=t,row=h);pre_rows.append(q)
                if parent is not None:parent.offer(q);parent.poll()
                else:prepared.observe(h,t,t)
                continue
            need(heartbeat_state(h,source,run,ident,t,last_hb_seq)=="FRESH_SHADOW","ARCH_PROCESS_HEARTBEAT")
            last_hb_seq=h["health_seq"];rows.append(dict(received_ns=t,row=h))
            if gate.active is not None:gate.observe(h,t)
    def spin_for(seconds,*,odom=True,contact_bad=False,freeze_pose=False,tf_gap=False,expect_alive=True):
        nonlocal last_pub
        until=time.monotonic()+seconds;once=contact_bad
        while time.monotonic()<until:
            if expect_alive:need(proc.poll() is None,"ARCH_PROCESS_EARLY_EXIT")
            now=time.monotonic()
            if now-last_pub>=.05:
                pub_cycle(odom=odom,contact_bad=once,freeze_pose=freeze_pose,tf_gap=tf_gap);once=False;last_pub=now
            for n in nodes:rclpy.spin_once(n,timeout_sec=0.)
            drain();time.sleep(.002)
    def event(kind,**extra):
        nonlocal seq
        seq+=1;t=time.monotonic_ns();v=ident|dict(seq=seq,kind=kind,steady_ns=t,**extra)
        if kind=="accepted":need(gate.bind(v,t),"ARCH_PROCESS_BIND")
        else:need(gate.event(v,t),"ARCH_PROCESS_GATE_EVENT")
        send(a,v);events.append(v);return v
    def pre_event(kind):
        t=time.monotonic_ns();v=dict(channel=CHANNEL,seq=len(pre_events)+1,kind=kind,steady_ns=t,request={k:x for k,x in request.items() if k!="loaded_ids"},loaded_ids=[])
        if kind=="dispatched":v["receipt_health_seq"]=prepared.last["health_seq"]
        send(a,v);pre_events.append(v);return t
    log=(out/"child.log").open("w")
    try:
        proc=subprocess.Popen([sys.executable,str(ROOT/"scripts/smartdish_e_arch_safety_process.py"),
            "--tf-out",str(out/"tf"),"--safety-out",str(out/"safety"),"--config",str(cfg),"--identity-fd",str(b.fileno()),"--preaccept-shadow"],
            pass_fds=(b.fileno(),),stdout=log,stderr=subprocess.STDOUT)
        b.close()
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            need(proc.poll() is None,"ARCH_PROCESS_START_EXIT")
            for n in nodes:rclpy.spin_once(n,timeout_sec=0.)
            if (out/"tf/ready.json").exists() and all(p.get_subscription_count()>0 for p in pubs.values()):break
            time.sleep(.02)
        else:raise RuntimeError("ARCH_PROCESS_DISCOVERY")
        spin_for(2.)
        # The real child must already have exact TF, original current pose.
        snap=json.loads((out/"tf/snapshot.json").read_text())
        need(snap["current"]["complete"] and ROBOT in snap["previous_pose_stamps"],"ARCH_PROCESS_WARMUP_TF")
        if case=="initial_tf_pending":
            spin_for(.2,tf_gap=True)
        if parent is not None:need(parent.begin(request,[]),"PREPARE_PARENT")
        else:
            need(prepared.prepare(request,time.monotonic_ns()),"PREPARE_PARENT")
            pre_event("prepare")
        if case=="initial_tf_pending":
            spin_for(.15,tf_gap=True)
            need(len(pre_rows)>=2 and all(x["row"]["readiness_pending"] and not x["row"]["faults"] for x in pre_rows)
                and not prepared.decision(time.monotonic_ns())["ready_shadow"] and prepared.fault is None
                and len(pre_events)==1 and not events,"PREPARE_INITIAL_TF_NO_SEND")
            spin_for(.2)
            need(prepared.decision(time.monotonic_ns())["ready_shadow"] and not prepared.fault
                and not pre_rows[-1]["row"]["readiness_pending"],"PREPARE_INITIAL_TF_RECOVERY")
        else:spin_for(.15,freeze_pose=True)
        need(len(pre_rows)>=2 and prepared.decision(time.monotonic_ns())["ready_shadow"],"PREPARE_CHILD_BASELINE:"+str(prepared.fault))
        spin_for(.2)
        need(len(pre_rows)>=4 and not prepared.fault and pre_rows[-1]["row"]["valid_until_ns"]>pre_rows[0]["row"]["valid_until_ns"],"PREPARE_REFRESH")
        if parent is not None:
            spin_for(.15,contact_bad=True);spin_for(.15)
            d=parent.poll();need(d["fault"] is not None and d["phase"]=="PREPARED" and d["actual_uuid"] is None and not d["ready_shadow"],"PREPARE_WITHDRAW_CONTACT")
            first=d["fault"]
            need(parent.withdraw_failed("CONTACT_OBSERVATION",nav_active=False,nav_locked=True,transfer_locked=True,
                deferred_pending=False,nav_quiescent=True,goal_count=0),"PREPARE_WITHDRAW_SEND")
            spin_for(.15);proc.send_signal(signal.SIGTERM);proc.wait(timeout=5);drain()
            rc=json.loads((out/"safety/preaccept_events.json").read_text());inbox=json.loads((out/"safety/identity_events.json").read_text())
            w=json.loads((out/"safety/writer_receipt.json").read_text());pr=parent.receipt()
            need(proc.returncode==0 and w["complete"] and rc["phase"]=="IDLE" and pr["decision"]["phase"]=="IDLE" and pr["decision"]["fault"]==first,"PREPARE_WITHDRAW_CLOSED")
            need(rc["first_fault"]["code"]=="CONTACT_OBSERVATION" and rc["withdrawals"][0]["first_child_fault"]==rc["first_fault"] and rc["withdrawals"][0]["event"]==pre_events[-1],"PREPARE_WITHDRAW_STICKY_ORIGIN")
            need(not rows and not events and not parent.dispatches and not parent.handoffs and inbox["event_count"]==0 and inbox["active"] is None and [x["kind"] for x in pre_events]==["prepare","withdraw"],"PREPARE_WITHDRAW_NO_ACTION")
            need(rc["sent"]==len(pre_rows)==pr["received"] and rc["lost"]==0,"PREPARE_WITHDRAW_RECEIPTS")
            with gzip.open(out/"safety/history.jsonl.gz","rb") as fp:raw=fp.read()
            need(hashlib.sha256(raw).hexdigest()==w["logical_sha256"],"PREPARE_WITHDRAW_HISTORY")
            history={x["health_seq"]:x for x in map(json.loads,raw.splitlines())}
            need(all(history[x["row"]["health_seq"]]["preaccept_receipt"]==x["row"] for x in pre_rows),"PREPARE_WITHDRAW_ORIGIN_JOIN")
            save(out/"withdraw_parent.json",pr)
            save(out/"result.json",dict(case=case,source_sha=source,run_id=run,prepared_receipts=len(pre_rows),
                accepted_heartbeats=0,initial_pending_receipts=0,first_fault=rc["first_fault"],faults=rc["faults"],child_exit=proc.returncode,
                history_rows=len(history),velocity_messages_published=0,motion_authorization="NONE",
                result="ARCH_PREACCEPT_CHILD_PASS",scope="ACTUAL_CHILD_DDS_FIXTURE_NOT_GAZEBO_OR_ACTION",withdrawal_closed=True))
            return
        need(prepared.dispatched(time.monotonic_ns()),"PREPARE_DISPATCH")
        pre_event("dispatched")
        if case=="contact_before_accept":
            spin_for(.15,contact_bad=True);spin_for(.15)
            need(prepared.fault is not None and any("CONTACT_OBSERVATION" in x["row"]["faults"] for x in pre_rows),"PREPARE_CONTACT_BEFORE_ACCEPT")
        event("accepted",loaded_ids=[])
        # Late fixture identity supplied as explicit test data; real action UUID
        # is proven separately in the preceding six-case Action fixture.
        spin_for(.1,freeze_pose=True);spin_for(.2)
        need(len(rows)>=2,"PREPARE_ACCEPTED_HEARTBEAT_MISSING")
        if case!="contact_before_accept":
            need(not any(x["row"]["candidate_faults"] for x in rows) and gate.fault is None,"PREPARE_NOMINAL_HEARTBEAT")
        else:
            need(all("CONTACT_OBSERVATION" in x["row"]["candidate_faults"] for x in rows) and gate.fault is not None,"PREPARE_LATCH_HANDOFF")
        event("terminal",terminal_status="CANCELED");spin_for(.1)
        event("stop_verified",terminal_status="CANCELED");spin_for(.15)
        proc.send_signal(signal.SIGTERM);proc.wait(timeout=5);drain()
        need(proc.returncode==0,"PREPARE_CHILD_EXIT")
        w=json.loads((out/"safety/writer_receipt.json").read_text());rc=json.loads((out/"safety/preaccept_events.json").read_text())
        inbox=json.loads((out/"safety/identity_events.json").read_text())
        need(w["complete"] and rc["sent"]==len(pre_rows) and rc["lost"]==0 and rc["phase"]=="IDLE" and inbox["event_count"]==3 and inbox["active"] is None,"PREPARE_CHILD_RECEIPTS")
        with gzip.open(out/"safety/history.jsonl.gz","rb") as fp:raw=fp.read()
        need(hashlib.sha256(raw).hexdigest()==w["logical_sha256"],"PREPARE_HISTORY_SHA")
        history={x["health_seq"]:x for x in map(json.loads,raw.splitlines())}
        need(all(history[x["row"]["health_seq"]]["preaccept_receipt"]==x["row"] for x in pre_rows),"PREPARE_ORIGIN_JOIN")
        chosen=[x["row"] for x in pre_rows if x["row"]["health_seq"]==pre_events[1]["receipt_health_seq"]]
        need(len(chosen)==1 and rc["dispatch_receipt"]==chosen[0] and chosen[0]["steady_ns"]<=pre_events[1]["steady_ns"]<=chosen[0]["valid_until_ns"],"PREPARE_DISPATCH_ORIGIN")
        save(out/"result.json",dict(case=case,source_sha=source,run_id=run,prepared_receipts=len(pre_rows),
            accepted_heartbeats=len(rows),initial_pending_receipts=sum(bool(x["row"].get("readiness_pending")) for x in pre_rows),first_fault=rc["first_fault"],faults=rc["faults"],child_exit=proc.returncode,
            history_rows=len(history),velocity_messages_published=0,motion_authorization="NONE",
            result="ARCH_PREACCEPT_CHILD_PASS",scope="ACTUAL_CHILD_DDS_FIXTURE_NOT_GAZEBO_OR_ACTION"))
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        save(out/"parent_receipts.json",dict(heartbeats=rows,events=events,prepare_events=pre_events,prepare_receipts=pre_rows,fixture_publications=sent,gate_fault=gate.fault,child_exit=proc.returncode if proc else None))
        log.close();a.close();b.close()
        for n in reversed(nodes):n.destroy_node()
        rclpy.shutdown()
if __name__=="__main__":main(sys.argv[1],sys.argv[2])
