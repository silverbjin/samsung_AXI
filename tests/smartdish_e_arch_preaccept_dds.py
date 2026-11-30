"""Actual isolated Jazzy DDS request/receipt and NavigateToPose action fixture.
Sensor messages and action server are fixtures; no Gazebo, physical motion,
production request topic, or velocity command publication.
"""
import json,math,os,sys,time,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_robot")]
import rclpy
from rclpy.qos import QoSProfile,ReliabilityPolicy,qos_profile_sensor_data
from rclpy.action import ActionServer,ActionClient,GoalResponse,CancelResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from geometry_msgs.msg import TransformStamped,Twist
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
from ros_gz_interfaces.msg import Contacts,Contact
from lifecycle_msgs.srv import GetState
from std_msgs.msg import String
from nav2_msgs.action import NavigateToPose
from smartdish_e_arch_safety_inputs import LiveSafetyInputs
from smartdish_a04_clearance import NOMINAL
from smartdish_robot.product_gazebo_backend import DISH_NAMES,TRAY_TOP,PLATE_HEIGHT
from smartdish_robot.product_physics import ROBOT
from smartdish_e_arch_tf_inputs import POSE_PREFIX
from smartdish_e_arch_preaccept import PreparedGate,prepared_receipt,request_key
from smartdish_e_arch_failure_review import zero_dwell
from smartdish_robot.product_navigation import NavigationBoundary
from smartdish_robot.product_contract import PROFILE,StopMonitor
CASES=("normal_empty","normal_loaded","stale_before_send","missing_receipt","late_accept","wrong_request")
def need(ok,code):
    if not ok:raise RuntimeError(code)
