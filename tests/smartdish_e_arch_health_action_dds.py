"""Real Jazzy DDS Action/StopMonitor fixture only; no Gazebo or real robot.
An isolated action server exercises actual rclpy Goal UUID and cancel protocol.
Never publishes Twist/velocity, never connects to product action endpoint.
"""
import json,math,os,sys,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_robot")]
from smartdish_robot.product_navigation import NavigationBoundary
from smartdish_robot.product_contract import PROFILE,StopMonitor
from smartdish_e_arch_health_gate import HealthGate
from smartdish_e_arch_identity_channel import pair,send
from smartdish_e_arch_failure_review import zero_dwell
CASES=("normal","heartbeat_expired","candidate_fault","wrong_uuid")
def need(ok,code):
    if not ok:raise RuntimeError(code)
def main(case,out):
    need(case in CASES and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
        and os.environ.get("SMARTDISH_E_ARCH_ACTION_FIXTURE")=="1" and Path("/.dockerenv").is_file()
        and not os.environ.get("WSL_DISTRO_NAME") and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
        and os.environ.get("ROS_DOMAIN_ID")==str(160+CASES.index(case)),"ARCH_ACTION_FIXTURE_SCOPE")
    source=os.environ["GITHUB_SHA"];run=os.environ["GITHUB_RUN_ID"]
    import rclpy
    from rclpy.action import ActionServer,ActionClient,GoalResponse,CancelResponse
    from rclpy.callback_groups import ReentrantCallbackGroup
    from rclpy.executors import MultiThreadedExecutor,SingleThreadedExecutor
    from rclpy.qos import qos_profile_sensor_data
    from nav2_msgs.action import NavigateToPose
    from nav_msgs.msg import Odometry
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    rclpy.init()
    server=rclpy.create_node("arch_action_fixture_server");client=rclpy.create_node("arch_action_fixture_client")
    group=ReentrantCallbackGroup();sx=MultiThreadedExecutor(num_threads=3);cx=SingleThreadedExecutor()
    sx.add_node(server);cx.add_node(client);stop=StopMonitor(dwell_s=1.3);gate=HealthGate(source,run)
    stop_event=threading.Event();server_rows=[];nav_rows=[];raw=[];result=[];decisions=[];errors=[];sender,receiver=pair()
    server_state={"active":False,"terminal":False}
    def uid(h):return bytes(h.goal_id.uuid).hex()
    def execute(h):
        start=time.monotonic();server_state["active"]=True
        server_rows.append(dict(kind="accepted",uuid=uid(h),steady_ns=time.monotonic_ns()))
        try:
            while not stop_event.is_set() and time.monotonic()-start<12:
                if h.is_cancel_requested:
                    h.canceled();server_state["terminal"]=True
                    server_rows.append(dict(kind="terminal",status="CANCELED",uuid=uid(h),steady_ns=time.monotonic_ns()))
                    return NavigateToPose.Result()
                if case=="normal" and time.monotonic()-start>=.6:
                    h.succeed();server_state["terminal"]=True
                    server_rows.append(dict(kind="terminal",status="SUCCEEDED",uuid=uid(h),steady_ns=time.monotonic_ns()))
                    return NavigateToPose.Result()
                time.sleep(.01)
            h.abort();server_state["terminal"]=True
            server_rows.append(dict(kind="terminal",status="ABORTED",uuid=uid(h),steady_ns=time.monotonic_ns()))
            return NavigateToPose.Result()
        finally:server_state["active"]=False
    def cancel(h):
        server_rows.append(dict(kind="cancel_request",uuid=uid(h),steady_ns=time.monotonic_ns()))
        return CancelResponse.ACCEPT
    action=ActionServer(server,NavigateToPose,"/arch_fixture/navigate_to_pose",execute_callback=execute,
        goal_callback=lambda _:GoalResponse.ACCEPT,cancel_callback=cancel,callback_group=group)
    pub=server.create_publisher(Odometry,"/arch_fixture/odom",qos_profile_sensor_data)
    def publish_odom():
        t=time.monotonic_ns();m=Odometry();m.header.stamp.sec=t//1_000_000_000;m.header.stamp.nanosec=t%1_000_000_000
        m.header.frame_id="odom";m.child_frame_id="base_footprint";m.pose.pose.orientation.w=1.
        m.twist.twist.linear.x=.1 if server_state["active"] and not server_state["terminal"] else 0.
        pub.publish(m)
    timer=server.create_timer(.05,publish_odom,callback_group=group)
    def odom(m):
        t=time.monotonic_ns();s=m.header.stamp.sec*1_000_000_000+m.header.stamp.nanosec
        v=[m.twist.twist.linear.x,m.twist.twist.linear.y,m.twist.twist.linear.z];w=[m.twist.twist.angular.x,m.twist.twist.angular.y,m.twist.twist.angular.z]
        raw.append(dict(steady_ns=t,sim_ns=s,linear=v,angular=w));stop.observe(s,t/1e9,math.hypot(*v),math.hypot(*w))
    sub=client.create_subscription(Odometry,"/arch_fixture/odom",odom,qos_profile_sensor_data)
    ac=ActionClient(client,NavigateToPose,"/arch_fixture/navigate_to_pose")
    req=dict(schema_version=2,profile=PROFILE,request_id="fixture-"+case,leg="TO_TABLE",destination_id="T03")
    def build(_):g=NavigateToPose.Goal();g.pose.header.frame_id="map";g.pose.pose.orientation.w=1.;return g
    n=NavigationBoundary(ac,build,stop,lambda *_:True,lambda d:result.append(("result",d)),
        lambda d:result.append(("cancel",d)),preflight=lambda:True,arrival_verified=lambda _:True)
    def evidence(kind,body,at,extra):
        row=dict(source_sha=source,run_id=run,request_id=body["request_id"],leg=body["leg"],goal_uuid=body["goal_uuid"],kind=kind,steady_ns=round(at*1e9),**extra)
        nav_rows.append(row)
        if kind=="accepted":need(gate.bind(row,time.monotonic_ns()),"ARCH_FIXTURE_GATE_BIND")
        else:need(gate.event(row,time.monotonic_ns()),"ARCH_FIXTURE_GATE_EVENT")
    n.evidence_hook=evidence
    def spin_server():
        try:sx.spin()
        except Exception as exc:
            if not stop_event.is_set():errors.append(repr(exc))
    thread=threading.Thread(target=spin_server,daemon=True);thread.start()
    last_beat=0;seq=0;inject_ns=None;cancel_ns=None
    try:
        until=time.monotonic()+8.
        while time.monotonic()<until:
            cx.spin_once(timeout_sec=.02)
            if ac.server_is_ready() and len(raw)>=3:break
        else:raise RuntimeError("ARCH_FIXTURE_DISCOVERY")
        n.start(req)
        until=time.monotonic()+10.
        while time.monotonic()<until and n.active is not None:
            cx.spin_once(timeout_sec=.01);n.tick()
            now=time.monotonic_ns()
            if gate.active is None:continue
            elapsed=(now-gate.accepted_ns)/1e9
            if seq and elapsed>=.35 and case!="normal" and inject_ns is None:inject_ns=now
            if now-last_beat>=80_000_000 and not (case=="heartbeat_expired" and inject_ns is not None):
                seq+=1
                ident=gate.active
                if case=="wrong_uuid" and inject_ns is not None:ident=ident|{"goal_uuid":"f"*32}
                faults=["ODOM_FRESHNESS"] if case=="candidate_fault" and inject_ns is not None else []
                h=dict(source_sha=source,run_id=run,identity=ident,health_seq=seq,steady_ns=now,
                    candidate_faults=faults,writer_dropped=0,writer_error=None,registration_status="EXACT_CURRENT",motion_authorization="NONE")
                send(sender,h);gate.observe(json.loads(receiver.recv(8192)),time.monotonic_ns());last_beat=now
            decision=gate.decision(time.monotonic_ns())
            if decision["fault"] is not None and cancel_ns is None:
                # Only the fixture adapter applies this additive stop action.
                # The candidate has no control API and never authorizes motion.
                cancel_ns=time.monotonic_ns();n.abort_pending()
                decisions.append(decision|dict(cancel_requested_ns=cancel_ns))
        need(n.active is None and len(result)==1 and not errors,"ARCH_FIXTURE_COMPLETION")
        need(len(nav_rows)==3 and [x["kind"] for x in nav_rows]==["accepted","terminal","stop_verified"],"ARCH_FIXTURE_NAV_EVENTS")
        accepted,terminal,verified=nav_rows;goal=accepted["goal_uuid"]
        need(all(x["goal_uuid"]==goal for x in nav_rows) and all(x["uuid"]==goal for x in server_rows),"ARCH_FIXTURE_UUID")
        status="SUCCEEDED" if case=="normal" else "CANCELED"
        need(terminal["terminal_status"]==verified["terminal_status"]==status and server_rows[-1]["status"]==status,"ARCH_FIXTURE_TERMINAL")
        proof=zero_dwell(raw,terminal["steady_ns"],verified["steady_ns"])
        if case=="normal":need(result[0][0]=="result" and result[0][1]["result"]=="SUCCEEDED" and cancel_ns is None and not n.locked,"ARCH_FIXTURE_NORMAL")
        else:
            expected={"heartbeat_expired":"ARCH_HEALTH_HEARTBEAT_EXPIRED","candidate_fault":"ARCH_HEALTH_CANDIDATE_FAULT:ODOM_FRESHNESS","wrong_uuid":"ARCH_HEALTH_ID_MISMATCH"}[case]
            need(inject_ns is not None and cancel_ns>=inject_ns and gate.fault["reason"]==expected and n.locked and n.last_receipt is None,"ARCH_FIXTURE_FAULT")
            need([x["kind"] for x in server_rows].count("cancel_request")==1 and result[0][0]=="cancel" and result[0][1]["status"]=="ACK" and result[0][1]["stop_verified"] is True,"ARCH_FIXTURE_CANCEL_ACK")
        need(client.count_publishers("/cmd_vel")==0 and client.count_publishers("/cmd_vel_nav")==0 and client.count_publishers("/cmd_vel_smoothed")==0,"ARCH_FIXTURE_VELOCITY_TOPIC")
        report=dict(source_sha=source,run_id=run,case=case,scope="ACTUAL_DDS_ACTION_FIXTURE_NOT_GAZEBO_OR_ROBOT",
            goal_uuid=goal,terminal=status,raw_stop=proof,gate_fault=gate.fault,injected_ns=inject_ns,cancel_requested_ns=cancel_ns,
            server_events=server_rows,nav_events=nav_rows,result=result,velocity_publishers=0,motion_authorization="NONE",
            verdict="ARCH_HEALTH_ACTUAL_ACTION_CASE_PASS")
        (out/"result.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n");print(json.dumps(report))
    finally:
        (out/"raw_odom.jsonl").write_text("".join(json.dumps(r)+"\n" for r in raw))
        (out/"events.json").write_text(json.dumps(dict(server=server_rows,nav=nav_rows,result=result,decisions=decisions,errors=errors),indent=2)+"\n")
        stop_event.set();sx.shutdown(timeout_sec=5.);thread.join(5.)
        cx.shutdown();action.destroy();ac.destroy();server.destroy_node();client.destroy_node();sender.close();receiver.close();rclpy.shutdown()
if __name__=="__main__":main(sys.argv[1],sys.argv[2])
