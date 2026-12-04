#!/usr/bin/env python3
"""P3 isolated GUI OFF diagnostic runtime: no product FSM or command-topic bypass.

The initial release admits only the actual no-goal readiness check. The route
driver is implemented separately and must not be activated until the pinned
no-goal evidence, native CI, and independent raw reviewer are joined.
"""
import json
import math
import os
import re
import subprocess
from pathlib import Path
import time

SCOPE = "P3_OWNER_GUI_ROUTE_DIAGNOSTIC_NOT_PRODUCT"
NO_GOAL = "NO_GOAL"
ROUTE = "ROUTE"
ARMS = ("B1_LOADED", "A1_EMPTY", "A2_EMPTY", "B2_LOADED")
LEGS = (("TO_TABLE","T03"),("TO_RETURN","DISH_RETURN"),("TO_HOME","HOME"))

def need(ok, code):
    if not ok:
        raise RuntimeError("P3_RUNTIME_" + code)

def requested(env):
    from smartdish_qw_p4_mppi import requested as p4_requested
    from smartdish_qw_p4_native_owner import route_requested
    if not route_requested(env):p4_requested(env)
    value = env.get("SMARTDISH_QW_P3_PHASE")
    if value is None:
        return None
    # This commit cannot authorize moving goals, even if a caller sets an
    # arbitrary environment variable. An independent later gate is required.
    if value == NO_GOAL:
        need(env.get("SMARTDISH_QW_P3_ARM") is None and env.get("SMARTDISH_QW_P3_RELEASE_JOIN") is None, "NO_GOAL_ARM_CONFLICT")
    else:
        need(value == ROUTE and env.get("SMARTDISH_QW_P3_ARM") in ARMS and
             re.fullmatch("[0-9a-f]{40}",env.get("SMARTDISH_QW_P3_RELEASE_JOIN","")), "MOTION_GATE_NOT_RELEASED")
    return value

def validate_scope(env, owner, ai_off):
    need(requested(env) in (NO_GOAL, ROUTE), "PHASE")
    need(isinstance(owner,dict) and owner.get("off") is True and owner.get("fixture") is False
         and owner.get("checkpoint") is None and ai_off is True, "OFF_ONLY")
    need(env.get("SMARTDISH_E_MODEL_MODE") == "off" and not env.get("SMARTDISH_E_QW08_CAMERA_MODE"), "BASELINE_CAMERA")
    need(env.get("SMARTDISH_E_QW02_RVIZ_FPS") == "10" and env.get("SMARTDISH_E_PERF_PROFILE") == "ACCEPT", "PROFILE")
    need(all(env.get(k) == "1" for k in ("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER",
        "SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT","SMARTDISH_E_RTF05_OFFLINE_TF",
        "SMARTDISH_E_RTF06_TF_INGRESS","SMARTDISH_E_RTF07_PASSIVE_RVIZ",
        "SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE")), "OBSERVATION_CONTRACT")
    return True

def release_claim(ledger, owner, arm):
    p=ledger["qw_to_return_payload_physics"]["p3"]
    r=p["route_runtime_release"]
    need(ledger["next"]["task"]=="P3_IDENTICAL_RETURN_ROUTE_EMPTY_LOADED"
         and ledger["next"]["status"]=="P3_ROUTE_ARM_CLAIMED"
         and r["scope"]=="WSL2_GUI_AI_OFF_SIMULATION_DIAGNOSTIC_ONLY"
         and r["source_sha"]==owner["pin"] and r["ci"]["conclusion"]=="success"
         and r["ci"]["source_sha"]==owner["pin"] and r["ci"]["artifact_sha_crc"]=="PASS"
         and r["reviewer_source_sha"]==owner["pin"] and r["product_acceptance"] is False
         and r["goal_pass"] is False and r["owner_acceptance"]=="HOLD","ROUTE_RELEASE")
    c=ledger["next"]["claim"]
    need(c["arm"]==arm and c["run_id"]==owner["run_id"] and c["source_sha"]==owner["pin"]
         and c["scope"]=="ONE_GUI_AI_OFF_DIAGNOSTIC_ARM","ROUTE_CLAIM")
    need(p["route_admission_v2_local"]["verdict"]=="DIAGNOSTIC_ROUTE_ENTRY_ELIGIBLE","ROUTE_V2_JOIN")
    return c