def main(case,out):
    need(case in CASES and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
        and os.environ.get("SMARTDISH_E_ARCH_PREACCEPT_FIXTURE")=="1" and Path("/.dockerenv").is_file()
        and not os.environ.get("WSL_DISTRO_NAME") and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
        and os.environ.get("ROS_DOMAIN_ID")==str(200+CASES.index(case)),"PREACCEPT_FIXTURE_SCOPE")
    source=os.environ["GITHUB_SHA"];run=os.environ["GITHUB_RUN_ID"]
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    rclpy.init();nodes=[]
    def create(name):
        n=rclpy.create_node(name);nodes.append(n);return n
    src=create("arch_preaccept_source");cm=create("collision_monitor");smooth=create("velocity_smoother")
    obs=create("arch_preaccept_observer");client=create("arch_preaccept_client")
    server=rclpy.create_node("arch_preaccept_action_fixture")
    qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
    cm.create_publisher(Twist,"/cmd_vel",qos);smooth.create_publisher(Twist,"/cmd_vel_smoothed",qos)
    cm_state=[3]
    def get_state(_,res):
        res.current_state.id=cm_state[0];res.current_state.label="active";return res
    cm.create_service(GetState,"/collision_monitor/get_state",get_state)
    pubs={k:src.create_publisher(t,k,qos_profile_sensor_data) for k,t in (("/scan",LaserScan),("/odom",Odometry),("/clock",Clock),("/arch_fixture/contact",Contacts))}
    pubs["/tf"]=src.create_publisher(TFMessage,"/tf",qos)
    loaded=case=="normal_loaded";names=(ROBOT,*DISH_NAMES) if loaded else (ROBOT,)
    for name in names:pubs[POSE_PREFIX+name]=src.create_publisher(TFMessage,POSE_PREFIX+name,qos_profile_sensor_data)
    geom={"floor":{"lo":[-10,-10,0],"hi":[10,10,0]},"obstacles":[]}
    collector=LiveSafetyInputs(obs,geom, {"/arch_fixture/contact":{"model":"floor","link":"body","collision":"floor_collision"}},source,run)
    key=dict(source_sha=source,run_id=run,request_id="fixture-"+case,leg="TO_RETURN" if loaded else "TO_TABLE")
    request=key|dict(loaded_ids=[11,12,13] if loaded else [])
    gate=PreparedGate(source,run);stop=StopMonitor(dwell_s=1.3)
    requests=[];receipts=[];origins=[];events=[];raw=[];results=[];server_rows=[];errors=[]
    server_active=threading.Event();release=threading.Event();done=threading.Event();pending=threading.Event()
    def server_goal(_):
        server_rows.append(dict(kind="goal_request",steady_ns=time.monotonic_ns()))
        pending.set()
        if case=="late_accept" and not release.wait(5.):return GoalResponse.REJECT
        return GoalResponse.ACCEPT
    def uid(h):return bytes(h.goal_id.uuid).hex()
    def execute(h):
        server_active.set();server_rows.append(dict(kind="accepted",uuid=uid(h),steady_ns=time.monotonic_ns()))
        start=time.monotonic()
        try:
            while not done.is_set() and time.monotonic()-start<8:
                if h.is_cancel_requested:
                    h.canceled();server_rows.append(dict(kind="terminal",uuid=uid(h),status="CANCELED",steady_ns=time.monotonic_ns()));return NavigateToPose.Result()
                if case.startswith("normal") and time.monotonic()-start>=.5:
                    h.succeed();server_rows.append(dict(kind="terminal",uuid=uid(h),status="SUCCEEDED",steady_ns=time.monotonic_ns()));return NavigateToPose.Result()
                time.sleep(.005)
            h.abort();return NavigateToPose.Result()
        finally:server_active.clear()
    def cancel(h):
        server_rows.append(dict(kind="cancel_request",uuid=uid(h),steady_ns=time.monotonic_ns()));return CancelResponse.ACCEPT
    group=ReentrantCallbackGroup();sx=MultiThreadedExecutor(num_threads=3);sx.add_node(server)
    action=ActionServer(server,NavigateToPose,"/arch_fixture/preaccept/navigate_to_pose",execute_callback=execute,
        goal_callback=server_goal,cancel_callback=cancel,callback_group=group)
    ac=ActionClient(client,NavigateToPose,"/arch_fixture/preaccept/navigate_to_pose")
    def build(_):
        g=NavigateToPose.Goal();g.pose.header.frame_id="map";g.pose.pose.orientation.w=1.;return g
    nav=NavigationBoundary(ac,build,stop,lambda *_:True,lambda d:results.append(("result",d)),
        lambda d:results.append(("cancel",d)),preflight=lambda:True,arrival_verified=lambda _:True)
    def odom(m):
        at=time.monotonic_ns();s=m.header.stamp.sec*10**9+m.header.stamp.nanosec
        v=[m.twist.twist.linear.x,m.twist.twist.linear.y,m.twist.twist.linear.z];w=[m.twist.twist.angular.x,m.twist.twist.angular.y,m.twist.twist.angular.z]
        raw.append(dict(steady_ns=at,sim_ns=s,linear=v,angular=w));stop.observe(s,at/1e9,math.hypot(*v),math.hypot(*w))
    client.create_subscription(Odometry,"/odom",odom,qos_profile_sensor_data)
    def evidence(kind,body,at,extra):
        row=key|dict(goal_uuid=body["goal_uuid"],kind=kind,steady_ns=round(at*1e9),**extra)
        events.append(row)
        if kind=="accepted":
            ok=gate.accepted(row|dict(loaded_ids=request["loaded_ids"]),time.monotonic_ns())
            need(ok==(case!="late_accept"),"PREACCEPT_ACTUAL_BIND")
            need(gate.actual is not None and gate.actual["goal_uuid"]==row["goal_uuid"],"PREACCEPT_LATE_UUID_LOST")
        elif kind=="stop_verified":need(gate.close(row,time.monotonic_ns()),"PREACCEPT_CLOSE")
    nav.evidence_hook=evidence
    prep=client.create_publisher(String,"/arch_fixture/preaccept/request",qos)
    answer=obs.create_publisher(String,"/arch_fixture/preaccept/receipt",qos)
    def msg(d):return String(data=json.dumps(d,allow_nan=False))
    def on_request(m):
        q=json.loads(m.data);requests.append(dict(body=q,received_ns=time.monotonic_ns()))
        need(q==request,"PREACCEPT_DDS_REQUEST_CHANGED")
        if case=="missing_receipt":return
        # Original observed snapshot, no synthetic UUID or freshness rewrite.
        row=collector.snapshot();receipt=prepared_receipt(q,row,geom)
        origins.append(dict(snapshot=row,receipt=receipt))
        if case=="wrong_request":receipt=receipt|dict(request=receipt["request"]|{"request_id":"wrong"})
        answer.publish(msg(receipt))
    obs.create_subscription(String,"/arch_fixture/preaccept/request",on_request,qos)
    def on_receipt(m):
        t=time.monotonic_ns();q=json.loads(m.data);receipts.append(dict(body=q,received_ns=t))
    client.create_subscription(String,"/arch_fixture/preaccept/receipt",on_receipt,qos)
    def spin_server():
        try:sx.spin()
        except Exception as e:
            if not done.is_set():errors.append(repr(e))
    thread=threading.Thread(target=spin_server,daemon=True);thread.start()
    sim=80_000_000_000;counter=0;last=None;baseline=None;final=None
    def st(obj,s):
        obj.sec=s//1_000_000_000;obj.nanosec=s%1_000_000_000
    def transform(pa,ch,s,xyz,q):
        t=TransformStamped();t.header.frame_id=pa;t.child_frame_id=ch;st(t.header.stamp,s)
        t.transform.translation.x,t.transform.translation.y,t.transform.translation.z=xyz
        t.transform.rotation.x,t.transform.rotation.y,t.transform.rotation.z,t.transform.rotation.w=q
        return t
    def send(injected=False):
        nonlocal sim,counter
        sim+=50_000_000;counter+=1
        inj="odom_stale" if injected else "normal"
        x=9.99 if inj=="clearance" else NOMINAL[0];y=NOMINAL[1]
        q=[math.sin(.05),0.,0.,math.cos(.05)] if inj=="tilt" else [0.,0.,0.,1.]
        clk=Clock();st(clk.clock,sim-1_000_000_000 if inj=="clock_reverse" else sim);pubs["/clock"].publish(clk)
        if inj!="scan_stale":
            s=LaserScan();s.header.frame_id="base_scan";st(s.header.stamp,sim);s.angle_min=-1.;s.angle_max=1.;s.angle_increment=.1;s.range_min=.12;s.range_max=3.5;s.ranges=[1.5]*21;pubs["/scan"].publish(s)
        if inj!="odom_stale":
            o=Odometry();o.header.frame_id="odom";o.child_frame_id="base_footprint";st(o.header.stamp,sim);o.pose.pose.orientation.w=1.
            o.twist.twist.linear.x=.26 if inj=="speed" else float("nan") if inj=="odom_invalid" else (.1 if server_active.is_set() else 0.)
            pubs["/odom"].publish(o)
        if inj!="tf_loss":
            v=transform("map","odom",sim,[0.,0.,0.],[0.,0.,0.,1.])
            w=transform("odom","base_footprint",sim,[x-NOMINAL[0]+(.11 if inj=="registration" else 0.),y-NOMINAL[1],0.],[0.,0.,0.,1.])
            pubs["/tf"].publish(TFMessage(transforms=[v,w]))
        raw_q=[0.,0.,0.,0.] if inj=="pose_invalid" else q
        pubs[POSE_PREFIX+ROBOT].publish(TFMessage(transforms=[transform("world",ROBOT,sim,[x,y,0.],raw_q)]))
        if loaded:
            for i,name in enumerate(DISH_NAMES):
                px=x+(.021 if inj=="dish_offset" and i==0 else 0.)
                pubs[POSE_PREFIX+name].publish(TFMessage(transforms=[transform("world",name,sim,[px,y,TRAY_TOP+PLATE_HEIGHT*(i+.5)],[0.,0.,0.,1.])]))
        ct=Contacts();st(ct.header.stamp,sim);h=Contact()
        h.collision1.name="floor::body::floor_collision" if inj not in ("contact_unexpected","contact_unidentified") else "" if inj=="contact_unidentified" else "obstacle::body::collision"
        h.collision2.name="waffle_pi::wheel_left_link::wheel_left_collision"
        h.collision1.id=7;h.collision2.id=127;ct.contacts=[h];pubs["/arch_fixture/contact"].publish(ct)
        if inj=="cm_inactive":cm_state[0]=2
    def spin_for(seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            for n in nodes:rclpy.spin_once(n,timeout_sec=0.)
            time.sleep(.001)

    fault_ns=None;send_ns=None;accepted_late_uuid=None;gate_at_failure=None;proof=None
    try:
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            if all(p.get_subscription_count()>0 for p in pubs.values()) and collector.cm.service_is_ready() and ac.server_is_ready() and prep.get_subscription_count()==1 and answer.get_subscription_count()==1:break
            spin_for(.05)
        else:raise RuntimeError("PREACCEPT_DISCOVERY")
        # Warm up DDS with exact original TF/pose and CM lease.
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            send();spin_for(.05);last=collector.snapshot()
            baseline=prepared_receipt(request,last,geom)
            if not baseline["faults"]:break
        else:raise RuntimeError("PREACCEPT_BASELINE:"+str(baseline["faults"]))
        need(gate.prepare(request,time.monotonic_ns()),"PREACCEPT_PREPARE")
        # Activate contact observation for this isolated prepared window.
        collector.state.active=True
        prep.publish(msg(request))
        deadline=time.monotonic()+2
        while time.monotonic()<deadline and not receipts:
            spin_for(.02)
            if case=="missing_receipt" and requests:break
        need(len(requests)==1,"PREACCEPT_REQUEST_COUNT")
        if case=="missing_receipt":
            need(not receipts and not gate.decision(time.monotonic_ns())["ready_shadow"],"PREACCEPT_MISSING_READY")
            need(not gate.dispatched(time.monotonic_ns()),"PREACCEPT_MISSING_SEND")
        else:
            need(len(receipts)==len(origins)==1 and not origins[0]["receipt"]["faults"],"PREACCEPT_RECEIPT_ORIGIN")
            rr=receipts[0]
            ok=gate.observe(rr["body"],rr["received_ns"],time.monotonic_ns())
            if case=="wrong_request":need(not ok and gate.fault["reason"]=="PREPARE_RECEIPT_ID","PREACCEPT_WRONG_ID")
            else:need(ok,"PREACCEPT_VALID_RECEIPT:"+str(gate.fault))
            if case=="stale_before_send":
                while time.monotonic_ns()<=rr["body"]["valid_until_ns"]:send();spin_for(.02)
                need(not gate.dispatched(time.monotonic_ns()) and gate.fault["reason"]=="PREPARE_DISPATCH_WITHOUT_FRESH_RECEIPT","PREACCEPT_STALE_SEND")
            elif case.startswith("normal") or case=="late_accept":
                send_ns=time.monotonic_ns();need(gate.dispatched(send_ns),"PREACCEPT_DISPATCH")
                nav.start(dict(schema_version=2,profile=PROFILE,request_id=key["request_id"],leg=key["leg"],destination_id="DISH_RETURN" if loaded else "T03"))
                deadline=time.monotonic()+10
                while time.monotonic()<deadline and nav.active is not None:
                    send();spin_for(.04)
                    # Check pending observation expiry BEFORE consuming actual acceptance.
                    d=gate.decision(time.monotonic_ns())
                    if d["cancel_required"] and fault_ns is None:
                        fault_ns=time.monotonic_ns();gate_at_failure=d
                        need(case=="late_accept" and nav.active.handle is None and pending.is_set(),"PREACCEPT_FAULT_NOT_PENDING")
                        nav.abort_pending();need(nav.active.cancel_requested,"PREACCEPT_PENDING_CANCEL")
                        release.set()
                    nav.tick()
                    if gate.actual is not None:accepted_late_uuid=gate.actual["goal_uuid"]
                need(nav.active is None and len(results)==1 and not errors,"PREACCEPT_ACTION_COMPLETION")
                need([v["kind"] for v in events]==["accepted","terminal","stop_verified"],"PREACCEPT_ACTION_EVENTS")
                expected="CANCELED" if case=="late_accept" else "SUCCEEDED";uuid=events[0]["goal_uuid"]
                need(all(v["goal_uuid"]==uuid for v in events) and all(v.get("uuid",uuid)==uuid for v in server_rows),"PREACCEPT_ACTION_UUID")
                need(events[1]["terminal_status"]==events[2]["terminal_status"]==expected and server_rows[-1]["status"]==expected,"PREACCEPT_ACTION_TERMINAL")
                proof=zero_dwell(raw,events[1]["steady_ns"],events[2]["steady_ns"])
                if case=="late_accept":
                    need(gate.fault["reason"]=="PREPARE_PENDING_ACCEPT_OBSERVATION_EXPIRED" and send_ns<fault_ns<events[0]["steady_ns"] and gate_at_failure["actual_uuid"] is None and accepted_late_uuid==uuid and nav.locked and nav.last_receipt is None,"PREACCEPT_LATE_CANCEL_CAUSALITY")
                    need(results[0][0]=="cancel" and results[0][1]["status"]=="ACK" and results[0][1]["stop_verified"] and len([v for v in server_rows if v["kind"]=="cancel_request"])==1,"PREACCEPT_LATE_ACK")
                else:need(not gate.fault and results[0][0]=="result" and results[0][1]["result"]=="SUCCEEDED","PREACCEPT_NORMAL_RESULT")
        if case in ("stale_before_send","missing_receipt","wrong_request"):
            spin_for(.15);need(not server_rows and nav.active is None and not events and not results and send_ns is None,"PREACCEPT_UNAUTHORIZED_ACTION")
        need(client.count_publishers("/cmd_vel_nav")==0 and client.count_publishers("/cmd_vel")==1 and client.count_publishers("/cmd_vel_smoothed")==1,"PREACCEPT_GRAPH")
        report=dict(case=case,source_sha=source,run_id=run,scope="ISOLATED_ACTUAL_DDS_ACTION_FIXTURE_NOT_GAZEBO",
            request=request,request_count=len(requests),receipt_count=len(receipts),send_ns=send_ns,fault_ns=fault_ns,gate_at_failure=gate_at_failure,
            fault=gate.fault,server_events=server_rows,nav_events=events,results=results,raw_stop=proof,velocity_messages_published=0,
            motion_authorization="NONE",verdict="ARCH_PREACCEPT_DDS_ACTION_PASS")
        (out/"result.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n");print(json.dumps(report))
    finally:
        (out/"evidence.json").write_text(json.dumps(dict(requests=requests,receipts=receipts,origins=origins,server=server_rows,nav=events,results=results,gate_fault=gate.fault,errors=errors),indent=2,allow_nan=False)+"\n")
        (out/"raw_odom.jsonl").write_text("".join(json.dumps(v)+"\n" for v in raw))
        done.set();release.set();sx.shutdown(timeout_sec=5);thread.join(5);action.destroy();ac.destroy();server.destroy_node()
        for n in reversed(nodes):n.destroy_node()
        rclpy.shutdown()
if __name__=="__main__":main(sys.argv[1],sys.argv[2])
