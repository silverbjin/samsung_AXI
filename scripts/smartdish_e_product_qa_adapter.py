"""Independent E artifact reader using B actual physical replay and raw stop evidence.
No ROS or A control imports. Never use historical A session IDs for E.
"""
import argparse,hashlib,json,math,re,shutil,tarfile,tempfile
from pathlib import Path
from PIL import Image
import smartdish_b_product_evidence_qa as b
from smartdish_e_product_odom import audit,ns,MAX_GAP_NS,PROFILE
from smartdish_e_product_mode import audit_mode,no_ai_session,OFF_QA,OWNER_OFF_QA

def need(ok,reason):b.need(ok,reason)
def sha(p):return b.sha(p)
def js(p):return b.js(p)
def lines(p):return [json.loads(x) for x in Path(p).open()]
def one(values,reason):
    need(len(values)==1,reason)
    return values[0]

def intake(tar,sidecar,dst):
    """Original TAR + sidecar + exact full internal hash index; bounded safe extraction."""
    digest=sha(tar)
    need(Path(sidecar).read_text().split()[0]==digest,"E_TAR_SHA")
    seen=set();total=0
    with tarfile.open(tar,"r:gz") as archive:
        for m in archive:
            need(b.safe_name(m.name) and m.name not in seen and (m.isfile() or m.isdir()) and not m.issparse(),"E_TAR_MEMBER")
            need(m.name.split("/")[0]=="a04_live","E_TAR_ROOT")
            seen.add(m.name);total+=m.size
            need(total<1_000_000_000 and len(seen)<3000 and m.size<=400_000_000,"E_TAR_LIMIT")
            p=Path(dst)/m.name
            if m.isdir():p.mkdir(parents=True,exist_ok=True)
            else:
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open("xb") as f:shutil.copyfileobj(archive.extractfile(m),f)
                need(p.stat().st_size==m.size,"E_TAR_MEMBER_SIZE")
    root=Path(dst)/"a04_live";index={}
    for line in (root/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1);n=n.removeprefix("./")
        need(b.safe_name(n) and n not in index and re.fullmatch("[0-9a-f]{64}",h),"E_INDEX")
        need(sha(root/n)==h,"E_INTERNAL_SHA")
        index[n]=h
    actual={x.relative_to(root).as_posix() for x in root.rglob("*") if x.is_file()}-{"SHA256SUMS"}
    need(set(index)==actual,"E_INDEX_SET")
    return root,dict(tar_sha256=digest,internal_files=len(index))

def wait_review(odom,d_events,rid):
    """D publishes repeated countdown status; use first actual entry, not last heartbeat."""
    d_events=[r for r in d_events if r["body"].get("request_id")==rid]
    need(all(x["steady_ns"]<=y["steady_ns"] for x,y in zip(d_events,d_events[1:])),"D_EVENT_ORDER")
    results=[]
    for waiting,operation,duration in (("WAIT_LOADING","LOAD",10),("WAIT_UNLOADING","UNLOAD",5)):
        starts=[r for r in d_events if r["topic"]=="/collection/status" and r["body"].get("state")==waiting]
        end=one([r for r in d_events if r["topic"]=="/collection/dish_transfer_request" and r["body"].get("operation")==operation],"D_TRANSFER_REQUEST_COUNT")
        need(starts,"D_WAIT_STATE_MISSING")
        a,z=starts[0]["steady_ns"],end["steady_ns"]
        need(all(a<=r["steady_ns"]<=z for r in starts) and z-a>=duration*10**9,"D_WAIT_TOO_SHORT")
        # No intervening other state before the expected LOADING/UNLOADING transition.
        states=[r["body"]["state"] for r in d_events if a<=r["steady_ns"]<=z and r["topic"]=="/collection/status"]
        need(states[-1]==("LOADING" if operation=="LOAD" else "UNLOADING") and set(states[:-1])=={waiting},"D_WAIT_STATE_ORDER")
        samples=[r for r in odom if not r["duplicate"] and r["steady_ns"]<=z]
        before=[i for i,r in enumerate(samples) if r["steady_ns"]<=a]
        need(before,"WAIT_ODOM_START_MISSING")
        window=samples[before[-1]:]
        need(a-window[0]["steady_ns"]<=MAX_GAP_NS and z-window[-1]["steady_ns"]<=MAX_GAP_NS and
             all(0<y["steady_ns"]-x["steady_ns"]<=MAX_GAP_NS for x,y in zip(window,window[1:])) and
             all(math.hypot(*r["linear"])<=.01 and math.hypot(*r["angular"])<=.02 for r in window),"B_WAIT_RAW_CONTINUITY")
        results.append(dict(operation=operation,wait_s=(z-a)/1e9,start_ns=a,steady_ns=z,request=end["body"],samples=len(window),status_heartbeats=len(starts)))
    return results