def verify_route_release(env, owner, *, root=None):
    """A committed release claim, not an arbitrary phase env var, is required."""
    from smartdish_qw_to_return_p3_admission import route_entry_policy, read_json, REF_DIGEST, P2_DIGEST, P2_PIN, NO_GOAL_PIN, NO_GOAL_RUN
    root=Path(root or Path(__file__).resolve().parents[1])
    join=env["SMARTDISH_QW_P3_RELEASE_JOIN"]
    arm=env["SMARTDISH_QW_P3_ARM"]
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args])
    need(git("rev-parse","HEAD").decode().strip()==owner["pin"],"ROUTE_PIN")
    need(subprocess.run(["git","-C",str(root),"merge-base","--is-ancestor",owner["pin"],join],check=False).returncode==0,"ROUTE_RELEASE_ANCESTRY")
    raw=git("show",join+":docs/reports/smartdish/e/performance/QW_STAGE_STATE.json")
    ledger=json.loads(raw)
    from smartdish_qw_p4_mppi import requested as p4_requested, release_claim as p4_claim, FROZEN_HEAD, verify_diff
    from smartdish_qw_p4_native_owner import route_requested,route_claim,FACTOR
    factor=FACTOR if route_requested(env) else p4_requested(env)
    if factor==FACTOR:
        original=json.loads(git("show",FROZEN_HEAD+":docs/reports/smartdish/e/performance/QW_STAGE_STATE.json"))
        c=route_claim(ledger,original,owner,arm,env["SMARTDISH_P4_NATIVE_MODE"])
        admission_ledger=original
    elif factor:
        original=json.loads(git("show",FROZEN_HEAD+":docs/reports/smartdish/e/performance/QW_STAGE_STATE.json"))
        c=p4_claim(ledger,original,owner,arm)
        verify_diff(git("diff","--name-only",c["baseline_sha"],owner["pin"]).decode().splitlines())
        admission_ledger=original
    else:
        c=release_claim(ledger,owner,arm)
        admission_ledger=ledger
    state=Path.home()/".local/state/smartdish-rtf-stage-evidence"
    archive=Path.home()/".local/state/smartdish-e-product"/NO_GOAL_PIN/"runs"/NO_GOAL_RUN/"a04-live.tar.gz"
    ref=read_json(state/"qw-to-return-p3-reference-4a4f852ca6e8c90be14833146f63738204e5a190.json",REF_DIGEST)
    p2=read_json(state/("qw-to-return-p2-"+P2_PIN)/"state.json",P2_DIGEST)
    v=route_entry_policy(admission_ledger,ref,p2,ledger_head=FROZEN_HEAD if factor else join,archive_path=archive)
    need(v["verdict"]=="DIAGNOSTIC_ROUTE_ENTRY_ELIGIBLE","ROUTE_ADMISSION")
    result=dict(release_join=join,arm=arm,claim=c,policy=v,source_sha=owner["pin"],run_id=owner["run_id"])
    if factor:result.update(stage="P4",factor=factor)
    return result

def verify_observer_release(config, env, observation, *, owner, nominal, preaccept):
    """Recheck the committed route admission in the read-only child.
    Neither an environment flag nor an empty ID list is sufficient.
    """
    phase=requested(env)
    if phase != ROUTE:
        need("p3_release" not in config,"OBSERVER_UNEXPECTED_RELEASE")
        return None
    need(owner is True and nominal is True and preaccept is False
         and isinstance(observation,dict) and observation.get("mode")=="off"
         and observation.get("motion_authorization")=="NONE","OBSERVER_SCOPE")
    pin,run=config["source_sha"],config["run_id"]
    need(observation.get("source_sha")==pin and observation.get("run_id")==run,"OBSERVER_ID")
    candidate=dict(pin=pin,run_id=run,off=True,fixture=False,checkpoint=None)
    validate_scope(env,candidate,True)
    verified=verify_route_release(env,candidate)
    need(config.get("p3_release")==verified,"OBSERVER_RELEASE_MISMATCH")
    need(verified["claim"].get("id") and verified["arm"] in ARMS,"OBSERVER_CLAIM")
    return verified["arm"]

