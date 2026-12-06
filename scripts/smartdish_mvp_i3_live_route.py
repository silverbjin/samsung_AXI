"""Exact combined I3-C/I4 OFF route admission. No new control authority."""
import json,os,subprocess
from pathlib import Path
from smartdish_mvp_i3_live_no_goal import HEX40,HEX64,RUN,require_binary
from smartdish_mvp_i3_live_admission import prepare,LEDGER,COMBINED,PARITY_RESULT
FLAG="SMARTDISH_MVP_I3_LIVE_ROUTE"
SCOPE="MVP_I3_C_I4_INTEGRATED_GUI_OFF_ROUTE_DIAGNOSTIC_ONLY"
STATIONARY="c1c2a01e0b7cfe83cb8686aed8d87824ff7e29bf94cc38b99be9cd375e9737e5"
STATIONARY_SOURCE="696198a0ae9a6ab5ce0b195ca0665322162f8159"
FORBIDDEN=("SMARTDISH_MVP_I3_LIVE_NO_GOAL","SMARTDISH_MVP_I3_DIAGNOSTIC_DEPTH","SMARTDISH_QW_P3_PHASE","SMARTDISH_P4_NATIVE_MODE","SMARTDISH_P4_NATIVE_RELEASE","SMARTDISH_QW_P4_FACTOR","SMARTDISH_QW_P3_ARM","SMARTDISH_QW_P3_RELEASE_JOIN")
def need(ok,why):
    if not ok:raise ValueError("MVP_I3_ROUTE_"+why)
def requested(env):
    if FLAG not in env:return False
    from smartdish_mvp_owner_ecm_diag import OPT_FLAGS
    need(env[FLAG]=="1" and env.get("SMARTDISH_E_MVP_OWNER_ECM_DIAG")=="1" and env.get("SMARTDISH_E_SENTINELX_DEV_OFF")=="1" and env.get("SMARTDISH_E_SENTINELX_OFF_PROFILE")=="MVP_LIGHT_INTEGRATED" and not any(env.get(k) for k in FORBIDDEN) and all(env.get(k)==v for k,v in OPT_FLAGS.items()),"FLAG")
    return True
def check_release(row,ledger,prior,pin,run,parent):
    from smartdish_mvp_owner_ecm_diag import OPT_FLAGS
    need(HEX40.fullmatch(pin or "") and HEX40.fullmatch(parent or "") and pin!=parent and RUN.fullmatch(run or ""),"ID")
    need(row["tested_source_sha"]==parent and row["run_id"]==run and row["scope"]==SCOPE and row["status"]=="COMPONENT_QUALIFIED_EXPLICIT_DIAGNOSTIC_ONLY","RELEASE")
    need(row["component_conclusion"]=="success" and row["component_artifact_verified"] is True and type(row["component_run"]) is int and row["component_run"]>0 and HEX64.fullmatch(row["component_receipt_sha256"]),"CI")
    need(row["local_dispatch_authorized"] is True and row["product_acceptance"] is False and row["owner_acceptance"]=="HOLD" and row["strict_b"]=="NOT_RUN" and row.get("i2_mppi") is None and row.get("ecm_comparison") is None,"AUTHORITY")
    need(row["sentinelx_profile"]=="MVP_LIGHT_INTEGRATED" and row["optimization_flags"]==OPT_FLAGS and type(row["mppi_batch"]) is int and row["mppi_batch"]==1500 and row["native_ingress"]=="B_NATIVE_DEPTH16" and row["odom_boundary"]=="I1_SHARED_ORIGINAL_ODOM","PROFILE")
    s=row["i3_route"];need(set(s)=={"claim_id","stationary_review_sha256","isolated_review_sha256","offline_parity_sha256","native_binary_sha256","depth","settle_s","detailed_ecm","teardown_policy"},"SPEC")
    need(s["stationary_review_sha256"]==STATIONARY and s["isolated_review_sha256"]==prior["isolated_review_sha256"]==COMBINED and s["offline_parity_sha256"]==prior["offline_parity_sha256"]==PARITY_RESULT and HEX64.fullmatch(s["native_binary_sha256"]) and type(s["depth"]) is int and s["depth"]==16 and s["settle_s"]==.25 and s["detailed_ecm"] is True and s["teardown_policy"]=="OWNER_20261205_GAZEBO_TEARDOWN_DIAGNOSTIC_ONLY","PRIOR")
    p=ledger["integrated_profile"];a=p["i3_preparation"]["stationary_wiring"]["actual"]
    i5=row.get("i5_server_probe")
    if i5 is not None:
        from smartdish_mvp_i5_full_owner_probe import check_probe_release
        check_probe_release(i5,ledger,row,parent,run)
    expected_native="LIVE_ROUTE_DIAGNOSTIC_PASS" if i5 is not None else "STATIONARY_LIVE_PASS_FULL_ROUTE_PENDING"
    need(p["native_ingress"]==expected_native and a["source_sha"]==STATIONARY_SOURCE and a["independent_review_sha256"]==STATIONARY and a["decision"]=="STATIONARY_LIVE_PASS" and a["teardown"]["pass_gate"] is True and a["product_acceptance"] is False and a["activation"]["received"]==a["activation"]["committed"]==a["activation"]["accepted"]==45934 and a["activation"]["depth"]==16 and a["activation"]["mppi_batch"]==1500,"STATIONARY")
    need(ledger["policy"]["gazebo_teardown"]=="OWNER_20261205_DIAGNOSTIC_ONLY_KEEP_OTHER_GATES","POLICY")
    c=ledger["next"]["claim"]
    need(ledger["next"]["status"]=="MVP_I3_C_I4_ROUTE_CLAIMED" and ledger["next"]["job"] is None and c["id"]==s["claim_id"] and c["scope"]==SCOPE and c["run_id"]==run and c["tested_source_sha"]==parent and c["product_acceptance"] is False,"CLAIM")
    result=dict(scope=SCOPE,mode="B_NATIVE",source_sha=pin,run_id=run,tested_source_sha=parent,claim_id=s["claim_id"],depth=16,settle_s=.25,mppi_batch=1500,native_binary_sha256=s["native_binary_sha256"],detailed_ecm=True,product_acceptance=False,motion_authorization="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY")
    from smartdish_mvp_step2ms_contract import selected,STEP
    if selected(row,c):
        need(i5 is not None,"STEP2MS_NO_PROBE")
        result["physics_step_ns"]=STEP
    from smartdish_mvp_bridge_split import selected as bridge_selected,SCOPE as BRIDGE_SCOPE
    if bridge_selected(row,c):result["bridge_partition"]=BRIDGE_SCOPE
    if i5 is not None:result["i5_server_probe"]=i5
    if c.get("diagnostic_scope") in ("D02_STOP_ODOM_RELIABLE_ONLY","D03_STOP_ODOM_RELIABLE_REPEAT"):
        need(i5 is not None and i5.get("collision_detector")=="bullet" and c.get("stop_odom_reliability")=="RELIABLE","D02_SCOPE")
        result["dds_stop_reliable"]=True
    if c.get("diagnostic_scope")=="I5_ODE_MATCHED_RELIABLE_STOP":
        from smartdish_mvp_i5_full_owner_probe import ODE_MATCHED_SPEC
        need(i5==ODE_MATCHED_SPEC and c.get("stop_odom_reliability")=="RELIABLE","ODE_MATCHED_SCOPE")
        result["dds_stop_reliable"]=True
    if c.get("diagnostic_scope")=="P00_BULLET_NATIVE_PRODUCT_QA":
        from smartdish_mvp_i5_full_owner_probe import P00_SPEC
        need(i5==P00_SPEC and c.get("stop_odom_reliability")=="RELIABLE","P00_SCOPE")
        result["dds_stop_reliable"]=True
        if c.get("stop_odom_history_depth") is not None:result["stop_odom_history_depth"]=c["stop_odom_history_depth"]
        if c.get("p01_contact_native") is True:result["p01_contact_native"]=True
        if "p01_odom_writer_depth" in c:result["p01_odom_writer_depth"]=c["p01_odom_writer_depth"]
        if "p02_solver_affinity" in c:result["p02_solver_affinity"]=c["p02_solver_affinity"]
        if c.get("p03_nav_composition") is True:result["p03_nav_composition"]=True
        if c.get("p04_launch_partition") is True:result["p04_launch_partition"]=True
        if "p05_solver_mask" in c:result["p05_solver_mask"]=c["p05_solver_mask"]
    return result