def capture_review(p,load,cap,ai,c,*,owner=False,fixture=False,ci_fixture=False):
    keys=("request_id","stack_id","transfer_id","capture_id","image_stamp_ns","rgb_sha256")
    need(all(cap[k]==ai[k]==c["request"][k] for k in keys),"CAPTURE_AI_ID")
    need(cap["request_id"]==load["request_id"] and cap["stack_id"]==load["stack_id"] and cap["transfer_id"]==load["transfer_id"],"CAPTURE_LOAD_ID")
    need(cap["status"]=="ACK" and cap["frame_id"]=="smartdish_tray_optical" and ai["inference_ok"] is True,"CAPTURE_AI_STATUS")
    b.check_rgb_order(cap["image_stamp_ns"],load["event_sim_ns"])
    directory=p/"product_receipts/captures"/hashlib.sha256(cap["capture_id"].encode()).hexdigest()
    rec=js(directory/"receipt.json")
    need(sha(directory/"receipt.json")==cap["receipt_sha256"] and rec["result"]=={k:v for k,v in cap.items() if k!="receipt_sha256"} and rec["load_receipt_sha256"]==load["receipt_sha256"],"CAPTURE_RECEIPT")
    packed=(directory/"frame.rgb").read_bytes();predict=(p/"c_input.rgb").read_bytes()
    need(len(packed)==640*480*3 and predict==packed and hashlib.sha256(predict).hexdigest()==cap["rgb_sha256"]==c["rgb_sha256"],"C_RGB_INPUT")
    with Image.open(directory/"frame.png") as image:need(image.mode=="RGB" and image.size==(640,480) and image.tobytes()==packed,"CAPTURE_PNG")
    need(sha(directory/"frame.png")==rec["png_sha256"],"PNG_SHA")
    raw=(p/"c_input_ros_bytes.bin").read_bytes();m=c["raw_metadata"]
    need(m["image_stamp_ns"]==cap["image_stamp_ns"] and m["frame_id"]==cap["frame_id"] and m["width"]==640 and m["height"]==480 and m["encoding"] in ("rgb8","bgr8") and m["step"]>=1920 and m["is_bigendian"] in (0,1) and len(raw)==m["step"]*480,"ROS_RAW_METADATA")
    need(hashlib.sha256(raw).hexdigest()==c["raw_sha256"],"ROS_RAW_SHA")
    canonical=b"".join(raw[i*m["step"]:i*m["step"]+1920] for i in range(480))
    if m["encoding"]=="bgr8":
        q=bytearray(canonical);q[0::3],q[2::3]=canonical[2::3],canonical[0::3];canonical=bytes(q)
    need(canonical==predict,"ROS_RAW_CANONICAL")
    need(c["invocation_count"]==1 and c["model_version"]==ai["model_version"],"C_INVOCATION_COUNT")
    # CI is explicitly an inference double; no private model claim or product model authorization.
    if fixture or ci_fixture:
        from smartdish_e_product_owner_scope import fixture_receipt,ci_fixture_receipt
        check=ci_fixture_receipt if ci_fixture else fixture_receipt
        need(check(c) and check(js(p/"owner_c_loaded.json"),c["checkpoint_sha256"],loaded=True),"FIXTURE_MODEL_SCOPE")
        need(c["prediction"]=={"status":ai["raw_status"],"confidence":ai["raw_confidence"]} and ai["raw_status"]=="UNSTABLE" and abs(ai["raw_confidence"]-.75)<1e-5,"FIXTURE_ACTUAL_FORWARD")
    elif owner:
        from smartdish_e_product_owner_scope import model_receipt,loaded_receipt
        need(model_receipt(c) and loaded_receipt(js(p/"owner_c_loaded.json")),"OWNER_MODEL_SCOPE")
        need(c["prediction"]=={"status":ai["raw_status"],"confidence":ai["raw_confidence"]},"OWNER_ACTUAL_PREDICTION")
    else:
        need(c["scope"]=="CI_DOUBLE_NOT_ACTUAL_MODEL" and c["private_model_loaded"] is False and c["model_version"]=="CI_DOUBLE_PRODUCT_E","CI_MODEL_SCOPE")
    result=dict(scope=c["scope"],rgb_sha256=cap["rgb_sha256"],capture_id=cap["capture_id"],model_version=c["model_version"])
    if owner or fixture or ci_fixture:result.update(checkpoint_sha256=c["checkpoint_sha256"],prediction=c["prediction"],general_product_approved=False)
    return result

