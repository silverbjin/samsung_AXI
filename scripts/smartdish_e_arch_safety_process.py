"""Actual Product Session read-only safety shadow process (CI or admitted Owner nominal only)."""
import argparse,hashlib,json,os,signal,socket,time
from pathlib import Path
from smartdish_e_arch_identity_channel import IdentityInbox,MAX_PACKET,send
from smartdish_e_arch_safety_writer import SafetyWriter
from smartdish_e_arch_fault_latch import FaultLatch,heartbeat_due

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for k in ("tf-out","safety-out","config"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--identity-fd",type=int,required=True);p.add_argument("--preaccept-shadow",action="store_true");p.add_argument("--nominal-transition-shadow",action="store_true");a=p.parse_args()
    owner=os.environ.get("SMARTDISH_E_ARCH_OWNER_OBSERVATION")=="1"
    if not owner and (os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("CI")!="true" or os.environ.get("SMARTDISH_E_ARCH_SAFETY_SHADOW")!="1" or os.environ.get("WSL_DISTRO_NAME")):
        raise RuntimeError("ARCH_LIVE_SAFETY_CI_SCOPE")
    if a.preaccept_shadow and (not Path("/.dockerenv").is_file() or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST" or not (
        (os.environ.get("SMARTDISH_E_ARCH_PREACCEPT_CHILD_FIXTURE")=="1" and os.environ.get("ROS_DOMAIN_ID") in ("210","211","212","213"))
        or (os.environ.get("SMARTDISH_E_ARCH_PREACCEPT_L2")=="1" and os.environ.get("ROS_DOMAIN_ID")==("196" if os.environ.get("SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE")=="1" else "195")))):
        raise RuntimeError("ARCH_PREACCEPT_CHILD_CI_SCOPE")
    if not owner and a.nominal_transition_shadow and (a.preaccept_shadow or not Path("/.dockerenv").is_file() or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST" or os.environ.get("SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW")!="1" or os.environ.get("ROS_DOMAIN_ID") not in ("198","199","214")):
        raise RuntimeError("ARCH_NOMINAL_TRANSITION_CI_SCOPE")
    from smartdish_e_arch_startup_data import enabled, safety_publish
    startup=enabled()
    if startup and (a.preaccept_shadow or not a.nominal_transition_shadow or (not owner and os.environ.get("ROS_DOMAIN_ID") not in ("198","199"))):
        raise RuntimeError("ARCH_STARTUP_DATA_SCOPE")
    from smartdish_e_arch_nominal_registration import seed_idle_transition
    c=json.loads(a.config.read_text());source=c["source_sha"];run=c["run_id"]
    receipt=None
    if owner:
        from smartdish_e_arch_owner_observation import require_observation
        receipt=require_observation(source,run,preaccept=a.preaccept_shadow,nominal=a.nominal_transition_shadow)
        if c.get("owner_observation")!=receipt:raise RuntimeError("ARCH_OWNER_CONFIG_SCOPE")
        if startup:
            from smartdish_e_perf_owner_admission import require_candidate
            require_candidate(dict(pin=source,run_id=run,off=receipt["mode"]=="off",fixture=receipt["mode"]=="fixture"),product=True)
    elif c.get("owner_observation") is not None or source!=os.environ["GITHUB_SHA"] or run!=os.environ["GITHUB_RUN_ID"]:
        raise RuntimeError("ARCH_SAFETY_CONFIG_ID")
    from smartdish_qw_to_return_p3_runtime import verify_observer_release
    p3_arm=verify_observer_release(c,os.environ,receipt,owner=owner,nominal=a.nominal_transition_shadow,preaccept=a.preaccept_shadow)
    if digest(c["geometry_path"])!=c["geometry_sha256"] or digest(c["contact_sources_path"])!=c["contact_sources_sha256"]:
        raise RuntimeError("ARCH_SAFETY_CONFIG_ID")
    geom=json.loads(Path(c["geometry_path"]).read_text());sources=json.loads(Path(c["contact_sources_path"]).read_text())
    from smartdish_e_arch_contact_admission import requested,admit,verify,LIBRARY,retry_from_manifest
    projection=None;manifest=None
    if requested(os.environ) or "contact_projection" in c:
        if a.preaccept_shadow or not a.nominal_transition_shadow or not requested(os.environ):
            raise ValueError("ARCH_CONTACT_PROJECTION_CHILD_SCOPE")
        root=a.config.resolve().parent.parent.parent
        admit(root,source,run,owner=owner)
        manifest=verify(root,source,run,Path(__file__).resolve().parents[1],owner=owner)
        if c.get("contact_projection")!=manifest:raise ValueError("ARCH_CONTACT_PROJECTION_CONFIG")
        from smartdish_e_arch_contact_projection import Projection
        projection=Projection(root/"contact_projection"/LIBRARY,manifest["library_sha256"])
    import rclpy
    from rclpy.signals import SignalHandlerOptions
    from smartdish_e_arch_safety_inputs import LiveSafetyInputs
    sock=socket.socket(fileno=a.identity_fd);sock.setblocking(False)
    stop=False
    def on_signal(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,on_signal);signal.signal(signal.SIGTERM,on_signal)
    from smartdish_e_rtf05_runtime import requested as tf_requested,MODE,require_scope
    offline_tf=tf_requested(os.environ)
    if offline_tf:
        require_scope(os.environ,source,run,owner=owner,container=Path("/.dockerenv").is_file(),session=True)
        if a.preaccept_shadow or not a.nominal_transition_shadow or not startup or c.get("tf_evidence_mode")!=MODE:
            raise ValueError("RTF05_CHILD_SCOPE")
    elif "tf_evidence_mode" in c:raise ValueError("RTF05_CONFIG_DRIFT")
    writer=SafetyWriter(a.tf_out,a.safety_out,offline_tf=offline_tf)
    if receipt is not None:(a.safety_out/"owner_admission.json").write_text(json.dumps(receipt,indent=2)+"\n")
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node("smartdish_e_arch_safety_shadow")
    from smartdish_qw_p4_native_owner import admit
    p4=admit(os.environ,source,run)
    if p4!=c.get("p4_native_release"):raise ValueError("P4_NATIVE_CONFIG")
    from smartdish_mvp_i3_live_route import admit_native as i3_admit,require_binary
    i3=i3_admit(os.environ,source,run)
    if i3!=c.get("mvp_i3_native_release"):raise ValueError("MVP_I3_NATIVE_CONFIG")
    native_args=None
    if i3 is not None:
        if p4 is not None or p3_arm is not None or not owner or not a.nominal_transition_shadow or a.preaccept_shadow or projection is None:raise ValueError("MVP_I3_NATIVE_SCOPE")
        root=a.config.resolve().parent.parent.parent
        binary=require_binary(root/"native_ingress/p4_native_ingress",i3)
        nd=a.safety_out/"native_ingress";nd.mkdir()
        native_args=dict(binary=binary,out=nd,session=int(hashlib.sha256(run.encode()).hexdigest()[:16],16),prefix="",mvp_release=i3)
    elif p4 and p4["mode"]=="B_NATIVE":
        root=a.config.resolve().parent.parent.parent
        binary=root/"native_ingress/p4_native_ingress"
        if not binary.is_file() or binary.is_symlink():raise ValueError("P4_NATIVE_BINARY")
        nd=a.safety_out/"native_ingress";nd.mkdir()
        native_args=dict(binary=binary,out=nd,session=int(hashlib.sha256(run.encode()).hexdigest()[:16],16),prefix="",owner_release=p4)
    observer=LiveSafetyInputs(node,geom,sources,source,run,contact_projection=projection,retry_original_pairs=retry_from_manifest(manifest),p3_arm=p3_arm,native_diagnostic=native_args)
    inbox=IdentityInbox(source,run,observer.bind,observer.close_goal)
    pre=None
    if a.preaccept_shadow:
        from smartdish_e_arch_preaccept_channel import RequestObservation,CHANNEL
        pre=RequestObservation(source,run,geom,lambda active:setattr(observer.state,"active",active))
    sent=0;lost=0;last=0.;last_beat=0.;last_id=None;latch=FaultLatch();immediate_fault_beats=0;seed=None
    last_idle=None;previous_stop=None;nominal_seed=None
    def drain():
        nonlocal seed,last_idle,previous_stop,nominal_seed
        for _ in range(16):
            try:b=sock.recv(MAX_PACKET+1)
            except BlockingIOError:break
            if not b or len(b)>MAX_PACKET:
                inbox.fault=inbox.fault or "ARCH_CHANNEL_PACKET_SIZE";continue
            try:row=json.loads(b)
            except (ValueError,UnicodeError):
                inbox.fault=inbox.fault or "ARCH_CHANNEL_JSON";continue
            t=time.monotonic_ns()
            if pre is not None and isinstance(row,dict) and row.get("channel")==CHANNEL:
                pre.receive(row,t);continue
            ok=inbox.receive(row,t)
            if a.nominal_transition_shadow and ok:
                if row["kind"]=="accepted":
                    nominal_seed=seed_idle_transition(observer.registration,row,t,previous_stop,last_idle)
                    last_idle=None;previous_stop=None
                elif row["kind"]=="stop_verified":
                    previous_stop=inbox.rows[-1];last_idle=None;nominal_seed=None
            if pre is not None and ok:
                if row["kind"]=="accepted":
                    if pre.accepted(row,t):seed=pre.handoff_registration(row,t,observer.registration)
                elif row["kind"]=="stop_verified":pre.close(row,t);seed=None
    from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
    executor=None;native_error=None
    try:
        executor=PersistentSafetyExecutor(node)
        if observer.native_input:
            ing=observer.native_input;deadline=time.monotonic()+10
            while not (ing.out/"ready").exists():
                if ing.child.poll() is not None or time.monotonic()>deadline:raise RuntimeError("P4_NATIVE_READY")
                time.sleep(.02)
            ing.start()
            if i3 is not None:
                from smartdish_mvp_i3_replay import startup_settle
                elapsed=startup_settle(ing.drain)
                (ing.out/"startup_settle.json").write_text(json.dumps(dict(scope=i3["scope"],source_sha=source,run_id=run,elapsed_s=elapsed,depth=16)))
        (a.tf_out/"ready.json").write_text(json.dumps(dict(scope="SHADOW",robot="waffle_pi",safety_inputs=True)))
        while not stop:
            drain()
            observer.drain_native()
            executor.spin_once(timeout_sec=.002 if observer.native_input else .02)
            observer.drain_native()
            if observer.native_input and observer.native_input.reader.fault:raise RuntimeError(observer.native_input.reader.fault)
            now=time.monotonic()
            if now-last<.05:continue
            row=observer.snapshot();last=now
            row["identity_channel_fault"]=inbox.fault
            r=row["registration_candidate"];faults=list(row["verdict"]["faults_or_missing"])
            if r and r["status"]=="RECENT_ORIGINAL_TF_PENDING" and row["verdict"]["checks"]["ACTUAL_MOVING_REGISTRATION"]["status"]=="MISSING":
                faults=[x for x in faults if x!="ACTUAL_MOVING_REGISTRATION"]
            if inbox.fault:faults.append("ARCH_SAFETY_IDENTITY_CHANNEL")
            if r and r["status"] not in ("EXACT_CURRENT","RECENT_ORIGINAL_TF_PENDING"):faults.append("ARCH_REGISTRATION_CANDIDATE_UNPROVEN")
            if pre is not None:
                prepared=pre.sample(row)
                row["preaccept_receipt"]=prepared
                row["registration_handoff"]=seed
                if row["identity"] is not None:faults.extend(x for x in pre.faults if x not in faults)
                if prepared is not None:
                    try:send(sock,prepared);pre.note_sent(prepared,row)
                    except (OSError,ValueError,RuntimeError):pre.lost+=1;pre.fail("PREACCEPT_CHANNEL_SEND_LOST",time.monotonic_ns(),row["health_seq"])
            row["candidate_faults"]=faults
            new_fault=latch.observe(row)
            row.update(latch.fields())
            row["candidate_scope"]="SHADOW_COMPARISON_ONLY_NOT_MOTION_AUTHORIZATION"
            if a.nominal_transition_shadow:
                row["nominal_registration_handoff"]=nominal_seed
                if row["identity"] is None:last_idle=row
            writer.offer(row)
            if startup:
                startup=not safety_publish(a.safety_out/"startup_data.json",row,writer)
            if heartbeat_due(now,last_beat,row["identity"],last_id,new_fault):
                if new_fault:immediate_fault_beats+=1
                h=dict(source_sha=source,run_id=run,identity=row["identity"],health_seq=row["health_seq"],
                    steady_ns=round(row["steady_s"]*1e9),candidate_faults=latch.heartbeat_faults(faults),
                    instant_candidate_faults=faults,**latch.fields(),
                    registration_status=r["status"] if r else None,writer_dropped=writer.dropped,
                    writer_error=writer.error,motion_authorization="NONE")
                try:send(sock,h);sent+=1
                except (OSError,ValueError,RuntimeError):lost+=1
                last_beat=now;last_id=row["identity"]
        drain()
    finally:
        try:
            if observer.native_input:
                try:observer.native_input.close(None)
                except Exception as exc:
                    native_error=repr(exc);observer.state.fault("ARCH_NATIVE_INGRESS_TERMINAL")
                finally:observer.native_input.abort()
                (a.safety_out/"native_terminal.json").write_text(json.dumps(dict(error=native_error,accepted=observer.native_input.reader.sequence,fault=observer.native_input.reader.fault,source_sha=source,run_id=run)))
            r=writer.close()
            (a.safety_out/"identity_events.json").write_text(json.dumps(inbox.receipt(),indent=2)+"\n")
            (a.safety_out/"heartbeat_sent.json").write_text(json.dumps(dict(source_sha=source,run_id=run,
                sent=sent,lost=lost,immediate_fault_beats=immediate_fault_beats,**latch.fields(),motion_authorization="NONE"),indent=2)+"\n")
            (a.safety_out/"cm_lease.json").write_text(json.dumps(list(observer.cm_rows),indent=2)+"\n")
            if pre is not None:(a.safety_out/"preaccept_events.json").write_text(json.dumps(pre.receipt(),indent=2)+"\n")
            projection_complete=True
            if projection is not None:
                pr=projection.receipt(source,run,observer.state.contact_counts)
                (a.safety_out/"contact_projection_receipt.json").write_text(json.dumps(pr,indent=2)+"\n")
                projection_complete=pr["complete"]
        finally:
            try:
                if executor is not None:executor.close()
            finally:
                try:node.destroy_node()
                finally:
                    try:rclpy.shutdown()
                    finally:sock.close()
    return 0 if native_error is None and projection_complete and r["complete"] and not inbox.fault and inbox.active is None and lost==0 and (pre is None or (pre.phase=="IDLE" and pre.lost==0)) else 1
if __name__=="__main__":raise SystemExit(main())