def admit(env,pin,run,root=None):
    if not requested(env):return None
    need(os.geteuid()!=0 and env.get("SMARTDISH_E_SOURCE_SHA")==pin==env.get("SMARTDISH_E_OWNER_RELEASE_SHA") and env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")==run==env.get("SMARTDISH_E_DIAGNOSTIC_RUN_ID") and env.get("GZ_PARTITION")=="smartdish_a04_owner_"+run,"ENV_ID")
    domain=env.get("ROS_DOMAIN_ID","")
    need(env.get("SMARTDISH_E_MODEL_MODE")=="off" and env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and bool(env.get("WSL_DISTRO_NAME")) and env.get("CI")!="true" and domain.isdecimal() and 80<=int(domain)<=179 and env.get("SMARTDISH_E_OWNER_CONSENT")=="YES-E-OFF-TEST-GO","ENV_SCOPE")
    from smartdish_mvp_owner_ecm_diag import RELEASE
    root=Path(root or Path(__file__).resolve().parents[1])
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=10).strip()
    need(git("rev-parse","HEAD")==pin and not git("status","--porcelain","--untracked-files=no"),"PIN")
    parent=git("rev-parse","HEAD^")
    need(set(git("diff","--name-only","HEAD^","HEAD").splitlines())<={RELEASE,LEDGER},"DIFF")
    path=root/RELEASE;need(path.is_file() and not path.is_symlink(),"FILE")
    return check_release(json.loads(path.read_bytes()),json.loads((root/LEDGER).read_bytes()),prepare(root),pin,run,parent)
def admit_native(env,pin,run,root=None):
    from smartdish_mvp_off_acceptance_profile import selected as formal,admit as formal_admit
    if formal(env):return formal_admit(env,pin,run,root)
    if FLAG in env:return admit(env,pin,run,root)
    from smartdish_mvp_i3_live_no_goal import admit as stationary
    return stationary(env,pin,run,root)


def apply_p01_odom_writer(bridge,route):
    """Single-topic diagnostic overlay; never changes reader or safety limits."""
    if not route or "p01_odom_writer_depth" not in route:return None
    need(route.get("p01_contact_native") is True and route.get("stop_odom_history_depth")==32 and route.get("dds_stop_reliable") is True and type(route["p01_odom_writer_depth"]) is int and route["p01_odom_writer_depth"]==64,"D06_SCOPE")
    rows=[x for x in bridge if x.get("ros_topic_name")=="/odom"]
    need(len(rows)==1,"D06_ODOM_TOPIC")
    row=rows[0]
    need(row.get("ros_type_name")=="nav_msgs/msg/Odometry" and row.get("direction")=="GZ_TO_ROS" and "publisher_queue" not in row and "qos_profile" not in row,"D06_ORIGINAL")
    row["publisher_queue"]=64
    return dict(scope="P01_D06_ODOM_WRITER_HISTORY_ONLY",requested_depth=64,prior_default_depth=10,reader_depth=32,root_cause="UNPROVEN",product_acceptance=False)
