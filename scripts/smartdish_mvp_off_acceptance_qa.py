"""Formal OFF independent 2ms QA. Historical diagnostics never become acceptance."""
import contextlib
import hashlib
import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from smartdish_mvp_step2ms_contract import STEP,verify_ticks as step_ticks
from smartdish_mvp_off_acceptance_profile import PROFILE,FORMAL_SCOPE,OPTIONS,release_row,route_from_release
from smartdish_mvp_gazebo_teardown import evaluate

def need(ok,reason):
    if not ok:raise ValueError("MVP_OFF_FORMAL_QA_"+reason)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def js(p):return json.loads(Path(p).read_text())
def formal(e):
    if "mvp_off_acceptance_profile" not in e:return False
    need(e["mvp_off_acceptance_profile"]==PROFILE,"PROFILE")
    return True
def review_identity(root,repo,e,source,run):
    from smartdish_e_product_mode import OWNER_OFF_SCOPE,OWNER_OFF_VERDICT
    need(formal(e) and e["scope"]==OWNER_OFF_SCOPE and e["verdict"]==OWNER_OFF_VERDICT
         and e["source_sha"]==source and e["run_id"]==run and e["first_error"] is None
         and e["ai_enabled"] is False and e["owner_acceptance"]=="OFF_REVIEW_REQUIRED"
         and "mvp_ecm_screen" not in e,"IDENTITY")
    row=release_row(repo,source)
    r=route_from_release(row,source,run)
    need(e["mvp_i3_route_admission"]==r
         and e["mvp_owner_execution_profile"]==PROFILE
         and e["mvp_owner_optimization_flags"]==OPTIONS,"RUNTIME_ROUTE")
    ui=js(Path(root)/"session/ui_result.json")
    from smartdish_mvp_off_acceptance_profile import operator_scope,DELEGATED_SCOPE
    scope=operator_scope(row)
    need(ui["operator_scope"]==scope and ui["automatic_click"] is (scope==DELEGATED_SCOPE),"OPERATOR_UI")
    if scope==DELEGATED_SCOPE:need(row["delegated_run_id"]==run,"DELEGATED_RUN")
    return r

def world_contract(session,e):
    p=Path(session)/"static/world.sdf";r=e["mvp_i3_route_admission"]
    from smartdish_mvp_step2ms_contract import route_step
    c=e["i5_collision_candidate"];h=sha(p)
    need(route_step(r)==STEP and c["step_ns"]==STEP and c["detector"]=="bullet"
         and c["geometry_unchanged"] is True and c["after_sha256"]==c["manifest_world_sha256"]==e["world_sha256"]==h,"WORLD_HASH")
    tree=ET.parse(p);w=tree.getroot().find("world");physics=w.findall("physics")
    need(len(physics)==1 and physics[0].get("type")=="dart"
         and physics[0].findtext("max_step_size")=="0.002"
         and physics[0].findtext("real_time_factor")=="1"
         and physics[0].findtext("dart/collision_detector")=="bullet","WORLD_STEP")
    w.remove(physics[0]);need(hashlib.sha256(ET.tostring(tree.getroot())).hexdigest()==c["normalized_xml_sha256"],"WORLD_GEOMETRY")
    m=Path(session)/"static/world.manifest.json"
    need(sha(m)==c["manifest_sha256"] and js(m)["world_sha256"]==h,"WORLD_MANIFEST")
    return h

@contextlib.contextmanager
def physical_ticks(session,e):
    """Validate exact 2ms raw steps; retain any truncated post-route shutdown row.
    Only the one recognized post-route Gazebo crash may have such a derivative.
    The original archive and every active step remain untouched.
    """
    session=Path(session);original=session/"ecm_ticks.tsv";legs=e["moving"]["legs"]
    world=world_contract(session,e)
    result=step_ticks(original,legs)
    result["world_sha256"]=world;result["raw_sha256"]=sha(original)
    if not result["post_route_malformed_tail"]:
        result["derivative_sha256"]=result["raw_sha256"]
        yield original,result
        return
    teardown=evaluate(e)
    need(teardown["pass_gate"] is True and bool(teardown["waived"]),"TAIL_NOT_GAZEBO_TEARDOWN")
    with tempfile.TemporaryDirectory(prefix="mvp-off-2ms-") as d:
        p=Path(d)/"ecm_ticks.tsv"
        with original.open("rb") as src,p.open("xb") as dst:
            previous=None
            for row in src:
                if previous is not None:dst.write(previous)
                previous=row
            need(previous is not None and len(previous.rstrip(b"\n").split(b"\t"))!=38,"TAIL_CHANGED")
        result["derivative_sha256"]=sha(p)
        yield p,result