def review_ci_runtime(root,source,run):
    d=root/"ci_runtime"
    index={}
    for line in (d/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1)
        need(re.fullmatch("[0-9a-f]{64}",h) and n not in index,"E_CI_RUNTIME_INDEX")
        index[n]=h
    need(set(index)=={"runtime.tar.gz","image_id.txt","base_ref.txt","packages.tsv","source_sha.txt","run_id.txt"},"E_CI_RUNTIME_INDEX_SET")
    for n,h in index.items():
        if n!="runtime.tar.gz":need(sha(d/n)==h,"E_CI_RUNTIME_METADATA_HASH")
    image=(d/"image_id.txt").read_text().strip()
    base=(d/"base_ref.txt").read_text().strip()
    need(re.fullmatch("sha256:[0-9a-f]{64}",image) and base=="ros:jazzy-ros-base-noble@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"
         and (d/"source_sha.txt").read_text().strip()==source and (d/"run_id.txt").read_text().strip()==str(run)
         and (d/"packages.tsv").stat().st_size>0,"E_CI_RUNTIME_ID")
    # Runtime archive is checked and loaded by each real cold runner; metadata
    # is joined against the independent preparation artifact by the QA workflow.
    return dict(image_id=image,base_ref=base,archive_sha256=index["runtime.tar.gz"],
                packages_sha256=index["packages.tsv"],manifest_sha256=sha(d/"SHA256SUMS"))

def review_recovery(p,e):
    from xml.etree import ElementTree as ET
    c=e["nav_recovery_policy"];live=e["live_nav_recovery_policy"];static=p/"static"
    need(c==js(static/"nav_recovery_manifest.json") and c["policy"]=="E_BASELINE_MPPI_NO_BACKUP_PROGRESS_RADIUS"
         and c["backup_removed"] is True,"E_NAV_RECOVERY_SCOPE")
    original=static/"nav_recovery.original.xml";generated=static/"nav_recovery.safe.xml"
    need(sha(original)==c["original_sha256"] and sha(generated)==c["generated_sha256"]==live["bt_sha256"]
         and live["bt_path"]==c["generated_path"],"E_NAV_RECOVERY_HASH")
    root=ET.parse(original).getroot()
    hits=[(parent,ch) for parent in root.iter() for ch in parent if ch.tag=="BackUp"]
    need(len(hits)==1 and hits[0][0].tag=="RoundRobin" and hits[0][0].get("name")=="RecoveryActions","E_BT_ORIGINAL_STRUCTURE")
    hits[0][0].remove(hits[0][1])
    need(ET.tostring(root)==ET.tostring(ET.parse(generated).getroot()),"E_BT_UNREVIEWED_CHANGE")
    expected={"FollowPath.GoalCritic.threshold_to_consider":1.4,"FollowPath.PathFollowCritic.threshold_to_consider":1.4,
              "FollowPath.GoalAngleCritic.threshold_to_consider":.5,"FollowPath.PathAngleCritic.threshold_to_consider":.5,
              "FollowPath.PreferForwardCritic.threshold_to_consider":.5,"progress_checker.required_movement_radius":.20,
              "progress_checker.movement_time_allowance":10.,"general_goal_checker.xy_goal_tolerance":.25,
              "general_goal_checker.yaw_goal_tolerance":.25}
    need(live["controller"]==c["expected_controller_params"]==expected,"E_RECOVERY_CONTROLLER_PARAMS")
    return dict(policy=c["policy"],bt_sha256=c["generated_sha256"],controller=expected)

def review_startup(p,e,source,run):
    c=e["navigation_startup_control"]
    need(c["source_sha"]==source and c["run_id"]==run and c["policy"]=="E_EXPLICIT_NAV_STARTUP_ONCE"
         and c["outcome"]=="STARTUP_ACK" and c["startup_calls"]==1
         and c["before_start"]["status"]=="RESPONSE" and c["before_start"]["success"] is False
         and c["startup_response"]["status"]=="RESPONSE" and c["startup_response"]["success"] is True
         and c["discovery_dwell_s"]>=1. and all(c["discovery_last"]["flags"].values())
         and all(c["post_start_ready"].values()),"E_EXPLICIT_STARTUP_RECEIPT")
    managed={"controller_server","smoother_server","planner_server","route_server","behavior_server",
             "velocity_smoother","collision_monitor","bt_navigator","waypoint_follower","docking_server"}
    flags=c["discovery_last"]["flags"]
    need(set(c["managed_nodes"])==managed and len(c["managed_nodes"])==len(managed)
         and all(flags.get("/"+n+"/"+v) is True for n in managed for v in ("get_state","change_state")),
         "E_STARTUP_SERVICE_GRAPH")
    o=js(p/"manager_postcheck_odom.json");r=o["receipt"];rows=o["callbacks"]
    need(o["source_sha"]==source and o["run_id"]==run and r==e["manager_postcheck_stop"]
         and r["outcome"]=="VERIFIED" and r["odom_trace_count"]==len(rows),"E_STARTUP_STOP_ID")
    start=last=last_stamp=None
    accepted=[]
    for row in rows:
        if row["duplicate"]:
            need(last_stamp is None or row["sim_ns"]==last_stamp,"E_STARTUP_DUPLICATE")
            continue
        t=row["received_at"];stamp=row["sim_ns"];twist=row["twist"]
        need(type(stamp) is int and stamp>=0 and math.isfinite(t) and len(twist)==6
             and all(isinstance(v,(int,float)) and math.isfinite(v) for v in twist)
             and (last is None or (t>last and stamp>last_stamp)),"E_STARTUP_ODOM_ORDER")
        if last is not None and t-last>.3:start=None
        if math.hypot(*twist[:3])<=.01 and math.hypot(*twist[3:])<=.02:
            if start is None:start=t
        else:start=None
        last=t;last_stamp=stamp;accepted.append(t)
    need(start is not None and last is not None,"E_STARTUP_STOP_MISSING")
    first=next((t for t in accepted if t>=max(start,r["gate_started_s"])),None)
    need(first is not None and r["postcheck_first_sample_s"]==first,"E_STARTUP_FIRST_SAMPLE")
    dwell=last-first;checked=r["last"]["steady_s"]
    need(dwell+1e-9>=1. and 0<=checked-last<=.3 and checked<=r["deadline_s"]
         and abs(dwell-r["postcheck_dwell_s"])<=1e-6 and r["last"]["last_at"]==last,
         "E_STARTUP_RAW_STOP_UNPROVEN")
    return dict(startup_calls=1,discovery_dwell_s=c["discovery_dwell_s"],postcheck_dwell_s=dwell,odom_callbacks=len(rows))