def verify_lock(path, fd=7):
    import fcntl
    need(path.is_file() and not path.is_symlink(), "OWNER_LOCK_PATH")
    a,b=path.stat(),os.fstat(fd)
    need((a.st_dev,a.st_ino)==(b.st_dev,b.st_ino), "OWNER_LOCK_ID")
    # Inherited open-file description from the shell's flock. A different
    # holder makes this fail; do not kill, steal, or reset any lock.
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

def guard_inputs(graph, cm, ages, *, send=False, stopped=False):
    need(graph.get("cmd_vel")==["collision_monitor"] and
         graph.get("cmd_vel_smoothed")==["velocity_smoother"] and
         graph.get("clock_count")==1, "SAFETY_CHAIN")
    need(cm.get("cm_active") is True, "CM_INACTIVE")
    need(all(type(ages.get(k)) in (int,float) and math.isfinite(ages[k])
             and 0<=ages[k]<=limit for k,limit in (("scan",.8),("odom",.3),("clock",.3))), "SENSOR_STALE")
    if send:
        need(stopped is True and type(cm.get("cm_age_s")) in (int,float) and 0<=cm["cm_age_s"]<=.8, "SEND_STOP_OR_CM")
    return True

class RouteSequence:
    """P3-only ordered real-action contract; no ROS or motion side effects.

    The live driver binds an actual accepted UUID to each leg. Empty arms never
    call LOAD/UNLOAD; loaded arms must present real transfer receipts.
    """
    def __init__(self, arm):
        need(arm in ARMS, "ARM")
        self.arm=arm
        self.loaded=arm.endswith("LOADED")
        self.index=0
        self.pending=None
        self.used=set()
        self.ids=[]
        self.failed=False
        self.loaded_ack=False
        self.unloaded_ack=False

    def authorize(self, leg, dest):
        need(not self.failed and self.pending is None and self.index<len(LEGS)
             and (leg,dest)==LEGS[self.index], "LEG_ORDER")
        if leg=="TO_RETURN":need(self.loaded_ack is self.loaded, "PAYLOAD_BEFORE_RETURN")
        if leg=="TO_HOME":need(self.unloaded_ack is self.loaded, "PAYLOAD_BEFORE_HOME")
        self.pending={"leg":leg,"destination_id":dest,"uuid":None}

    def accepted(self, leg, uid):
        import re
        need(not self.failed and self.pending is not None and self.pending["leg"]==leg
             and self.pending["uuid"] is None and isinstance(uid,str) and re.fullmatch("[0-9a-f]{32}",uid)
             and uid!="0"*32 and uid not in self.used, "ACTUAL_UUID")
        self.pending["uuid"]=uid
        self.used.add(uid)
        return True

    def terminal(self, result):
        need(not self.failed and self.pending is not None and self.pending["uuid"] is not None
             and result.get("leg")==self.pending["leg"] and result.get("goal_uuid")==self.pending["uuid"]
             and result.get("result")=="SUCCEEDED" and result.get("terminal_status")=="SUCCEEDED"
             and result.get("stop_verified") is True,"TERMINAL_STOP")
        self.pending=None
        self.index+=1

    def transfer(self, op, ack):
        need(not self.failed and self.pending is None and self.loaded
             and ack.get("status")=="ACK","TRANSFER_ACK")
        ids=ack.get("entity_ids")
        need(isinstance(ids,list) and len(ids)==3 and len(set(ids))==3 and
             all(type(x) is int and x>0 for x in ids),"DYNAMIC_IDS")
        if op=="LOAD":
            need(self.index==1 and not self.loaded_ack and ack.get("tray_count")==3,"LOAD_ORDER")
            self.ids=list(ids);self.loaded_ack=True
        elif op=="UNLOAD":
            need(self.index==2 and self.loaded_ack and not self.unloaded_ack and ids==self.ids
                 and ack.get("tray_count")==0,"UNLOAD_ORDER")
            self.unloaded_ack=True
        else:need(False,"TRANSFER_OP")

    def fail(self):
        self.failed=True

    def complete(self):
        return not self.failed and self.pending is None and self.index==len(LEGS) and self.loaded_ack is self.loaded and self.unloaded_ack is self.loaded