def camera_review(session,e):
    """AI OFF requires zero trigger/frame, not the historical 1ms startup RGB."""
    session=Path(session);s=session/"static"
    from smartdish_mvp_g01_camera import PROFILE as CAMERA_PROFILE,SCOPE as CAMERA_SCOPE
    from smartdish_qw02_camera_policy import prepare,sensors,TRAY,FRONT,TRIGGER
    raw=s/"transfer_robot.mvp_qa_full.sdf";cfg=e["mvp_camera_policy"]
    need(cfg["profile"]==CAMERA_PROFILE and cfg["scope"]==CAMERA_SCOPE
         and cfg["front_rgb"] is False and cfg["tray_policy"]=="REQUEST_ONLY_640X480"
         and cfg["ai_off_frames"]==0 and cfg["packed_rgb_bytes"]==921600
         and cfg["original_sha256"]==sha(raw),"CAMERA_POLICY")
    candidate=prepare(ET.parse(raw).getroot(),"MVP_LIGHT_640")
    need(hashlib.sha256(ET.tostring(candidate,encoding="utf-8",xml_declaration=True)).hexdigest()==cfg["candidate_sha256"],"CAMERA_PREIMAGE")
    final=s/"transfer_robot.sdf"
    need(sha(final)==e["robot_sha256"],"CAMERA_ROBOT_HASH")
    ss=[x for _,x in sensors(ET.parse(final).getroot())]
    cameras=[x for x in ss if x.get("type") in ("camera","rgbd_camera","depth_camera")]
    need(len(cameras)==1 and cameras[0].get("name")==TRAY and not any(x.get("name")==FRONT for x in ss),"FRONT_CAMERA")
    c=cameras[0]
    need(c.findtext("camera/triggered")=="true" and c.findtext("camera/trigger_topic")==TRIGGER
         and (c.findtext("camera/image/width"),c.findtext("camera/image/height"))==("640","480"),"TRAY_CAMERA")
    trace=session/"qw08_observer.jsonl";r=e["mvp_camera_observer"]
    rows=[json.loads(l) for l in trace.open()]
    need(r["profile"]==CAMERA_PROFILE and r["frames"]==r["trigger_count"]==r["reported_lost"]==0
         and r["error"] is None and r["joined"] is True and r["trace_sha256"]==sha(trace)
         and len(rows)==r["rows"]>0 and all(x["kind"]=="heartbeat" and x["seq"]==i
             and x["lost"]==0 for i,x in enumerate(rows,1)),"CAMERA_TRACE")
    need(not (session/"mvp_trigger.json").exists() and not any(x.is_file() for x in (session/"product_receipts/captures").rglob("*")),"OFF_CAPTURE")
    return dict(scope="OFF_REQUEST_ONLY_CAMERA_RAW_REVIEW",frames=0,triggers=0,trace_sha256=sha(trace),rows=len(rows),robot_sha256=sha(final))

def strict_physics(session,e,out,repo):
    """Reuse all existing B checks with explicit exact 2ms interval."""
    import smartdish_b_product_evidence_qa as b
    session=Path(session);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    geom,rc,floor,obs=b.geometry(session/"static",session)
    map_review=b.map_check(session/"static",Path(repo),floor,obs)
    camera=camera_review(session,e)
    plans=b.no_goal_geometry(session,e,floor,obs)
    with physical_ticks(session,e) as (ticks,tick_review):
        phases=b.replay(session,e,rc,floor,obs,out,"E-"+str(e["run_id"]),step_ns=STEP,tick_path=ticks)
    need(len(phases)==3 and [p["phase"] for p in phases]==["e-product_TO_TABLE","e-product_TO_RETURN","e-product_TO_HOME"],"PHASES")
    return dict(geometry=geom,map=map_review,plans=plans,phases=phases,camera=camera,ticks=tick_review)