def review(root,repo,out,source,run,*,owner=False,fixture=False,ci_fixture=False,ai_off=False,owner_off=False):
    need(sum(map(bool,(owner,fixture,ci_fixture,ai_off)))<=1 and (not owner_off or ai_off),"E_QA_SCOPE_CONFLICT")
    root=Path(root);p=root/"session";out=Path(out);out.mkdir(parents=True,exist_ok=True)
    e=js(p/"evidence.json");b.require_session(e,source,run);audit_mode(e,ai_off,owner_off=owner_off)
    from smartdish_e_perf_runtime_binding import verify_archive
    verify_archive(e,repo,source,run,ai_off)
    from smartdish_mvp_off_acceptance_qa import formal as formal_profile,review_identity,strict_physics
    formal=formal_profile(e)
    if formal:
        need(owner_off and ai_off and not owner and not fixture and not ci_fixture,"E_FORMAL_OFF_SCOPE")
        review_identity(root,repo,e,source,run)
    cold_slot=None
    if (root/"cold_slot.txt").exists():
        cold_slot=(root/"cold_slot.txt").read_text().strip()
        need(not owner and not fixture and not ci_fixture and not ai_off and cold_slot in ("1","2","3") and e.get("cold_slot")==cold_slot,"E_COLD_SLOT_IDENTITY")
    need((root/"source_sha.txt").read_text().strip()==source and (root/"upstream_sha.txt").read_text().strip()==b.UPSTREAM,"E_SOURCE_PIN")
    if ci_fixture:
        from smartdish_e_product_owner_scope import CI_FIXTURE_SCOPE,CI_FIXTURE_SESSION,CI_FIXTURE_VERDICT
        need(e["scope"]==CI_FIXTURE_SESSION and e["verdict"]==CI_FIXTURE_VERDICT and e["first_error"] is None and
             e["private_model_loaded"] is False and e["synthetic_model_loaded"] is True and
             e["model_performance_pass"] is False and e["owner_acceptance"]=="NOT_APPLICABLE_CI_SYNTHETIC" and e["test4_opened"] is False,"CI_FIXTURE_SESSION_SCOPE")
        pre=js(root/"model_preflight.json")
        need(pre["scope"]==CI_FIXTURE_SCOPE and pre["checkpoint_sha256"]==e["checkpoint_sha256"] and pre["private_model_loaded"] is False and pre["model_performance_pass"] is False,"CI_FIXTURE_GENERATION_RECEIPT")
        need(e["moving"]["ci_c_exit"]=={"exit":0,"clean":True},"CI_FIXTURE_C_EXIT")
        sup=js(root/"supervisor.json")
        need(sup["process_exit"]==0 and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"],"CI_FIXTURE_SUPERVISOR")
        runtime=js(root/"ci_fixture_runtime.json")
        need(runtime["source_sha"]==source and str(runtime["run_id"])==str(run) and runtime["base_ref"]=="ros:jazzy-ros-base-noble@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6" and runtime["packages_sha256"]==sha(root/"ci_fixture_packages.tsv") and runtime["pip_sha256"]==sha(root/"ci_fixture_pip.txt"),"CI_FIXTURE_RUNTIME")
    elif fixture:
        from smartdish_e_product_owner_scope import FIXTURE_SCOPE,FIXTURE_SESSION,FIXTURE_VERDICT,CI_L2_PIN
        need(e["scope"]==FIXTURE_SESSION and e["verdict"]==FIXTURE_VERDICT and e["first_error"] is None and e["private_model_loaded"] is False and e["synthetic_model_loaded"] is True and e["model_performance_pass"] is False and e["owner_acceptance"]=="NOT_APPLICABLE_SYNTHETIC" and e["test4_opened"] is False and e["owner_l2_baseline"]==CI_L2_PIN,"FIXTURE_SESSION_SCOPE")
        pre=js(root/"model_preflight.json");need(pre["scope"]==FIXTURE_SCOPE and pre["checkpoint_sha256"]==e["checkpoint_sha256"] and pre["private_model_loaded"] is False and pre["model_performance_pass"] is False,"FIXTURE_GENERATION_RECEIPT")
        need(e["moving"]["owner_c_exit"]=={"exit":0,"clean":True},"FIXTURE_C_EXIT")
        sup=js(root/"supervisor.json");need(sup["process_exit"]==0 and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"],"FIXTURE_SUPERVISOR")
    elif owner:
        from smartdish_e_product_owner_scope import OWNER_SCOPE,OWNER_VERDICT,MODEL_SHA,CI_L2_PIN
        need(e["scope"]==OWNER_SCOPE and e["verdict"]==OWNER_VERDICT and e["first_error"] is None and
             e["private_model_loaded"] is True and e["checkpoint_sha256"]==MODEL_SHA and e["owner_l2_baseline"]==CI_L2_PIN and
             e["owner_acceptance"]=="REVIEW_REQUIRED" and e["test4_opened"] is False,"E_OWNER_NOT_CANDIDATE")
        pre=js(root/"model_preflight.json");need(pre["checkpoint_sha256"]==MODEL_SHA and pre["private_weights_disclosed"] is False,"OWNER_PREFLIGHT")
        need(e["moving"]["owner_c_exit"]=={"exit":0,"clean":True},"OWNER_C_EXIT")
        sup=js(root/"supervisor.json");need(sup["process_exit"]==0 and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"],"OWNER_SUPERVISOR")
    elif ai_off:
        need(e["first_error"] is None,"E_OFF_NOT_GREEN")
        if owner_off:
            need(e["owner_acceptance"]=="OFF_REVIEW_REQUIRED" and e["test4_opened"] is False,"E_OWNER_OFF_NOT_CANDIDATE")
            receipt=dict(line.split("=",1) for line in (root/"runner_receipt.txt").read_text().splitlines())
            need(receipt["source_sha"]==source and receipt["run_id"]==str(run) and receipt["mode"]=="--off-test" and receipt["exit_code"]=="0","E_OWNER_OFF_RUNNER")
            sup=js(root/"supervisor.json");clean=js(root/"archive_cleanup.json")
            need(sup["process_exit"]==0 and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"] and clean["clean"] and not clean["remaining"],"E_OWNER_OFF_SUPERVISOR")
            need(js(root/"installed_origin.json")["source_sha"]==source,"E_OWNER_OFF_INSTALLED_PIN")
    else:
        need(e["scope"]=="ACTUAL_E_SINGLE_WORLD_CI_C_PREDICTOR_DOUBLE" and e["verdict"]=="E_SINGLE_WORLD_CI_DOUBLE_L2_PASS" and e["first_error"] is None,"E_L2_NOT_GREEN")
    need(e["navigate_to_pose_goals_sent"]==3 and e["velocity_commands_published"]==0 and e["moving"]["nav_quiescent"],"GOAL_COUNT")
    startup=review_startup(p,e,source,run)
    from smartdish_e_product_final_stop import review_final_stop_record
    final_stop=review_final_stop_record(js(p/"final_post_plan_odom.json"),e["final_post_plan_stop"],source,run)
    need(e["stationary"]["stop_verified"] is True and e["stationary"]["cmd_nonzero_count"]==0
         and e["stationary"]["max_displacement_m"]<=.03,"E_FINAL_NO_GOAL_STATE")
    recovery=review_recovery(p,e)
    ci_runtime=review_ci_runtime(root,source,run) if cold_slot is not None else None
    # Independently verify the exact candidate and real ROS parameter response.
    import yaml
    sensor_expected={"laser_model_type":"likelihood_field_prob","sigma_hit":.08,"do_beamskip":False,
                     "max_beams":120,"z_hit":.90,"z_rand":.10,"laser_max_range":3.5}
    sensor_baseline=sensor_expected|{"laser_model_type":"likelihood_field","sigma_hit":.045}
    config=p/"static/live_nav2.yaml"
    amcl=yaml.safe_load(config.read_text())["amcl"]["ros__parameters"]
    need(sha(config)==e["params_sha256"] and e["amcl_sensor_policy"]==dict(
         policy="E_SURFACE_LIKELIHOOD_FIELD_PROB_008_V1",baseline=sensor_baseline,expected=sensor_expected)
         and e["live_amcl_sensor_model"]==sensor_expected and all(amcl[k]==v for k,v in sensor_expected.items()),
         "E_AMCL_SENSOR_POLICY")
    numeric={"alpha1":.015,"alpha2":.015,"alpha3":.015,"alpha4":.015,"alpha5":.015,
             "update_min_d":.05,"update_min_a":.05,"sigma_hit":.08,"z_hit":.90,"z_rand":.10,
             "max_beams":120,"laser_min_range":.12,"laser_max_range":3.5,"min_particles":1000,
             "max_particles":3000,"pf_err":.03}
    need(e["live_amcl_candidate_params"]==numeric and all(amcl[k]==v for k,v in numeric.items()),"E_AMCL_UNREVIEWED_PARAM")
    # Verify E-only AMCL candidate independently; planning map remains B-pinned.
    need(e.get("localization_map_sha256")=="67b40b1cbdb2eba004c8374676bb3f9cfb255d88b9be3809cd5c5f2cb8f7fc21","E_AMCL_SURFACE_REQUIRED")
    if e.get("localization_map_sha256")=="67b40b1cbdb2eba004c8374676bb3f9cfb255d88b9be3809cd5c5f2cb8f7fc21":
        import numpy as np
        from scipy.ndimage import binary_erosion
        filled=p/"static/localization_filled_reference.pgm";surface=p/"static/localization.pgm"
        need(sha(filled)=="f796cd4571f032c493c750b8ccff1f13ddb480210b8cfec963ef5c50c041e15b" and sha(surface)==e["localization_map_sha256"],"E_AMCL_MAP_SHA")
        old=np.asarray(Image.open(filled));new=np.asarray(Image.open(surface));interior=(old==0)&binary_erosion(old==0)
        expected=old.copy();expected[interior]=205
        need(np.array_equal(expected,new) and np.array_equal(old==254,new==254),"E_AMCL_MAP_FREE_OR_BOUNDARY_DRIFT")
        from smartdish_e_product_pose_diagnostics import transport_summary
        tr=transport_summary(p/"ecm_pose_transport.tsv")
        need(tr["robot_rows"]>0 and not tr["errors"] and tr==e["pose_transport_review"],"E_TRANSPORT_DIAGNOSTICS")
        if not owner and not ai_off:
            req=one([r for r in lines(p/"d_threshold_snapshot.jsonl") if r.get("matched") is True],"THRESHOLD_SNAPSHOT_COUNT")
            need(req["actual"]==req["ui"]["values"]==[0.,0.],"THRESHOLD_SNAPSHOT_MISMATCH")
    pose_path=None
    if e.get("pose_window_policy")=="BOUNDED_ORDERED_ORIGINALS_V1" or cold_slot is not None:
        from smartdish_e_product_pose_diagnostics import review_pose_path
        pose_path=review_pose_path(p)
        windows=e["moving"]["witness"]["pose_windows"]
        need(len(windows)==3 and all(v["unresolved_gap_ns"]<=250_000_000 and v["max_depth"]<=v["capacity"] for v in windows.values()),"E_POSE_WINDOW_RECEIPT")
        need(all(v["consumed_robot"]==pose_path["phases"][k]["waffle_pi"]["adopted"] for k,v in windows.items()),"E_POSE_QUEUE_ADOPTION_COUNT")
        if formal:
            from smartdish_e_product_pose_diagnostics import review_rejoins
            pose_path["rejoin_review"]=review_rejoins(p,windows)
    # Original B actual geometric and exact ECM implementation, not runtime summary.
    if formal:
        physical=strict_physics(p,e,out,repo)
        geom,map_review,paths,phases=[physical[k] for k in ("geometry","map","plans","phases")]
        need(physical["ticks"]==e["mvp_formal_tick_review"],"E_FORMAL_RUNTIME_TICK_JOIN")
    else:
        geom,rc,floor,obs=b.geometry(p/"static",p)
        map_review=b.map_check(p/"static",Path(repo),floor,obs)
        paths=b.no_goal(p,e,floor,obs)
        phases=b.replay(p,e,rc,floor,obs,out,"E-"+str(run))
    need(len(phases)==3,"E_PHASE_COUNT")
    stop=audit(p/"raw_stop",source,str(run))
    need([x["goal_uuid"] for x in stop["legs"]]==[x["goal_uuid"] for x in e["moving"]["legs"]],"E_STOP_UUID")
    d_events=lines(p/"d_events.jsonl");dds=lines(p/"collection_dds.jsonl")
    topic=lambda k:[r["body"] for r in dds if r["topic"]==k]
    tx=topic("dish_transfer_result");need(len(tx)==2 and [x["operation"] for x in tx]==["LOAD","UNLOAD"],"TRANSFER_SEQUENCE")
    load,unload=tx
    ids=[int(x) for x in load["entity_ids"]];need(len(ids)==3 and len(set(ids))==3 and all(x>0 for x in ids),"DISH_IDS")
    b.verify_transfer(load,ids,3);b.verify_transfer(unload,ids,0)
    need(load["request_id"]==unload["request_id"] and load["stack_id"]==unload["stack_id"] and unload["event_sim_ns"]>load["event_sim_ns"] and load["transfer_id"]!=unload["transfer_id"],"TRANSFER_IDENTITY")
    waits=wait_review(lines(p/"raw_stop/odom_full.jsonl"),d_events,load["request_id"])
    journal=js(p/"product_receipts/transfers/transfer_journal.json");need(journal["locked"] is False,"JOURNAL_LOCK")
    a_events=lines(p/"product_receipts/a_runtime_events.jsonl")
    actual=[]
    for ack,wait,leg in zip(tx,waits,(e["moving"]["legs"][0],e["moving"]["legs"][1])):
        entry=journal["entries"][ack["transfer_id"]]
        need(entry["result"]==ack and entry["request"]==wait["request"],"JOURNAL_MISMATCH")
        file=p/"product_receipts/transfers"/(ack["receipt_sha256"]+".json");need(sha(file)==ack["receipt_sha256"],"TRANSFER_RECEIPT_SHA")
        rec=js(file);v=rec["evidence"]
        need(rec["result"]=={k:x for k,x in ack.items() if k!="receipt_sha256"},"TRANSFER_RECEIPT_BODY")
        need(v["source_sha"]==source and v["run_id"]==ack["stack_id"].split(":")[0] and v["world_sha256"]==e["world_sha256"],"TRANSFER_PROVENANCE")
        need(v["navigation"]["goal_uuid"]==leg["goal_uuid"] and v["navigation"]["stop_verified"],"TRANSFER_NAV_UUID")
        need(v["observation"]["event_sim_ns"]==ack["event_sim_ns"],"TRANSFER_SIM_TIME")
        log=p/"product_receipts"/v["service_receipt_dir"]/"gazebo_service_calls.jsonl"
        need(sha(log)==v["service_calls_sha256"],"SERVICE_SHA")
        service=b.service_review(log,ack["operation"],ids)
        published=one([x for x in a_events if x["event"]=="dish_transfer_result" and x["body"]==ack],"TRANSFER_A_PUBLISH")
        elapsed=(ns(published["steady_s"])-wait["steady_ns"])/1e9
        need(0<=elapsed<20 and ack["table_count"]==0,"TRANSFER_DEADLINE")
        actual.append(dict(operation=ack["operation"],ids=ids,elapsed_s=elapsed,service=service))
    goals=[r for r in d_events if r["topic"]=="/collection/nav_goal"]
    need([x["body"]["leg"] for x in goals]==["TO_TABLE","TO_RETURN","TO_HOME"],"E_GOAL_ORDER")
    if ai_off:
        model=no_ai_session(p,e,dds,d_events,js(p/"ui_events.json"),js(p/"ui_result.json"),load["request_id"],owner_off=owner_off)
        need(model==e["moving"]["mode_review"],"E_OFF_REVIEW_MISMATCH")
        need(not (root/"model_preflight.json").exists(),"E_OFF_PREFLIGHT_PRESENT")
    else:
        cap=one(topic("capture_result"),"CAPTURE_COUNT");ai=one(topic("stability"),"AI_COUNT")
        model=capture_review(p,load,cap,ai,js(p/"c_predictor_receipt.json"),owner=owner,fixture=fixture,ci_fixture=ci_fixture)
        ui=js(p/"ui_events.json");approve=one([x for x in ui if x["event"]=="staff_confirm" and x["body"]["action"]=="APPROVE_CONTINUE"],"STAFF_APPROVAL_COUNT")
        need(approve["body"]["request_id"]==load["request_id"] and approve["body"]["capture_id"]==cap["capture_id"] and approve["body"]["stack_id"]==load["stack_id"],"STAFF_APPROVAL_ID")
        goals=[r for r in d_events if r["topic"]=="/collection/nav_goal"]
        need([x["body"]["leg"] for x in goals]==["TO_TABLE","TO_RETURN","TO_HOME"] and ns(approve["steady_s"])<goals[1]["steady_ns"],"STAFF_BEFORE_RETURN")
        ui_result=js(p/"ui_result.json")
        need(ui_result["completed"] is True,"UI_COMPLETED")
        if owner or fixture:
            from smartdish_e_product_owner_scope import owner_request
            if fixture:need(model["checkpoint_sha256"]==e["checkpoint_sha256"],"FIXTURE_MODEL_SHA_JOIN")
            need(ui_result.get("staff_operator_click") is True and ui_result.get("automatic_click") is False and
                 ui_result.get("threshold_set_get") is True and ui_result.get("preview") is True,"OWNER_UI_SCOPE")
            req=one(topic("request"),"OWNER_REQUEST_COUNT")
            sent=one([x for x in ui if x["event"]=="request"],"OWNER_UI_REQUEST_COUNT")
            need(owner_request(req) and req==sent["body"] and req["request_id"]==load["request_id"],"OWNER_REQUEST_SCOPE")
            origin=js(root/"installed_origin.json");loaded=js(p/"owner_c_loaded.json")
            for name,h in loaded["installed_module_hashes"].items():
                need(any(x.get("package")=="smartdish_ai" and x.get("module")==name and x.get("sha256")==h for x in origin["records"]),"OWNER_C_ORIGIN_RECEIPT")
            need(origin["source_sha"]==source,"OWNER_INSTALLED_SOURCE_PIN")
        if ci_fixture:
            need(model["checkpoint_sha256"]==e["checkpoint_sha256"] and ui_result.get("staff_test_click") is True and ui_result.get("preview") is True and not ui_result.get("staff_operator_click"),"CI_FIXTURE_UI_SCOPE")
            origin=js(root/"installed_origin.json");loaded=js(p/"owner_c_loaded.json")
            for name,h in loaded["installed_module_hashes"].items():
                need(any(x.get("package")=="smartdish_ai" and x.get("module")==name and x.get("sha256")==h for x in origin["records"]),"CI_FIXTURE_C_ORIGIN")
            need(origin["source_sha"]==source,"CI_FIXTURE_SOURCE_PIN")
    shutdown=b.shutdown(p,e)
    from smartdish_e_product_launch_shutdown import audit_children,POLICY as shutdown_policy
    child_review=audit_children((p/"launch.log").read_text(errors="replace"))
    writer=js(p/"launch_writer_shutdown.json")
    need(writer==e["launch_writer_shutdown"] and writer["policy"]==shutdown_policy
         and writer["all_writers_exited"] is True and writer["remaining"]==[]
         and 0<=writer["elapsed_s"]<=20.1,"E_LAUNCH_WRITER_EXIT")
    need(e["launch_shutdown_policy"]==shutdown_policy and "--noninteractive" in e["launch_argv"]
         and child_review==e["launch_child_review"]==js(p/"launch_child_review.json"),
         "E_INDEPENDENT_CHILD_EXIT")
    if formal:
        from smartdish_mvp_gazebo_teardown import evaluate
        teardown=evaluate(e)
        need(teardown["pass_gate"] and teardown==e["mvp_gazebo_teardown_gate"],"E_FORMAL_TEARDOWN")
    else:need(child_review["pass"],"E_INDEPENDENT_CHILD_EXIT")
    return dict(verdict=OWNER_OFF_QA if owner_off else OFF_QA if ai_off else "E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS" if ci_fixture else "E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS" if fixture else "E_INDEPENDENT_OWNER_PRODUCT_PHYSICAL_QA_PASS" if owner else "E_INDEPENDENT_CI_DOUBLE_PHYSICAL_QA_PASS",source_sha=source,run_id=run,cold_slot=cold_slot,pose_path=pose_path,
        geometry=geom,map=map_review,plans=paths,phases=phases,raw_stop=stop,waits=waits,transfers=actual,startup=startup,final_post_plan_stop=final_stop,recovery=recovery,amcl_sensor_model=sensor_expected,ci_runtime=ci_runtime,
        model=model,shutdown=shutdown,child_exit=child_review,writer_exit=writer,owner_l3="OFF_REVIEW_REQUIRED" if owner_off else "REVIEW_REQUIRED" if owner else "NOT_RUN",actual_private_model_loaded=owner,synthetic_model_loaded=fixture or ci_fixture)|({"formal_2ms":physical["ticks"],"formal_camera":physical["camera"],"formal_teardown":teardown} if formal else {})

def main():
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","repo","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);mode=p.add_mutually_exclusive_group();mode.add_argument("--owner",action="store_true");mode.add_argument("--fixture",action="store_true");mode.add_argument("--ci-fixture",action="store_true");mode.add_argument("--ai-off",action="store_true");mode.add_argument("--owner-off",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root,manifest=intake(a.tar,a.sidecar,tmp)
        result=review(root,a.repo,a.out,a.source_sha,a.run_id,owner=a.owner,fixture=a.fixture,ci_fixture=a.ci_fixture,ai_off=a.ai_off or a.owner_off,owner_off=a.owner_off)|{"archive":manifest}
        b.save(a.out/"e_independent_qa.json",result)
        print(result["verdict"])
if __name__=="__main__":main()
