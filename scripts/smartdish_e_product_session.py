"""E actual single restaurant CI session; A startup/physics, C actual node with explicit
CI-only predictor double, D real FSM/Tk UI. No real checkpoint in CI; not Owner runner.
"""
import argparse,faulthandler,hashlib,json,math,os,signal,subprocess,sys,threading,time
from collections import OrderedDict,deque
from pathlib import Path
from smartdish_a04_clearance import save,sha,require
from smartdish_a04_motion import gate_paths,Witness # optional E diagnostic close regression reviewed
from smartdish_a04_no_goal import run,endpoints
from smartdish_e_product_boundary import OwnerMailbox,accepted_hook,verify_ready
from smartdish_e_product_odom import RawOdomTrace,audit,ns
from smartdish_e_product_pose_diagnostics import first_fault
from smartdish_e_product_mode import off_ci,OFF_MODEL,no_ai_session

MODEL="CI_DOUBLE_PRODUCT_E"
# A04 actual qualified configuration; wall-time budget, not a relaxed physical gate.
NAV_WALL_TIMEOUT_S=240
GOAL_READY_WAIT_S=5.
def require_ci():
    require(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true" and
            os.environ.get("GZ_PARTITION","").startswith("smartdish_a04_e_") and not os.environ.get("WSL_DISTRO_NAME"),"E_CI_ONLY")

class ThreadNode:
    """Separate D/C/capture owning executors; no concurrent spin of A node."""
    def __init__(self,node,mailbox=None):
        from rclpy.executors import SingleThreadedExecutor
        self.node=node;self.mailbox=mailbox;self.executor=SingleThreadedExecutor();self.executor.add_node(node)
        self.end=threading.Event();self.error=None
        self.thread=threading.Thread(target=self.work,daemon=True)
        self.started=False
    def start(self):
        require(not self.started,"E_EXECUTOR_STARTED_TWICE")
        self.thread.start();self.started=True
    def work(self):
        try:
            while not self.end.is_set():
                if self.mailbox:self.mailbox.drain()
                self.executor.spin_once(timeout_sec=.02)
        except BaseException as exc:self.error=repr(exc)
    def close(self):
        self.end.set()
        if self.started:self.thread.join(5)
        require(not self.thread.is_alive(),"E_EXECUTOR_NOT_JOINED")
        self.executor.remove_node(self.node);self.executor.shutdown(timeout_sec=2);self.node.destroy_node()

def make_ci_c(out):
    require_ci()
    from rclpy.parameter import Parameter
    from smartdish_ai.product_stability_inference_node import ProductStabilityInferenceNode
    class ObservedC(ProductStabilityInferenceNode):
        def __init__(self):
            self.raw=OrderedDict()
            def load(path,**kwargs):
                require(str(path)=="/CI_DOUBLE_NOT_A_CHECKPOINT","CI_DOUBLE_PATH")
                return self.predict,MODEL
            super().__init__(parameter_overrides=[Parameter("owner_gazebo_integration",value=True),
                 Parameter("model_path",value="/CI_DOUBLE_NOT_A_CHECKPOINT")],predictor_loader=load)
        def _image(self,msg):
            stamp=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec
            if stamp not in self.raw:
                self.raw[stamp]=(bytes(msg.data),dict(image_stamp_ns=stamp,frame_id=msg.header.frame_id,
                    width=msg.width,height=msg.height,encoding=msg.encoding,step=msg.step,is_bigendian=msg.is_bigendian))
                while len(self.raw)>16:self.raw.popitem(last=False)
            super()._image(msg)
        def predict(self,rgb,w,h):
            req=self.core.pending["request"];raw,meta=self.raw[req["image_stamp_ns"]]
            require(w==640 and h==480 and hashlib.sha256(rgb).hexdigest()==req["rgb_sha256"],"C_PREDICTOR_RGB_MISMATCH")
            (out/"c_input.rgb").open("xb").write(rgb)
            (out/"c_input_ros_bytes.bin").open("xb").write(raw)
            save(out/"c_predictor_receipt.json",dict(scope="CI_DOUBLE_NOT_ACTUAL_MODEL",model_version=MODEL,
                private_model_loaded=False,invocation_count=1,request=req,raw_metadata=meta,
                rgb_sha256=sha(out/"c_input.rgb"),raw_sha256=sha(out/"c_input_ros_bytes.bin"),steady_s=time.monotonic()))
            return "STABLE",.75
    return ObservedC()

def review_waits(trace_root,d_events,request_id):
    """Independent received callback continuous wait between actual D state and request."""
    data=[json.loads(x) for x in (trace_root/"odom_full.jsonl").open()]
    out=[]
    for state,op,seconds in (("WAIT_LOADING","LOAD",10),("WAIT_UNLOADING","UNLOAD",5)):
        starts=[r for r in d_events if r["topic"]=="/collection/status" and r["body"].get("state")==state and r["body"].get("request_id")==request_id]
        ends=[r for r in d_events if r["topic"]=="/collection/dish_transfer_request" and r["body"].get("operation")==op and r["body"].get("request_id")==request_id]
        require(starts and len(ends)==1,"WAIT_EVENT_COUNT_"+op)
        a,b=starts[0]["steady_ns"],ends[0]["steady_ns"]
        require(b-a>=seconds*10**9 and all(a<=r["steady_ns"]<=b for r in starts),"WAIT_TOO_SHORT_"+op)
        states=[r["body"]["state"] for r in d_events if r["topic"]=="/collection/status" and r["body"].get("request_id")==request_id and a<=r["steady_ns"]<=b]
        require(states[-1]==("LOADING" if op=="LOAD" else "UNLOADING") and set(states[:-1])=={state},"WAIT_STATE_ORDER_"+op)
        rows=[r for r in data if not r["duplicate"] and a-300_000_000<=r["steady_ns"]<=b]
        require(rows and rows[0]["steady_ns"]<=a and b-rows[-1]["steady_ns"]<=300_000_000 and
                all(0<y["steady_ns"]-x["steady_ns"]<=300_000_000 for x,y in zip(rows,rows[1:])) and
                all(math.hypot(*r["linear"])<=.01 and math.hypot(*r["angular"])<=.02 for r in rows),"WAIT_RAW_STOP_"+op)
        out.append(dict(operation=op,wait_s=(b-a)/1e9,request=ends[0]["body"],steady_ns=b,samples=len(rows)))
    return out