def optimization_review(root,repo,e,r,metric,*,archive,sidecar,bqa):
    """Additional formal checks without changing original safety authority."""
    import yaml
    from smartdish_mvp_promoted_mppi import review_promoted
    from smartdish_mvp_off_acceptance_profile import LEDGER
    from smartdish_mvp_step2ms_contract import verify_product
    root=Path(root);p=root/"session";a=p/"architecture_shadow";d=a/"safety/native_ingress"
    cfg=js(a/"safety_config.json");n=js(d/"native.json");t=js(a/"safety/native_terminal.json")
    pump=js(d/"pump_receipt.json");settle=js(d/"startup_settle.json")
    need(cfg["mvp_i3_native_release"]==r and t["source_sha"]==settle["source_sha"]==r["source_sha"]
         and t["run_id"]==settle["run_id"]==r["run_id"] and settle["scope"]==FORMAL_SCOPE
         and settle["depth"]==16 and settle["elapsed_s"]>=.25,"NATIVE_ID")
    need(sha(root/"native_ingress/p4_native_ingress")==r["native_binary_sha256"]
         and (d/"native.log").read_text().splitlines().count("MVP_I3_LIVE_DEPTH=16")==1
         and n["status"]=="COMPLETE" and n["qos_events"]==0
         and n["received"]==n["committed"]==t["accepted"]>0
         and t["error"] is None and t["fault"] is None and pump["error"] is None
         and 0<pump["high_water_chunks"]<=pump["capacity_chunks"]==128,"NATIVE_ACCOUNTING")
    live=e["mvp_i3_live_batch"]
    need(review_promoted(yaml.safe_load((p/"static/live_nav2.yaml").read_text()),e["nav_recovery_policy"],
                         js(Path(repo)/LEDGER),e["mvp_i3_promoted_profile"],r["source_sha"],r["run_id"],
                         live["configuration"]["live"]["actual"])==live,"MPPI")
    ui=js(p/"ui_loop_metrics.json")
    need(ui["policy"]=="TK_FILE_EVENT_ROS_BLOCKING_EXECUTOR_V2" and ui["status_posted"]==ui["status_delivered"]
         and ui["status_pending"]==0,"UI_EVENT")
    od=js(p/"mvp_odom_consumption_receipt.json");stop=js(p/"mvp_stop_odom_ingress_receipt.json")
    need(od==e["mvp_odom_consumption"] and od["guard_checks"]>0 and od["count"]>=od["runtime_count"]>0
         and od["motion_authorization"]=="NONE" and 0<=od["max_guard_age_s"]<=.3,"ODOM_CONSUMPTION")
    need(stop["requested_reliability"]=="RELIABLE" and stop["reported_lost"]==0
         and stop["error"] is None and stop["overflow_rejected"]==0 and stop["discarded_after_fault"]==0
         and stop["callback_accounting_exact"] is True and stop["thread_joined"] is True,"STOP_DDS")
    graph=js(p/"i5_dds_boundary.json")
    pre=[x for x in graph["snapshots"] if x.get("stage")=="PRE_ARM_AFTER_STARTUP_READY"]
    need(len(pre)==1 and graph["source_sha"]==r["source_sha"] and graph["run_id"]==r["run_id"],"DDS_GRAPH_ID")
    g=pre[0]["topics"]["/odom"];pub=g["publishers"];sub=[x for x in g["subscribers"] if x["node"]=="smartdish_mvp_stop_odom_ingress"]
    need(len(pub)==len(sub)==1 and pub[0]["qos"]["reliability"]==sub[0]["qos"]["reliability"]=="RELIABLE"
         and pre[0]["stop_odom_matched_count"]==1
         and stop["requested_history_depth"]==sub[0]["qos"]["depth"]==32,"DDS_GRAPH")
    contract=verify_product(root,e,r|{"id":r["claim_id"]},{"metric":metric})
    from smartdish_mvp_i5_full_owner_review import phase_windows
    from smartdish_mvp_i5_dds_cross_review import inspect
    from smartdish_mvp_p00_native_product_review import detector_rows
    from smartdish_mvp_i5_full_owner_probe import P00_SPEC,detector_source
    import csv
    nav=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").read_text().splitlines()]
    phases=phase_windows(e,js(a/"perf_native.json")["native_stats"],nav)
    for k,x in phases.items():
        y=metric["windows"][k]
        need(x["hi"]-x["lo"]==y["sim_ns"] and x["native_real_ns"]==y["real_ns"],"METRIC_WINDOW_JOIN")
    probe=p/"i5_server_probe";manifest=js(probe/"probe_manifest.json")
    need(manifest==e["i5_server_probe"] and manifest["spec"]==P00_SPEC
         and manifest["probe_sha256"]==sha(probe/"probe.so")
         and manifest["cpp_sha256"]==sha(probe/"probe.cpp")
         and (probe/"probe.cpp").read_text()==detector_source(True),"PROBE_ID")
    need(manifest["p02_solver_affinity"]==dict(scope="SOLVER_THREAD_ONLY_NO_CPU_RESERVATION",
         pair=[12,13],host_pairs=sorted(str(i)+"-"+str(i+1) for i in range(0,16,2)),
         policy="SCHED_OTHER_UNCHANGED",other_processes="UNCHANGED"),"AFFINITY_POLICY")
    need(not list(probe.glob("trace.physics.*")) and not list(probe.glob("trace.*.csv"))
         and not list(probe.glob("trace.sched.*")) and not (probe/"trace.contacts.tsv").exists(),"ATTRIBUTION_DISABLED")
    detector_files=list(probe.glob("trace.detector.*.tsv"))
    detector=detector_rows(detector_files,phases)
    for f in detector_files:
        with f.open() as raw:
            rows=list(csv.DictReader(raw,delimiter="\t"))
        need(rows and all(x["affinity"]=="12,13" and int(x["cpu"]) in (12,13) for x in rows),"EFFECTIVE_AFFINITY")
    dds=inspect(root,archive,sidecar,dict(source_sha=r["source_sha"],run_id=r["run_id"],
                archive_sha256=bqa["archive"]["tar_sha256"],phases=phases,raw_stop_review=bqa["raw_stop"]),
                r["source_sha"],r["run_id"],formal_bqa=bqa)
    need(dds["decision"]=="FORMAL_OFF_DDS_SCOPE_PASS" and all(v is True for v in dds["checks"].values()),"DDS_CROSS")
    return dict(scope="FORMAL_OFF_OPTIMIZATION_RAW_QA",native_received=n["received"],dds_events=n["qos_events"],
                mppi_batch=1500,odom=od,stop_dds_zero_loss=True,step2ms=contract,
                detector=detector,dds_cross=dds,product_acceptance=False)