def session(node,out,phys,g,sources,buffer,state,clock,e,scene,static,target,spin,wait,*,owner):
    """Actual no-goal startup with the same Owner map, sensors and observation."""
    from smartdish_a04_clearance import save
    from smartdish_a04_motion import gate_paths, Witness
    from smartdish_a04_no_goal import endpoints
    from smartdish_e_arch_owner_observation import require_observation
    from smartdish_e_arch_session_shadow import SessionShadow
    from smartdish_e_perf_owner_admission import require_candidate
    from smartdish_e_product_session import ThreadNode
    from smartdish_e_product_cm_lease import CmLease
    from smartdish_e_product_odom import RawOdomTrace
    from smartdish_e_product_pose_diagnostics import PoseDiagnostics
    from smartdish_e_product_boundary import verify_ready
    from smartdish_robot.product_runtime import ProductRuntime
    from rclpy.clock import Clock,ClockType
    from lifecycle_msgs.srv import GetState
    from std_srvs.srv import Empty
    import rclpy

    validate_scope(os.environ,owner,True)
    route=requested(os.environ)==ROUTE
    verify_lock(Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock")
    release=verify_route_release(os.environ,owner) if route else None
    obs=require_observation(owner["pin"],owner["run_id"])
    require_candidate(owner,product=True)
    gate_paths(e)
    need(e["map_sha256"]=="b73920d77e7e40577958b672dbf6a6fcc5e3bb1bcaeb4b018663bc5d101ef87a"
         and e["localization_map_sha256"]=="67b40b1cbdb2eba004c8374676bb3f9cfb255d88b9be3809cd5c5f2cb8f7fc21","MAP_PIN")
    e.update(scope=SCOPE,ai_enabled=False,product_acceptance=False,goal_pass=False,
             owner_acceptance="HOLD",motion_authorized=False,model_scope="NOT_LOADED_PRODUCT_AI_OFF")
    m=e["moving"]=dict(scope=SCOPE,legs=[],accepted=[],transfers=[],nav_quiescent=False)
    trace=RawOdomTrace(out/"raw_stop",e["source_sha"],e["run_id"])
    phys.odom_witness=trace.odom;phys.stop.dwell=1.3
    shadow=cm_worker=witness=runtime=refresh=None
    def phase(name,initializing=True):
        save(out/"startup_phase.json",dict(stage=name,initializing=initializing,steady_s=time.monotonic()))
    def cm_write(row):
        with (out/"cm_lifecycle_trace.jsonl").open("a") as f:f.write(json.dumps(row,allow_nan=False)+"\n")
    lease=CmLease(cm_write);pending={"future":None,"seq":None}
    def check_cm():
        f=pending["future"]
        if f is not None and f.done():
            try:lease.response(pending["seq"],int(f.result().current_state.id))
            except Exception as exc:
                if lease.pending is not None:lease.response(pending["seq"],None,repr(exc))
                else:raise
            pending.update(future=None,seq=None)
        if pending["future"] is None and cm.service_is_ready():
            seq=lease.request()
            try:pending.update(future=cm.call_async(GetState.Request()),seq=seq)
            except Exception as exc:lease.response(seq,None,repr(exc))
    def active():
        return cm_worker.error is None and lease.snapshot()["cm_active"]
    def graph():
        return dict(cmd_vel=[p["name"] for p in endpoints(node,"/cmd_vel")],
                    cmd_vel_smoothed=[p["name"] for p in endpoints(node,"/cmd_vel_smoothed")],
                    clock_count=len(endpoints(node,"/clock")))
    try:
        phase("P3_CM_AND_OBSERVERS")
        cm_node=rclpy.create_node("smartdish_p3_cm_lifecycle_witness")
        cm_worker=ThreadNode(cm_node);cm=cm_node.create_client(GetState,"/collision_monitor/get_state")
        cm_node.create_timer(.4,check_cm,clock=Clock(clock_type=ClockType.STEADY_TIME))
        shadow=SessionShadow(out/"architecture_shadow",e["source_sha"],str(e["run_id"]),sources,
            geometry=g,safety=True,ai_enabled=False,owner_observation=obs,p3_release=release)
        shadow.start()
        # Reuse the product runtime's exact readiness and A startup physical
        # receipt. In this NO_GOAL scope never authorize a request, never
        # arm its public command path, never publish an accepted UUID.
        class NoGoalRuntime(ProductRuntime):
            def dispatch(self,msg,cb):
                self.event("P3_REJECTED_COMMAND",{"handler":cb.__name__})
            def goal_allowed(self,d):
                return False
        runtime=NoGoalRuntime(node,target,scene,static,out/"product_receipts",e["source_sha"],
            accepted_hook=lambda *_:False,cm_active=active,physical=phys,shared_clock=clock,
            goal_gate=lambda:False,goal_authorize=lambda _:False,scan_input=state.get("_scan_sync"))
        pose_diag=PoseDiagnostics(out,dict(source_sha=e["source_sha"],run_id=e["run_id"],scope=SCOPE))
        witness=Witness(node,out,phys,g,sources,buffer,state,clock,diagnostics=pose_diag,owner=owner)
        cm_worker.start()
        amcl=node.create_client(Empty,"/request_nomotion_update");last=[-1.,None]
        def update():
            now=time.monotonic()
            if last[1] is not None and last[1].done():last[1].result();last[1]=None
            if phys.stop.verified(now) and (runtime.amcl_at is None or now-runtime.amcl_at>.7) and now-last[0]>=.8 and last[1] is None and amcl.service_is_ready():
                last[:]=[now,amcl.call_async(Empty.Request())]
        refresh=node.create_timer(.2,update,clock=Clock(clock_type=ClockType.STEADY_TIME))
        def ready():
            if cm_worker.error:raise RuntimeError(cm_worker.error)
            return runtime.preflight() and runtime.nav.client.server_is_ready() and witness.raw.get("waffle_pi") is not None and shadow.startup_ready()
        wait(ready,30,"P3_OBSERVED_READY")
        # Verify the real physical entity receipt without arming a goal
        # executor or D. NoGoalRuntime's dispatch rejects all command topics.
        receipt=runtime.transfer.arm_verified()
        verify_ready(receipt,runtime.root/"startup/ready.json",scene,e["source_sha"])
        def live():
            now=time.monotonic()
            try:
                guard_inputs(graph(),lease.snapshot(),{"scan":now-state["times"].get("scan",0),
                    "odom":now-state["times"].get("odom",0),"clock":now-clock_seen[0]},send=True,stopped=phys.stop.verified(now))
            except RuntimeError:return False
            return runtime.preflight()
        # Read-only clock reception time, not a synthetic clock or timer.
        from rosgraph_msgs.msg import Clock as ClockMsg
        from rclpy.qos import qos_profile_sensor_data
        clock_seen=[0.];clock_stamp=[None]
        clock_fault=[False]
        def clock_rx(msg):
            stamp=msg.clock.sec*10**9+msg.clock.nanosec
            if clock_stamp[0] is not None and stamp<clock_stamp[0]:clock_fault[0]=True
            if clock_stamp[0] is None or stamp>clock_stamp[0]:
                clock_stamp[0]=stamp;clock_seen[0]=time.monotonic()
        sub=node.create_subscription(ClockMsg,"/clock",clock_rx,qos_profile_sensor_data)
        try:
            wait(live,10,"P3_LIVE_SAFETY_NO_GOAL")
            need(runtime.nav.active is None and not runtime.armed and not e["navigate_to_pose_goals_sent"] and
                 state["cmd_nonzero"]==0 and phys.stop.verified(time.monotonic()),"NO_GOAL")
            result=dict(scope=SCOPE,source_sha=e["source_sha"],run_id=e["run_id"],
                        verdict="P3_ACTUAL_NO_GOAL_READY_REVIEW_REQUIRED",motion_authorized=False,
                        goal_pass=False,product_acceptance=False,graph=graph(),cm=lease.snapshot(),
                        physical_receipt=receipt,nav_goal_count=0,direct_velocity_commands=0,
                        owner_acceptance="HOLD")
            save(out/"p3_runtime_preflight.json",result);e["p3_runtime_preflight"]=result
            m["nav_quiescent"]=True
            phase("P3_NO_GOAL_READY",False)
            from smartdish_qw_p4_native_owner import admit
            p4=admit(os.environ,e["source_sha"],str(e["run_id"]))
            from smartdish_mvp_i3_live_no_goal import admit as i3_admit
            i3=i3_admit(os.environ,e["source_sha"],str(e["run_id"]))
            if i3 is not None:need(not route and p4 is None and "mvp_i3_live_batch" in e,"MVP_I3_STATIONARY_SCOPE")
            if (p4 is not None or i3 is not None) and not route:
                phase("MVP_I3_NATIVE_STATIONARY_MEASURE" if i3 else "P4_NATIVE_STATIONARY_MEASURE",False)
                start=time.monotonic_ns()
                while time.monotonic_ns()-start<30_000_000_000:
                    spin()
                    need(state["cmd_nonzero"]==0 and runtime.nav.active is None and not runtime.armed and not clock_fault[0],"P4_NO_GOAL")
                    need(not shadow.errors and all(p.poll() is None for p,_ in shadow.children.values()),"P4_OBSERVER_EXIT")
                need(live(),"P4_STATIONARY_TERMINAL")
                save(out/("mvp_i3_native_measure_window.json" if i3 else "p4_native_measure_window.json"),(i3 or p4)|dict(start_ns=start,end_ns=time.monotonic_ns(),nav_goals=0,direct_velocity=0))
            if route:
                from smartdish_qw_to_return_p3_driver import RouteDriver
                from smartdish_robot.product_contract import PROFILE
                from smartdish_e_product_timing_policy import policy
                from smartdish_robot.product_gazebo_backend import DISH_NAMES
                save(out/"p3_route_release.json",release)
                m["nav_quiescent"]=False
                tf_check=state.get("_tf_check",lambda:None)
                with (out/"p3_route_safety.jsonl").open("x",buffering=1) as safety:
                    def guard(*,send):
                        if p4 is not None:need(all(p.poll() is None for p,_ in shadow.children.values()),"P4_OBSERVER_EXIT")
                        tf_check();runtime.sync_scan()
                        now=time.monotonic()
                        graph_row=graph();cm_row=lease.snapshot()
                        ages={"scan":now-state["times"].get("scan",0),
                              "odom":now-state["times"].get("odom",0),"clock":now-clock_seen[0]}
                        stopped=phys.stop.verified(now)
                        need(not clock_fault[0] and not phys.callback_error and cm_worker.error is None
                             and not shadow.errors,"ROUTE_OBSERVATION_FAULT")
                        guard_inputs(graph_row,cm_row,ages,send=send,stopped=stopped)
                        if send:need(lease.send_ready(),"ROUTE_CM_MARGIN")
                        row=dict(source_sha=e["source_sha"],run_id=e["run_id"],steady_ns=time.monotonic_ns(),
                                 send=send,stopped=stopped,graph=graph_row,cm=cm_row,ages=ages,
                                 phase=witness.phase)
                        safety.write(json.dumps(row,allow_nan=False,separators=(",",":"))+"\n")
                    def stationary_ready(ids):
                        now=time.monotonic()
                        if not runtime.preflight() or not runtime.nav.client.server_is_ready():return False
                        return all(witness.raw.get(n) and 0<=now-witness.raw[n]["steady_s"]<=.5
                                   for n in ("waffle_pi",*(DISH_NAMES if ids else ())))
                    phase("P3_ROUTE_RUNNING",False)
                    driver=RouteDriver(arm=release["arm"],request_id="p3-"+e["run_id"],
                        runtime=runtime,witness=witness,trace=trace,shadow=shadow,evidence=e,
                        state=state,clock=clock,guard=guard,stationary_ready=stationary_ready,
                        persist=lambda:save(out/"moving_progress.json",m),profile=PROFILE,
                        timing=policy(owner_verified=True))
                    driver.run()
                phase("P3_ROUTE_COMPLETE",False)
        finally:node.destroy_subscription(sub)
    finally:
        if refresh is not None:node.destroy_timer(refresh)
        if runtime is not None and runtime.nav.active is not None:
            m["unresolved_active_goal"]=True
        if witness is not None:m["witness"]=witness.close()
        if cm_worker is not None:cm_worker.close()
        if shadow is not None:m["architecture_shadow"]=shadow.close()
        phys.odom_witness=None;trace.close()
        save(out/"moving_progress.json",m)
        need(not m.get("unresolved_active_goal"),"UNEXPECTED_ACTIVE_GOAL")