def session(node,out,phys,g,sources,buffer,state,clock,e,scene,static,target,spin,wait,*,owner=None,ci_fixture=None,ai_off=False):
    if ai_off and owner is None:off_ci(os.environ,container=Path('/.dockerenv').is_file(),fixture=ci_fixture is not None)
    from smartdish_e_product_owner_scope import require_owner,MODEL_VERSION,MODEL_SHA,MODEL_SCOPE,model_receipt,fixture_receipt,FIXTURE_SCOPE,FIXTURE_VERSION,CI_FIXTURE_SCOPE,require_ci_fixture,ci_fixture_receipt
    require(not (owner is not None and ci_fixture is not None),"E_MODEL_SCOPE_CONFLICT")
    if owner is None:require_ci()
    else:
        require_owner(owner["pin"],owner["run_id"])
        from smartdish_e_product_owner_scope import off_mode
        require(off_mode() is ai_off and owner.get("off",False) is ai_off and not (ai_off and owner.get("fixture")),"E_OWNER_MODE_MISMATCH")
    if ci_fixture is not None:require_ci_fixture(e["source_sha"],str(e["run_id"]))
    from smartdish_e_product_timing_policy import policy
    timing=policy(owner_verified=owner is not None)
    e["execution_timing_policy"]=timing.receipt()
    # Owner identity is not AI admission. OFF never selects an external C process.
    external=None if ai_off else (owner if owner is not None else ci_fixture)
    fixture=ci_fixture is not None or (owner is not None and owner.get("fixture") is True)
    if fixture:
        fixture_sha=os.environ["SMARTDISH_E_FIXTURE_SHA"]
        valid_model=lambda d:(ci_fixture_receipt if ci_fixture is not None else fixture_receipt)(d,fixture_sha)
    elif owner is not None:valid_model=model_receipt
    if owner is None and os.environ.get("SMARTDISH_E_COLD_SLOT"):
        slot=os.environ["SMARTDISH_E_COLD_SLOT"];require(slot in ("1","2","3"),"E_BAD_COLD_SLOT");e["cold_slot"]=slot
    e["pose_window_policy"]="BOUNDED_ORDERED_ORIGINALS_V1"
    gate_paths(e)
    # Only the validated A candidate map (original remains untouched) may be used.
    require(e["map_sha256"]=="b73920d77e7e40577958b672dbf6a6fcc5e3bb1bcaeb4b018663bc5d101ef87a" and
            e["localization_map_sha256"]=="67b40b1cbdb2eba004c8374676bb3f9cfb255d88b9be3809cd5c5f2cb8f7fc21","E_A_MAP_PIN_DRIFT")
    from smartdish_robot.product_runtime import ProductRuntime
    from smartdish_robot.product_capture_node import TrayCaptureNode
    from smartdish_service.product_recovery_transport import make_recovery_node
    from smartdish_service.product_admission import product_ai_on_authorized
    from rclpy.parameter import Parameter
    from lifecycle_msgs.srv import GetState
    from std_srvs.srv import Empty
    from rclpy.clock import Clock,ClockType
    from std_msgs.msg import String
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    require(not product_ai_on_authorized(True),"GENERAL_PRODUCT_DENY_DRIFT")
    trace=RawOdomTrace(out/"raw_stop",e["source_sha"],e["run_id"])
    if getattr(phys,"odom_ingress",None) is not None:phys.sync_odom()
    phys.odom_witness=trace.odom
    # Conservative +0.3s margin so independent first postterminal sample spans >=1s.
    phys.stop.dwell=1.3
    m=e["moving"]={"legs":[],"accepted":[],"transfers":[],"nav_quiescent":False,"scope":"ACTUAL_E_CI_SYNTHETIC_MODEL" if ci_fixture is not None else "ACTUAL_E_CI_DOUBLE" if owner is None else "ACTUAL_E_WSL2_SYNTHETIC_MODEL" if fixture else "ACTUAL_E_OWNER_PRIVATE_MODEL"}
    e["model_scope"]=CI_FIXTURE_SCOPE if ci_fixture is not None else "CI_DOUBLE_NOT_ACTUAL_MODEL" if owner is None else FIXTURE_SCOPE if fixture else MODEL_SCOPE
    e["ai_enabled"]=not ai_off
    if ai_off:
        m["scope"]="ACTUAL_E_OWNER_AI_OFF" if owner is not None else "ACTUAL_E_CI_PRODUCT_AI_OFF";e["model_scope"]=OFF_MODEL
        if owner is not None:e["owner_acceptance"]="OFF_REVIEW_REQUIRED";e["test4_opened"]=False
    e["private_model_loaded"]=False;e["synthetic_model_loaded"]=False;e["model_performance_pass"]=False
    if fixture:e["owner_acceptance"]="NOT_APPLICABLE_CI_SYNTHETIC" if ci_fixture is not None else "NOT_APPLICABLE_SYNTHETIC";e["test4_opened"]=False
    mvp=state.get("_mvp_phase")
    dds_boundary=None
    if owner is not None and ai_off and (e.get("mvp_i3_route_admission",{}).get("i5_server_probe",{}).get("collision_detector")=="bullet" or e.get("mvp_i3_route_admission",{}).get("dds_stop_reliable") is True):
        from smartdish_mvp_i5_dds_boundary import ProductDDSBoundary
        dds_boundary=ProductDDSBoundary(node,phys.odom_ingress,out,e["source_sha"],e["run_id"])
    d_events=[];dds=[];workers=[];mailbox=OwnerMailbox();runtime=None;witness=None;ui=None;ui_log=None;c_proc=None;c_log=None;c=None;cap=None
    def phase(name,initializing=True):
        row=dict(stage=name,initializing=initializing,steady_s=time.monotonic())
        with (out/"startup_phases.jsonl").open("a") as f:f.write(json.dumps(row)+"\n")
        tmp=out/"startup_phase.tmp";tmp.write_text(json.dumps(row));os.replace(tmp,out/"startup_phase.json")
        print("E_STARTUP_PHASE="+name,flush=True)
    phase("CM_CLIENTS_BEGIN")
    stacks=(out/"startup_stacks.log").open("w")
    faulthandler.dump_traceback_later(15,repeat=True,file=stacks)
    from smartdish_e_product_cm_lease import CmLease,MAX_AGE
    import rclpy
    def cm_write(row):
        with (out/"cm_lifecycle_trace.jsonl").open("a") as f:f.write(json.dumps(row,allow_nan=False)+"\n")
    cm_lease=CmLease(cm_write)
    # Own the read-only lifecycle client on its own node/executor. The A node
    # remains single-owner and never spins concurrently.
    cm_node=rclpy.create_node("smartdish_e_cm_lifecycle_witness")
    cm_worker=ThreadNode(cm_node);workers.append(cm_worker)
    cm=cm_node.create_client(GetState,"/collision_monitor/get_state")
    pending={"future":None,"seq":None}
    amcl_update=node.create_client(Empty,"/request_nomotion_update")
    update={"future":None,"last_request":-1.,"last_response":None,"error":None}
    diagnostic={"last":-1.}
    loop_timing=deque(maxlen=256)
    loop_current={}
    def timed(stage,call):
        start=time.monotonic_ns();cpu=time.thread_time_ns()
        loop_current.update(stage=stage,start_ns=start)
        try:return call()
        finally:
            loop_timing.append(dict(stage=stage,start_ns=start,end_ns=time.monotonic_ns(),thread_cpu_ns=time.thread_time_ns()-cpu))
            loop_current.clear()
    steady_clock=Clock(clock_type=ClockType.STEADY_TIME)
    def report_ready(now):
        if runtime is None or now-diagnostic["last"]<.5:return
        diagnostic["last"]=now
        def age(t):return None if t is None else now-t
        row=dict(steady_s=now,odom_age_s=age(runtime.odom_at),scan_age_s=age(runtime.scan_at),amcl_age_s=age(runtime.amcl_at),amcl=runtime.amcl,
            stop=phys.stop.verified(now),stop_start=phys.stop.start,stop_last_at=phys.stop.last_at,clock_samples=len(clock),clock_fault=runtime.clock_fault,
            callback_error=phys.callback_error,**cm_lease.snapshot(),cmd_vel=endpoints(node,"/cmd_vel"),clock=endpoints(node,"/clock"),
            amcl_publishers=endpoints(node,"/amcl_pose"),nomotion_service_ready=amcl_update.service_is_ready(),nomotion_last_request=update["last_request"],nomotion_last_response=update["last_response"],nomotion_error=update["error"],
            action_ready=runtime.nav.client.server_is_ready(),witness_ready=witness is not None and witness.raw.get("waffle_pi") is not None,preflight=runtime.preflight())
        with (out/"runtime_ready.jsonl").open("a") as f:f.write(json.dumps(row)+"\n")
    def refresh_amcl():
        now=time.monotonic()
        f=update["future"]
        if f is not None and f.done():
            try:f.result();update["last_response"]=now
            except Exception as exc:update["error"]=repr(exc)
            update["future"]=None
        # Actual AMCL must produce a new pose; service response is not a pose.
        if runtime is not None and phys.stop.verified(now) and (runtime.amcl_at is None or now-runtime.amcl_at>.7) and now-update["last_request"]>=.8 and update["future"] is None and amcl_update.service_is_ready():
            update["future"]=amcl_update.call_async(Empty.Request());update["last_request"]=now
        report_ready(now)
    def check_cm():
        f=pending["future"]
        if f is not None and f.done():
            try:state_id=int(f.result().current_state.id)
            except Exception as exc:cm_lease.response(pending["seq"],None,repr(exc))
            else:cm_lease.response(pending["seq"],state_id)
            pending.update(future=None,seq=None)
        if pending["future"] is None and cm.service_is_ready():
            seq=cm_lease.request()
            try:pending.update(future=cm.call_async(GetState.Request()),seq=seq)
            except Exception as exc:cm_lease.response(seq,None,repr(exc))
    cm_node.create_timer(.4,check_cm,clock=Clock(clock_type=ClockType.STEADY_TIME))
    refresh_timer=node.create_timer(.2,refresh_amcl,clock=steady_clock)
    def cm_active():
        return cm_worker.error is None and cm_lease.snapshot()["cm_active"]
    def graph_snapshot():
        row=cm_lease.snapshot()
        row["cm_active"]=row["cm_active"] and cm_worker.error is None
        return dict(**row,cmd_vel=endpoints(node,"/cmd_vel"),cmd_vel_smoothed=endpoints(node,"/cmd_vel_smoothed"),clock=endpoints(node,"/clock"))
    def graph_ok(g):
        return g["cm_active"] and [p["name"] for p in g["cmd_vel"]]==["collision_monitor"] and [p["name"] for p in g["cmd_vel_smoothed"]]==["velocity_smoother"] and len(g["clock"])==1
    def graph():
        return graph_ok(graph_snapshot())
    def motion_gate(reason):
        if "_odom_consumer" in state:
            phys.sync_odom()
            require(not phys.callback_error,"E_SHARED_ODOM_FAULT:"+str(phys.callback_error))
            state["_odom_consumer"].check_runtime(runtime,phys.stop)
        g=graph_snapshot()
        if runtime is not None:runtime.sync_scan()
        now=time.monotonic()
        scan_age=now-state["times"].get("scan",0);odom_age=now-state["times"].get("odom",0)
        if not (graph_ok(g) and scan_age<=.8 and odom_age<=.3):
            first_fault(out,reason,dict(source_sha=e["source_sha"],run_id=e["run_id"],scope=m["scope"],accepted=m["accepted"],legs=m["legs"],
                graph=g,graph_ok=graph_ok(g),scan_age_s=scan_age,odom_age_s=odom_age,scan_limit_s=.8,odom_limit_s=.3,
                sensor_receive_times=dict(state["times"]),runtime_scan_at=runtime.scan_at,runtime_odom_at=runtime.odom_at,
                clock_ns=clock[-1] if clock else None,phase=witness.phase if witness is not None else None,
                recent_executor_timing=list(loop_timing),current_executor_stage=dict(loop_current)))
            raise RuntimeError(reason)
        # Original verified observation. Reuse for additive diagnostic only;
        # no second graph query or fabricated later receipt.
        return dict(graph=g,graph_ok=True,scan_age_s=scan_age,odom_age_s=odom_age,observed_ns=round(now*1e9))
    arch_shadow=None
    negative_case=os.environ.get("SMARTDISH_E_ARCH_NEGATIVE_L2")
    preaccept=os.environ.get("SMARTDISH_E_ARCH_PREACCEPT_L2")=="1"
    cm_negative=os.environ.get("SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE")=="1"
    cm_probe=None
    physical_negative=os.environ.get("SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE")
    dish_probe=None
    if physical_negative is not None:
        from smartdish_e_arch_dish_negative_probe import admit
        require(physical_negative=="dish_offset" and admit() and owner is None and ci_fixture is not None and not preaccept and negative_case is None and not cm_negative
            and os.environ.get("SMARTDISH_E_ARCH_LIVE_SHADOW")=="1" and os.environ.get("SMARTDISH_E_ARCH_SAFETY_SHADOW")=="1","ARCH_PHYSICAL_NEGATIVE_SCOPE")
    if cm_negative:require(preaccept,"ARCH_CM_NEGATIVE_PREACCEPT_REQUIRED")
    if preaccept:
        require(negative_case is None and owner is None and ci_fixture is not None
            and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true" and Path("/.dockerenv").is_file()
            and not os.environ.get("WSL_DISTRO_NAME") and os.environ.get("ROS_DOMAIN_ID")==("196" if cm_negative else "195")
            and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
            and os.environ.get("SMARTDISH_E_ARCH_LIVE_SHADOW")=="1" and os.environ.get("SMARTDISH_E_ARCH_SAFETY_SHADOW")=="1",
            "ARCH_PREACCEPT_L2_CI_SCOPE")
    if negative_case is not None:
        require(negative_case=="child_loss" and owner is None and ci_fixture is not None
            and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true" and Path("/.dockerenv").is_file()
            and not os.environ.get("WSL_DISTRO_NAME") and os.environ.get("ROS_DOMAIN_ID")=="194"
            and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
            and os.environ.get("SMARTDISH_E_ARCH_LIVE_SHADOW")=="1" and os.environ.get("SMARTDISH_E_ARCH_SAFETY_SHADOW")=="1",
            "ARCH_ADDITIVE_NEGATIVE_CI_SCOPE")
    try:
        if physical_negative is not None:
            from smartdish_e_arch_dish_negative_probe import DishNegativeProbe
            dish_probe=DishNegativeProbe(out)
        if cm_negative:
            from lifecycle_msgs.srv import ChangeState
            from lifecycle_msgs.msg import Transition
            from smartdish_e_arch_presend_cm_probe import PreSendCmProbe
            change=cm_node.create_client(ChangeState,"/collision_monitor/change_state")
            def deactivate_cm():
                require(change.service_is_ready(),"ARCH_CM_NEGATIVE_SERVICE_NOT_READY")
                req=ChangeState.Request();req.transition.id=Transition.TRANSITION_DEACTIVATE
                return change.call_async(req)
            cm_probe=PreSendCmProbe(deactivate_cm,lambda row:save(out/"presend_cm_negative.json",row))
        owner_observation=None
        if owner is not None:
            from smartdish_e_arch_owner_observation import require_observation
            owner_observation=require_observation(e["source_sha"],str(e["run_id"]),preaccept=preaccept)
            require(negative_case is None and physical_negative is None and not cm_negative,"ARCH_OWNER_NEGATIVE_SCOPE")
        if os.environ.get("SMARTDISH_E_ARCH_LIVE_SHADOW")=="1":
            require(owner_observation is not None or (owner is None and (ci_fixture is not None or ai_off)),"ARCH_SHADOW_CI_SCOPE")
            from smartdish_e_arch_session_shadow import SessionShadow
            arch_shadow=SessionShadow(out/"architecture_shadow",e["source_sha"],str(e["run_id"]),sources,
                geometry=g,safety=os.environ.get("SMARTDISH_E_ARCH_SAFETY_SHADOW")=="1",negative_case=negative_case,preaccept=preaccept,ai_enabled=not ai_off,owner_observation=owner_observation)
            arch_shadow.start()
        phase("D_NODE_BEGIN")
        d=make_recovery_node(owner_ai_requested=not ai_off,nav_timeout_s=timing.nav_wall_s,owner_wsl2_timing=owner is not None,require_ui_threshold_receipt=(not ai_off and (owner is None or fixture)),threshold_audit_dir=out if not ai_off and (owner is None or fixture) else None)
        if ai_off:require(d.logic.model_version is None,"E_OFF_D_MODEL_ADMISSION")
        elif fixture:d.logic.model_version=FIXTURE_VERSION # explicit test-only identity, not product admission
        elif owner is None:d.logic.model_version=MODEL # CI-only explicit separate identity; no product admission mutation.
        else:require(d.logic.model_version==MODEL_VERSION,"E_OWNER_D_MODEL_ADMISSION")
        old_emit=d.logic.emit
        def emit(topic,**kw):
            old_emit(topic,**kw)
            full,body=d.logic.events[-1]
            row=dict(topic=full,body=body,steady_ns=time.monotonic_ns())
            d_events.append(row)
            with (out/"d_events.jsonl").open("a") as f:f.write(json.dumps(row)+"\n")
        d.logic.emit=emit
        if not ai_off:phase("C_NODE_BEGIN")
        if not ai_off and external is None:
            c=make_ci_c(out);require(c.core.predictor is not None and c.core.model_version==MODEL,"C_DOUBLE_NOT_READY")
        phase("A_RUNTIME_BEGIN")
        tf_check=state.get("_tf_check",lambda:None)
        def goal_gate():
            tf_check()
            if "_odom_consumer" in state:
                phys.sync_odom()
                if phys.callback_error:return False
                state["_odom_consumer"].check_runtime(runtime,phys.stop)
            if runtime is not None:runtime.sync_scan()
            old=(graph() and cm_lease.send_ready() and time.monotonic()-state["times"].get("odom",0)<=.3 and
                    time.monotonic()-state["times"].get("scan",0)<=.8)
            if not old or not preaccept:return old
            p=arch_shadow.preaccept;req=runtime.deferred_goal.request
            if req is not None:
                ids=list(runtime.transfer.loaded_ids) if req["leg"]=="TO_RETURN" else []
                if not p.begin(req,ids):return False
            decision=p.poll()
            if cm_probe is not None:
                return cm_probe.tick(decision,dict(nav_active=runtime.nav.active is not None,
                    goal_count=e["navigate_to_pose_goals_sent"],stationary=phys.stop.verified(time.monotonic())),graph_snapshot())
            return decision["ready_shadow"]
        def authorize(req):
            tf_check()
            def check():
                logic=d.logic
                return (logic.request_id==req["request_id"] and logic.state==req["leg"] and
                        logic.goal_uuid is None and logic.deadline is not None and logic.clock()<logic.deadline)
            return mailbox.call(check) is True
        runtime=ProductRuntime(node,target,scene,static,out/"product_receipts",e["source_sha"],
            accepted_hook=lambda rid,leg,uid:accepted_hook(mailbox,d,rid,leg,uid),
            cm_active=cm_active,physical=phys,shared_clock=clock,
            goal_ready_wait_s=GOAL_READY_WAIT_S,goal_gate=goal_gate,goal_authorize=authorize,scan_input=state.get("_scan_sync"),camera_phase=state.get("_qw08_phase"),camera_readiness=mvp.ready if mvp is not None else None,shared_odom="_odom_consumer" in state)
        if "_odom_consumer" in state:state["_odom_consumer"].bind(runtime.on_odom)
        e["goal_ready_wait_s"]=GOAL_READY_WAIT_S
        if preaccept:runtime.nav.before_send=lambda req:arch_shadow.preaccept.dispatch(req,list(runtime.transfer.loaded_ids) if req["leg"]=="TO_RETURN" else [])
        runtime.nav.timeout=float(timing.nav_wall_s)
        runtime.nav.wait_arrival_within_stop_deadline=True
        e["nav_wall_timeout_s"]={"A":runtime.nav.timeout,"D":d.logic.nav_timeout_s}
        require(runtime.nav.timeout==d.logic.nav_timeout_s,"E_NAV_DEADLINE_DRIFT")
        runtime.nav.evidence_hook=trace.nav
        if mvp is not None:
            def authorize_capture(req):
                def check():
                    logic=d.logic
                    if (logic.state!="CAPTURING" or not logic.ai_enabled or logic.deadline is None or
                        not all(getattr(logic,k)==req[k] for k in ("request_id","stack_id","transfer_id","capture_id")) or
                        logic.load_stamp!=req["min_sim_stamp_ns"] or
                        not any(x["topic"]=="/collection/capture_request" and x["body"]==req for x in d_events)):
                        return 0.
                    return max(0.,logic.deadline-logic.clock())
                return mailbox.call(check)
            mvp.bind(runtime,authorize_capture)
        elif not ai_off:
            phase("CAPTURE_NODE_BEGIN")
            cap=TrayCaptureNode(parameter_overrides=[Parameter("enabled",value=True),Parameter("evidence_dir",value=str(runtime.root.resolve()))])
        phase("WITNESS_BEGIN")
        from smartdish_e_product_pose_diagnostics import PoseDiagnostics
        compact_qa=e.get("mvp_ecm_screen",{}).get("compact_qa",False)
        pose_diag=PoseDiagnostics(out,dict(source_sha=e["source_sha"],run_id=e["run_id"],scope=m["scope"]),compact_waits=compact_qa)
        from smartdish_mvp_off_acceptance_profile import PROFILE as FORMAL_PROFILE
        fresh_bracket=(e.get("mvp_off_acceptance_profile")==FORMAL_PROFILE or
                       (e.get("mvp_owner_execution_profile")=="MVP_LIGHT_INTEGRATED" and
                        e.get("mvp_ecm_screen",{}).get("scope")=="OWNER_WSL2_GUI_ECM_OFF_NATIVE_RTF_DIAGNOSTIC_ONLY"))
        e["mvp_fresh_bracket_policy"]=bool(fresh_bracket)
        contact_projection=None
        if e.get("mvp_i3_route_admission",{}).get("p01_contact_native") is True:
            require(owner is not None and ai_off and arch_shadow is not None and not compact_qa,"P01_WITNESS_SCOPE")
            from smartdish_e_arch_contact_projection import WitnessProjection
            from smartdish_e_arch_contact_admission import verify,LIBRARY
            repo=Path(__file__).resolve().parents[1]
            pinned=verify(out.parent,e["source_sha"],e["run_id"],repo,owner=True)
            contact_projection=WitnessProjection(out.parent/"contact_projection"/LIBRARY,pinned["library_sha256"])
        witness=Witness(node,out,phys,g,sources,buffer,state,clock,diagnostics=pose_diag,owner=owner,compact_contact=compact_qa,fresh_bracket=fresh_bracket,contact_projection=contact_projection,pose_rejoin=e.get("mvp_off_acceptance_profile")==FORMAL_PROFILE)
        phase("DDS_OBSERVER_BEGIN")
        qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
        def recv(key,msg):
            row=dict(topic=key,body=json.loads(msg.data),steady_ns=time.monotonic_ns())
            dds.append(row)
            with (out/"collection_dds.jsonl").open("a") as f:f.write(json.dumps(row)+"\n")
        for key in ("request","status","nav_goal","nav_result","dish_transfer_request","dish_transfer_result",
                    "capture_request","capture_result","ai_check_request","stability","staff_confirm","nav_cancel_request","nav_cancel_result"):
            node.create_subscription(String,"/collection/"+key,lambda msg,k=key:recv(k,msg),qos)
        # Construct every node, subscription and executor before spinning any worker.
        phase("EXECUTOR_CONSTRUCT_BEGIN")
        for child,mb in ((d,mailbox),(c,None),(cap,None)):
            if child is not None:workers.append(ThreadNode(child,mb))
        if not ai_off and external is not None:
            phase("CI_SYNTHETIC_C_PROCESS_BEGIN" if ci_fixture is not None else "OWNER_C_PROCESS_BEGIN")
            c_log=(out/"owner_c.log").open("w")
            env=os.environ.copy()
            site=Path(env["SMARTDISH_E_C_SITE_PACKAGES"]).resolve()
            require(site.is_dir(),"E_OWNER_C_SITE_MISSING")
            env["PYTHONPATH"]=str(site)+(":"+env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            c_proc=subprocess.Popen([sys.executable,"-u",str(Path(__file__).with_name("smartdish_e_product_owner_c.py")),
                "--out",str(out),"--checkpoint",external["checkpoint"],"--pin",e["source_sha"],"--run-id",str(e["run_id"])]+
                (["--ci-fixture"] if ci_fixture is not None else []),env=env,stdout=c_log,stderr=subprocess.STDOUT)
            until=time.monotonic()+30
            while not (out/"owner_c_loaded.json").exists() and time.monotonic()<until:
                require(c_proc.poll() is None,"E_OWNER_C_EXIT_BEFORE_READY")
                spin()
            require((out/"owner_c_loaded.json").is_file() and valid_model(json.loads((out/"owner_c_loaded.json").read_text())),"E_OWNER_C_NOT_READY")
            e["private_model_loaded"]=not fixture;e["synthetic_model_loaded"]=fixture
        if ai_off:require(external is None and c is None and c_proc is None and cap is None and c_log is None,"E_OFF_CHILD_CREATED_AT_STARTUP")
        phase("EXECUTOR_START_BEGIN")
        for worker in workers:worker.start()
        phase("INIT_COMPLETE",False)
        if dds_boundary is not None:dds_boundary.capture("INIT_COMPLETE")
        faulthandler.cancel_dump_traceback_later();stacks.close()
        wait(lambda:runtime.preflight() and runtime.nav.client.server_is_ready() and graph() and witness.raw.get("waffle_pi") is not None,30,"E_RUNTIME_READY")
        from smartdish_e_arch_startup_data import enabled
        if enabled():
            require(arch_shadow is not None and arch_shadow.nominal_transition
                    and negative_case is None and not preaccept and physical_negative is None and not cm_negative,"ARCH_STARTUP_DATA_SCOPE")
            if owner is None:
                require(os.environ.get("SMARTDISH_E_ARCH_CONTACT_NATIVE")=="1"
                    and os.environ.get("ROS_DOMAIN_ID") in ("198","199"),"ARCH_STARTUP_DATA_SCOPE")
            else:
                from smartdish_e_perf_owner_admission import require_candidate
                require_candidate(owner,product=True)
            # Additional bounded evidence prerequisite; A guard and stop remain independent.
            wait(lambda:runtime.preflight() and graph() and phys.stop.verified(time.monotonic()) and arch_shadow.startup_ready(),
                 15,"ARCH_OBSERVER_ACTUAL_DATA")
        if "bridge_partition" in e.get("mvp_i3_route_admission",{}):
            from smartdish_mvp_bridge_split import snapshot as bridge_snapshot
            bridge_snapshot(node,out,e)
        if dds_boundary is not None:dds_boundary.capture("PRE_ARM_AFTER_STARTUP_READY")
        ready=runtime.arm_verified()
        stack=verify_ready(ready,runtime.root/"startup/ready.json",scene,e["source_sha"])
        wait(lambda:runtime.preflight() and graph(),10,"E_AFTER_READY_FRESH")
        require(mailbox.call(d.arm_verified,stack,(0.,0.)) is True,"D_ARM_FAILED")
        e["ready"]=ready;e["motion_authorized"]=True
        original_start=runtime.nav.start;original_result=runtime.nav.result
        def start(req):
            motion_gate("E_BEFORE_GOAL_SENSOR_STALE")
            require(cm_lease.send_ready(),"E_BEFORE_GOAL_CM_MARGIN")
            ids=list(runtime.transfer.loaded_ids) if req["leg"]=="TO_RETURN" else None
            row=dict(mission="e-product",request_id=req["request_id"],leg=req["leg"],destination_id=req["destination_id"],
                loaded_entity_ids=ids,status="STARTED",start_sim_ns=clock[-1])
            # Record a moving phase only after the real ActionClient send call succeeds.
            original_start(req)
            if preaccept:arch_shadow.preaccept.sent()
            e["navigate_to_pose_goals_sent"]+=1
            m["legs"].append(row);pose_diag.identity.update(request_id=req["request_id"],leg=req["leg"],goal_uuid=None);witness.begin("e-product_"+req["leg"],ids)
        def nav_event(kind,body,at,extra):
            trace.nav(kind,body,at,extra)
            if arch_shadow is not None:
                arch_shadow.nav_event(kind,body,at,extra,m["legs"][-1].get("loaded_entity_ids"))
            if kind=="accepted":
                m["accepted"].append(dict(body,steady_s=at));pose_diag.identity["goal_uuid"]=body["goal_uuid"]
            if kind=="terminal":m["legs"][-1]["terminal_steady_s"]=at
            if kind=="stop_verified":
                m["legs"][-1]["post_terminal_stop_dwell_s"]=phys.stop.last_at-max(phys.stop.start,m["legs"][-1]["terminal_steady_s"])
        def result(body):
            row=m["legs"][-1];motion=runtime.motion
            row.update(body,status=body["result"],end_sim_ns=clock[-1],
                odom_displacement_m=motion["max_m"],odom_samples=runtime.odom_n-motion["odom_n"],
                scan_samples=runtime.scan_n-motion["scan_n"],
                amcl_error_m=math.dist(runtime.amcl,(target[row["destination_id"]]["x"],target[row["destination_id"]]["y"])))
            witness.end()
            # Publish exact real terminal failure to D as well; never swallow it
            # in the observation wrapper and leave D waiting for a nonexistent goal.
            original_result(body)
        runtime.nav.start=start;runtime.nav.result=result;runtime.nav.evidence_hook=nav_event
        ui_log=(out/"ui.log").open("w")
        ui_file="smartdish_e_product_ui_ci.py" if owner is None else "smartdish_e_product_owner_ui.py"
        ui=subprocess.Popen([sys.executable,"-u",str(Path(__file__).with_name(ui_file)),str(out)]+(["--ai-off"] if ai_off else []),stdout=ui_log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+timing.mission_wall_s
        while time.monotonic()<deadline:
            require(all(w.error is None for w in workers),"E_CHILD_EXECUTOR_ERROR:"+str([w.error for w in workers]))
            if c_proc is not None:require(c_proc.poll() is None,"E_OWNER_C_EXIT_DURING_MISSION")
            if cm_probe is not None:cm_probe.poll()
            if dish_probe is not None:dish_probe.poll()
            if preaccept:
                p=arch_shadow.preaccept;dpre=p.poll();dh=arch_shadow.online.poll()
                if p.gate.phase=="PREPARED" and runtime.deferred_goal.request is None:p.withdraw()
                if dpre["fault"] or dh["fault"] or arch_shadow.health.error:
                    reason="ARCH_PREACCEPT_ADDITIVE_OBSERVATION_FAULT"
                    first_fault(out,reason,dict(source_sha=e["source_sha"],run_id=e["run_id"],preaccept=dpre,health=dh))
                    raise RuntimeError(reason)
            # Normal loop checks before and after the actual A executor step.
            # Fault handling below uses the original step for exact UUID drain.
            tf_check()
            timed("runtime_step",runtime.step)
            from smartdish_robot.product_stop_odom_ingress import check_stop_ingress_fault
            check_stop_ingress_fault(phys)
            tf_check()
            if mvp is not None:timed("mvp_capture_tick",mvp.tick)
            if witness.active:
                old=timed("motion_gate",lambda:motion_gate("E_MOVING_SENSOR_OR_GRAPH"))
                timed("witness_sample",witness.sample)
                if dish_probe is not None:
                    active=runtime.nav.active
                    if active is not None and active.uuid is not None and active.terminal is None and active.request["leg"]=="TO_RETURN":
                        from smartdish_e_arch_dish_negative_probe import NAME
                        old["existing_motion_gate_and_witness_returned"]=True
                        ident=dict(source_sha=e["source_sha"],run_id=str(e["run_id"]),request_id=active.request["request_id"],leg=active.request["leg"],goal_uuid=active.uuid)
                        dish_probe.tick(ident,list(runtime.transfer.loaded_ids),witness.raw[NAME],
                            runtime.motion["max_m"] if runtime.motion else 0.,old,samples=witness.summary[witness.phase]["samples"])
                if negative_case is not None:
                    old["existing_motion_gate_and_witness_returned"]=True
                    decision=timed("arch_additive_tick",lambda:arch_shadow.additive_tick(runtime.nav.active,runtime.motion["max_m"] if runtime.motion else 0.,old))
                    if decision is not None and decision["fault"] is not None:
                        reason="ARCH_ADDITIVE_REQUIRED_SAFETY_OBSERVER_FAULT"
                        first_fault(out,reason,dict(source_sha=e["source_sha"],run_id=e["run_id"],scope=m["scope"],
                            accepted=m["accepted"],legs=m["legs"],old_guard=old,online_decision=decision,
                            injection=arch_shadow.online.injection))
                        raise RuntimeError(reason)
            if ui.poll() is not None:
                require(ui.returncode==0,"E_UI_EXIT:"+str(ui.returncode));break
        else:raise RuntimeError("E_PRODUCT_SESSION_TIMEOUT")
        require(len(m["legs"])==3 and all(x["status"]=="SUCCEEDED" for x in m["legs"]) and runtime.nav.active is None and phys.stop.verified(time.monotonic()) and graph(),"E_FINAL_NAV_STOP_OR_GRAPH")
        # Drain all actual topic callbacks before closing evidence.
        for _ in range(30):
            tf_check();runtime.step();tf_check()
            if mvp is not None:mvp.tick()
        if mvp is not None:m["mvp_camera"]=mvp.finish_mission()
        m["nav_quiescent"]=runtime.nav.active is None and phys.stop.verified(time.monotonic()) and graph()
        require(m["nav_quiescent"],"E_FINAL_QUIESCENCE")
        events=lambda topic:[r for r in dds if r["topic"]==topic]
        transfers=events("dish_transfer_result")
        require(len(transfers)==2 and all(x["body"]["status"]=="ACK" for x in transfers),"E_TRANSFER_ACK_COUNT")
        load,unload=[x["body"] for x in transfers]
        require(load["entity_ids"]==unload["entity_ids"] and len(load["entity_ids"])==3 and unload["tray_count"]==0,"E_TRANSFER_IDS")
        m["transfers"]=[x["body"] for x in transfers]
        if ai_off:
            require(c is None and c_proc is None and cap is None,"E_OFF_CHILD_CREATED")
            m["mode_review"]=no_ai_session(out,e,dds,d_events,json.loads((out/"ui_events.json").read_text()),json.loads((out/"ui_result.json").read_text()),load["request_id"],owner_off=owner is not None)
        if not ai_off:
            capture=events("capture_result");ai=events("stability");staff=events("staff_confirm")
            require(len(capture)==len(ai)==len(staff)==1 and capture[0]["body"]["status"]=="ACK" and ai[0]["body"]["inference_ok"] is True and staff[0]["body"]["action"]=="APPROVE_CONTINUE","E_CAPTURE_AI_STAFF")
            capbody=capture[0]["body"];aibody=ai[0]["body"];sb=staff[0]["body"]
            require(capbody["image_stamp_ns"]>load["event_sim_ns"] and all(capbody[k]==aibody[k] for k in ("capture_id","request_id","transfer_id","stack_id","image_stamp_ns","rgb_sha256")) and sb["capture_id"]==capbody["capture_id"] and sha(out/"c_input.rgb")==capbody["rgb_sha256"],"E_AI_INPUT_CAUSALITY")
            returns=[r for r in d_events if r["topic"]=="/collection/nav_goal" and r["body"]["leg"]=="TO_RETURN"]
            require(len(returns)==1 and len([r for r in d_events if r["topic"]=="/collection/nav_goal"])==3,"E_GOAL_COUNT")
            # UI send records exact monotonic timestamp before publishing. DDS receipt order alone isn't authoritative.
            ui_events=json.loads((out/"ui_events.json").read_text())
            approvals=[x for x in ui_events if x["event"]=="staff_confirm" and x["body"]["action"]=="APPROVE_CONTINUE"]
            require(len(approvals)==1 and ns(approvals[0]["steady_s"])<returns[0]["steady_ns"],"E_GOAL_BEFORE_APPROVAL")
            capture_dir=runtime.root/"captures"/hashlib.sha256(capbody["capture_id"].encode()).hexdigest()
            require(sha(capture_dir/"frame.rgb")==capbody["rgb_sha256"] and sha(capture_dir/"receipt.json")==capbody["receipt_sha256"],"E_CAPTURE_RECEIPT")
            from smartdish_robot.product_contract import canonical_rgb
            c_receipt=json.loads((out/"c_predictor_receipt.json").read_text())
            meta=c_receipt["raw_metadata"]
            require(canonical_rgb(meta["width"],meta["height"],meta["encoding"],meta["step"],(out/"c_input_ros_bytes.bin").read_bytes())==(out/"c_input.rgb").read_bytes(),"E_C_RAW_STRIDE")
        if getattr(phys,"odom_ingress",None) is not None:phys.sync_odom()
        require(not phys.callback_error,"E_STOP_ODOM_CALLBACK:"+str(phys.callback_error))
        phys.odom_witness=None;trace.close();trace=None
        m["raw_stop_review"]=audit(out/"raw_stop",e["source_sha"],e["run_id"])
        m["wait_review"]=review_waits(out/"raw_stop",d_events,load["request_id"])
        # Actual D emission to A publication is bounded by the contract, not only backend elapsed time.
        for w,ack in zip(m["wait_review"],transfers):
            # DDS observer receive can lag; use actual A publish event for deadline.
            arows=[json.loads(x) for x in (runtime.root/"a_runtime_events.jsonl").open()]
            published=[x for x in arows if x["event"]=="dish_transfer_result" and x["body"]["transfer_id"]==w["request"]["transfer_id"]]
            require(len(published)==1 and 0<=ns(published[0]["steady_s"])-w["steady_ns"]<20_000_000_000,"E_TRANSFER_DEADLINE")
        if ai_off:pass
        elif external is None:
            e["model_scope"]="CI_DOUBLE_NOT_ACTUAL_MODEL";e["private_model_loaded"]=False
        else:
            require(valid_model(c_receipt) and valid_model(json.loads((out/"owner_c_loaded.json").read_text())),"E_OWNER_MODEL_PROVENANCE")
            require(c_receipt["prediction"]=={"status":aibody["raw_status"],"confidence":aibody["raw_confidence"]},"E_OWNER_ACTUAL_PREDICTION_MISMATCH")
            e["model_scope"]=CI_FIXTURE_SCOPE if ci_fixture is not None else FIXTURE_SCOPE if fixture else MODEL_SCOPE;e["private_model_loaded"]=not fixture;e["checkpoint_sha256"]=fixture_sha if fixture else MODEL_SHA
            if fixture:e["synthetic_model_loaded"]=True;e["model_performance_pass"]=False
            if owner is not None:e["owner_l2_baseline"]="28dd5150b96ae842bebab1cd2ee1a3ce78cc4a33"
            e["owner_acceptance"]="NOT_APPLICABLE_CI_SYNTHETIC" if ci_fixture is not None else "NOT_APPLICABLE_SYNTHETIC" if fixture else "REVIEW_REQUIRED";e["test4_opened"]=False
        save(out/"moving_progress.json",m)
    except BaseException as exc:
        first_fault(out,str(exc),dict(source_sha=e["source_sha"],run_id=e["run_id"],scope=m["scope"],accepted=m["accepted"],legs=m["legs"]))
        if runtime:
            runtime.deferred_goal.clear();runtime.transfer.locked=True
            runtime.nav.locked=True
            # D must enter its actual fail-closed transition before a cancel
            # acknowledgement can be consumed. A retains exact-handle cancellation.
            def fail_d():
                d.logic.fail(str(exc));d.flush();return d.logic.state
            try:m["d_failure_state"]=mailbox.call(fail_d)
            except Exception as err:m["d_failure_state_error"]=repr(err)
        if runtime and runtime.nav.active is not None:
            runtime.nav.abort_pending();deadline=time.monotonic()+15
            while runtime.nav.active is not None and time.monotonic()<deadline:
                try:runtime.step()
                except Exception:break
            m["cancel_drained"]=runtime.nav.active is None
        if runtime and runtime.nav.active is None:
            try:
                until=time.monotonic()+5
                while time.monotonic()<until and not phys.stop.verified(time.monotonic()):runtime.step()
                m["nav_quiescent"]=phys.stop.verified(time.monotonic())
            except Exception:pass
        if runtime and preaccept and arch_shadow is not None and arch_shadow.preaccept.gate.phase=="PREPARED":
            # A has locked/cleared the request. Only a provably undispatched
            # request may close without a Goal UUID; keep the first failure.
            try:
                m["preaccept_failure_withdraw_sent"]=arch_shadow.preaccept.withdraw_failed(str(exc),
                    nav_active=runtime.nav.active is not None,nav_locked=runtime.nav.locked,
                    transfer_locked=runtime.transfer.locked,deferred_pending=runtime.deferred_goal.request is not None,
                    nav_quiescent=m.get("nav_quiescent") is True,goal_count=e["navigate_to_pose_goals_sent"])
            except Exception as err:m["preaccept_failure_withdraw_error"]=repr(err)
        if runtime and m.get("cancel_drained"):
            # Allow actual DDS cancellation receipt to reach D/UI before teardown.
            until=time.monotonic()+2.
            while time.monotonic()<until:
                try:
                    runtime.step()
                    terminal=mailbox.call(lambda:(d.logic.state,d.logic.reason))
                    m["d_failure_terminal"]=terminal
                    if terminal[0] in ("ABORTED","SAFE_HOLD","SAFE_HOLD_UNVERIFIED") and ui is not None and ui.poll() is not None:break
                except Exception as err:m["d_failure_observation_error"]=repr(err);break
        raise
    finally:
        # Never postpone active-goal cancellation for a diagnostic snapshot.
        if dds_boundary is not None and (runtime is None or runtime.nav.active is None):
            dds_boundary.capture("SESSION_TERMINAL_NO_ACTIVE_GOAL")
        if dds_boundary is not None:
            try:dds_boundary.close()
            except Exception as err:m["i5_dds_boundary_write_error"]=repr(err)
        # Negative fixture cleanup never replaces original safety failure.
        if dish_probe is not None:
            try:dish_probe.close()
            except Exception as err:m["dish_negative_cleanup_error"]=repr(err)
        # Shadow receipts never grant motion or replace the existing first fault.
        if arch_shadow is not None:
            m["architecture_shadow"]=arch_shadow.close()
        faulthandler.cancel_dump_traceback_later()
        if not stacks.closed:stacks.close()
        if ui and ui.poll() is None:
            ui.terminate()
            try:ui.wait(timeout=5)
            except subprocess.TimeoutExpired:ui.kill();ui.wait()
        if ui_log:ui_log.close()
        c_clean=True
        if c_proc is not None:
            if c_proc.poll() is None:
                c_proc.send_signal(signal.SIGINT)
                try:c_proc.wait(timeout=5)
                except subprocess.TimeoutExpired:c_proc.kill();c_proc.wait();c_clean=False
            c_clean=c_clean and c_proc.returncode==0
            m["ci_c_exit" if ci_fixture is not None else "owner_c_exit"]={"exit":c_proc.returncode,"clean":c_clean}
        if c_log:c_log.close()
        for worker in reversed(workers):worker.close()
        mailbox.close()
        if witness:m["witness"]=witness.close()
        if getattr(phys,"odom_ingress",None) is not None:phys.sync_odom()
        phys.odom_witness=None
        if trace:trace.close()
        node.destroy_timer(refresh_timer)
        save(out/"moving_progress.json",m)
        save(out/"executor_timing_tail.json",dict(scope="E_MAIN_THREAD_WALL_AND_CPU_NOT_DDS_SEND",rows=list(loop_timing),current=dict(loop_current)))
        require(c_clean,"E_OWNER_C_CLEAN_EXIT_FAILED")

def main():
    require_ci()
    p=argparse.ArgumentParser()
    for k in ("out","robot-source","bridge-source","world-source","map","poses","params","observer-plugin"):
        p.add_argument("--"+k,type=Path,required=True)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--ci-fixture-checkpoint",type=Path)
    modes.add_argument("--ai-off",action="store_true")
    a=p.parse_args();a.mode="candidate";a.motion=True;a.mission="product"
    if a.ai_off:
        from functools import partial
        off_ci(os.environ,container=Path("/.dockerenv").is_file())
        run(a,product_session=partial(session,ai_off=True),ai_off=True)
    elif a.ci_fixture_checkpoint is None:
        require(not os.environ.get("SMARTDISH_E_CI_SYNTHETIC_L2") and not os.environ.get("SMARTDISH_E_CI_PRODUCT_OFF"),"E_CI_MODE_CONFLICT")
        run(a,product_session=session)
    else:
        from functools import partial
        from smartdish_e_product_owner_scope import require_ci_fixture
        require_ci_fixture(os.environ["GITHUB_SHA"],os.environ["GITHUB_RUN_ID"])
        path=a.ci_fixture_checkpoint.resolve()
        require(path.is_file() and not a.ci_fixture_checkpoint.is_symlink() and sha(path)==os.environ["SMARTDISH_E_FIXTURE_SHA"],"E_CI_SYNTHETIC_CHECKPOINT_HASH")
        run(a,product_session=partial(session,ci_fixture={"checkpoint":str(path)}),ci_fixture=True)
if __name__=="__main__":main()
