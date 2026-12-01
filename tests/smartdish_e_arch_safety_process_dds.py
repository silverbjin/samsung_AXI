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
CASES=("odom_recovery","contact_transient","child_loss")
def need(ok,code):
    if not ok:raise RuntimeError(code)
def save(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(case,out):
    need(case in CASES and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
        and os.environ.get("SMARTDISH_E_ARCH_SAFETY_SHADOW")=="1"
        and os.environ.get("SMARTDISH_E_ARCH_PROCESS_FIXTURE")=="1" and Path("/.dockerenv").is_file()
        and not os.environ.get("WSL_DISTRO_NAME") and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
        and os.environ.get("ROS_DOMAIN_ID")==str(180+CASES.index(case)),"ARCH_PROCESS_FIXTURE_SCOPE")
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
    gate=HealthGate(source,run);a,b=pair();rclpy.init();nodes=[]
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
    def pub_cycle(*,odom=True,contact_bad=False,freeze_pose=False):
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
        pubs["/tf"].publish(TFMessage(transforms=[tf("map","odom",sim,[0.,0.,0.]),tf("odom","base_footprint",sim,[0.,0.,0.])]))
        if last_pose is not None and not freeze_pose:
            pubs[POSE_PREFIX+ROBOT].publish(TFMessage(transforms=[tf("world",ROBOT,last_pose,[*NOMINAL[:2],0.])]))
        last_pose=sim
        ct=Contacts();stamp(ct.header.stamp,sim);h=Contact()
        h.collision1.name="obstacle::body::collision" if contact_bad else "floor::body::floor_collision"
        h.collision2.name="waffle_pi::wheel_left_link::wheel_left_collision";h.collision1.id=7;h.collision2.id=127;ct.contacts=[h]
        pubs["/arch_fixture/contact"].publish(ct)
        sent.append(dict(steady_ns=time.monotonic_ns(),sim_ns=sim,odom=odom,contact_bad=contact_bad,freeze_pose=freeze_pose))
    def drain():
        nonlocal last_hb_seq
        while True:
            try:payload=a.recv(MAX_PACKET+1)
            except BlockingIOError:break
            t=time.monotonic_ns();h=json.loads(payload)
            need(heartbeat_state(h,source,run,ident,t,last_hb_seq)=="FRESH_SHADOW","ARCH_PROCESS_HEARTBEAT")
            last_hb_seq=h["health_seq"];rows.append(dict(received_ns=t,row=h))
            if gate.active is not None:gate.observe(h,t)
    def spin_for(seconds,*,odom=True,contact_bad=False,freeze_pose=False,expect_alive=True):
        nonlocal last_pub
        until=time.monotonic()+seconds;once=contact_bad
        while time.monotonic()<until:
            if expect_alive:need(proc.poll() is None,"ARCH_PROCESS_EARLY_EXIT")
            now=time.monotonic()
            if now-last_pub>=.05:
                pub_cycle(odom=odom,contact_bad=once,freeze_pose=freeze_pose);once=False;last_pub=now
            for n in nodes:rclpy.spin_once(n,timeout_sec=0.)
            drain();time.sleep(.002)
    def event(kind,**extra):
        nonlocal seq
        seq+=1;t=time.monotonic_ns();v=ident|dict(seq=seq,kind=kind,steady_ns=t,**extra)
        if kind=="accepted":need(gate.bind(v,t),"ARCH_PROCESS_BIND")
        else:need(gate.event(v,t),"ARCH_PROCESS_GATE_EVENT")
        send(a,v);events.append(v);return v
    log=(out/"child.log").open("w")
    try:
        proc=subprocess.Popen([sys.executable,str(ROOT/"scripts/smartdish_e_arch_safety_process.py"),
            "--tf-out",str(out/"tf"),"--safety-out",str(out/"safety"),"--config",str(cfg),"--identity-fd",str(b.fileno())],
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
        event("accepted",loaded_ids=[])
        spin_for(.15,freeze_pose=True)
        spin_for(.25)
        need(len(rows)>=2 and not any(x["row"]["candidate_faults"] for x in rows) and gate.decision(time.monotonic_ns())["status"]=="FRESH_SHADOW_ONLY","ARCH_PROCESS_BASELINE:"+str(gate.fault))
        inject_ns=time.monotonic_ns()
        if case=="child_loss":
            # SIGTERM deliberately terminates only the isolated read-only child.
            proc.send_signal(signal.SIGTERM);proc.wait(timeout=5)
            spin_for(.45,expect_alive=False)
            decision=gate.decision(time.monotonic_ns())
            need(decision["fault"]["reason"]=="ARCH_HEALTH_HEARTBEAT_EXPIRED","ARCH_PROCESS_LOSS_NOT_DETECTED")
            need(proc.returncode!=0,"ARCH_PROCESS_UNCLOSED_ID_MUST_FAIL")
            save(out/"result.json",dict(case=case,source_sha=source,run_id=run,inject_ns=inject_ns,decision=decision,
                heartbeat_count=len(rows),child_exit=proc.returncode,motion_authorization="NONE",
                velocity_messages_published=0,result="ARCH_ACTUAL_CHILD_DDS_CASE_PASS",scope="ISOLATED_DDS_NOT_GAZEBO"))
            return
        code="ODOM_FRESHNESS" if case=="odom_recovery" else "CONTACT_OBSERVATION"
        spin_for(.45 if case=="odom_recovery" else .2,odom=case!="odom_recovery",contact_bad=case=="contact_transient")
        spin_for(.5)
        bad=[x for x in rows if code in x["row"]["candidate_faults"]]
        need(bool(bad),"ARCH_PROCESS_FAULT_NOT_DELIVERED:"+code)
        first=bad[0];h=first["row"];first_fault=h["first_safety_fault"]
        need(first_fault["identity"]==ident and first_fault["health_seq"]==h["health_seq"] and code in first_fault["codes"] and first_fault["steady_ns"]>=inject_ns,"ARCH_PROCESS_FIRST_FAULT")
        need(all(code in x["row"]["candidate_faults"] for x in rows if x["row"]["health_seq"]>=h["health_seq"]),"ARCH_PROCESS_STICKY_LOST")
        if case=="odom_recovery":
            need(any(code not in x["row"]["instant_candidate_faults"] and code in x["row"]["candidate_faults"] for x in bad[1:]),"ARCH_PROCESS_RECOVERY_NOT_OBSERVED")
        need(gate.fault is not None and code in gate.fault["reason"],"ARCH_PROCESS_PARENT_LATCH")
        event("terminal",terminal_status="CANCELED");spin_for(.1)
        event("stop_verified",terminal_status="CANCELED");spin_for(.15)
        proc.send_signal(signal.SIGTERM);proc.wait(timeout=5);drain()
        need(proc.returncode==0,"ARCH_PROCESS_CHILD_EXIT")
        w=json.loads((out/"safety/writer_receipt.json").read_text());receipt=json.loads((out/"safety/heartbeat_sent.json").read_text())
        inbox=json.loads((out/"safety/identity_events.json").read_text())
        need(w["complete"] and w["dropped"]==0 and receipt["sent"]==len(rows) and receipt["lost"]==0 and receipt["immediate_fault_beats"]>=1 and inbox["event_count"]==3 and inbox["active"] is None and inbox["first_fault"] is None,"ARCH_PROCESS_RECEIPTS")
        with gzip.open(out/"safety/history.jsonl.gz","rb") as fp:raw=fp.read()
        need(hashlib.sha256(raw).hexdigest()==w["logical_sha256"],"ARCH_PROCESS_HISTORY_SHA")
        history=[json.loads(x) for x in raw.splitlines()];origin=[x for x in history if x["health_seq"]==h["health_seq"]]
        need(len(origin)==1 and code in origin[0]["candidate_faults"] and origin[0]["first_safety_fault"]==first_fault,"ARCH_PROCESS_ORIGIN_JOIN")
        need(not any("/navigate_to_pose/_action/" in n for n,_ in src.get_service_names_and_types()),"ARCH_PROCESS_ACTION_PRESENT")
        save(out/"result.json",dict(case=case,source_sha=source,run_id=run,inject_ns=inject_ns,first_fault=first_fault,
            first_receive_ns=first["received_ns"],sticky_heartbeats=len(bad),immediate_fault_beats=receipt["immediate_fault_beats"],
            child_exit=proc.returncode,history_rows=len(history),heartbeat_count=len(rows),gate_fault=gate.fault,
            velocity_messages_published=0,motion_authorization="NONE",result="ARCH_ACTUAL_CHILD_DDS_CASE_PASS",scope="ISOLATED_DDS_NOT_GAZEBO"))
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        save(out/"parent_receipts.json",dict(heartbeats=rows,events=events,fixture_publications=sent,gate_fault=gate.fault,child_exit=proc.returncode if proc else None))
        log.close();a.close();b.close()
        for n in reversed(nodes):n.destroy_node()
        rclpy.shutdown()
if __name__=="__main__":main(sys.argv[1],sys.argv[2])
