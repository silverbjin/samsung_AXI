"""Independent R08 diagnostic archive review; never product acceptance."""
import argparse,hashlib,json,math,re,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from smartdish_e_rtf80_gate import measure,LEGS
from smartdish_qw02_camera_policy import TRIGGER,prepare
def need(ok,code):
    if not ok:raise ValueError("QW08_QA_"+code)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def js(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def one(x,code):
    need(len(x)==1,code);return x[0]
def camera_trace(rows,receipt,capture,trigger,legs,nav,kind):
    need(receipt["scope"]=="INDEPENDENT_DDS_RECEIVE_ONLY" and receipt["joined"] is True and
         receipt["error"] is None and receipt["reported_lost"]==0 and len(rows)==receipt["rows"],"OBSERVER")
    need(all(r["seq"]==i for i,r in enumerate(rows,1)) and all(a["steady_ns"]<=b["steady_ns"] for a,b in zip(rows,rows[1:])),"OBSERVER_ORDER")
    frames=[r for r in rows if r["kind"]=="frame"];hb=[r for r in rows if r["kind"]=="heartbeat"]
    need(len(frames)==receipt["frames"] and len(hb)>1 and len(rows)==len(frames)+len(hb),"OBSERVER_COUNTS")
    start,end=nav[0]["steady_ns"],nav[-1]["steady_ns"]
    active=[r for r in hb if start<=r["steady_ns"]<=end]
    before=[r for r in hb if r["steady_ns"]<=start and r["image_publishers"]==r["clock_publishers"]==1]
    after=[r for r in hb if r["steady_ns"]>=end and r["image_publishers"]==r["clock_publishers"]==1]
    need(bool(before and after and active),"OBSERVER_COVERAGE")
    coverage=[before[-1],*active,after[0]]
    need(all(r["image_publishers"]==r["clock_publishers"]==1 and r["lost"]==0 and r["sim_ns"]>0 for r in coverage),"OBSERVER_GRAPH")
    # Coverage quality is a diagnostic observation bound, not a robot timing gate.
    need(all(0<=b["steady_ns"]-a["steady_ns"]<=3_000_000_000 and b["sim_ns"]>=a["sim_ns"] for a,b in zip(coverage,coverage[1:])),"OBSERVER_GAP")
    need(all((r["width"],r["height"],r["bytes"])==(640,480,921600) and r["frame_id"]=="smartdish_tray_optical" and re.fullmatch("[0-9a-f]{64}",r["rgb_sha256"]) for r in frames),"FRAME_FORMAT")
    need(all(a["sim_ns"]<b["sim_ns"] for a,b in zip(frames,frames[1:])),"FRAME_ORDER")
    c=one([r for r in frames if r["sim_ns"]==capture["stamp_ns"] and r["rgb_sha256"]==capture["rgb_sha256"]],"CAPTURE_OBSERVER_JOIN")
    need(capture["load_event_ns"]<c["sim_ns"]<legs[1]["start_sim_ns"] and nav[2]["steady_ns"]<c["steady_ns"]<nav[3]["steady_ns"],"CAPTURE_WINDOW")
    counts={leg["leg"]:sum(leg["start_sim_ns"]<=f["sim_ns"]<=leg["end_sim_ns"] for f in frames) for leg in legs}
    if kind=="TRIGGERED":
        need(trigger is not None and len(frames)==1 and sum(counts.values())==0,"UNSOLICITED_FRAME")
        need(all(trigger[k]==capture[k] for k in ("request_id","transfer_id","stack_id","arrival_uuid","load_event_ns","load_receipt_sha256")),"TRIGGER_ID")
        need(trigger["phase"]=="POST_LOAD" and trigger["destination"]=="T03" and trigger["load_event_ns"]<=trigger["sim_ns"]<c["sim_ns"] and nav[2]["steady_ns"]<trigger["steady_ns"]<c["steady_ns"],"TRIGGER_CAUSALITY")
    else:
        need(trigger is None and all(v>0 for v in counts.values()),"BASELINE_STREAM")
    return dict(frames=len(frames),nav_frames=counts,post_load_frame_stamp=c["sim_ns"],
                observer_scope="DDS_RECEIVE_COVERAGE_NOT_NATIVE_PUBLICATION_COMPLETENESS",
                native_gz_source_coverage=False)
def normalized_params(static,e,pin,run):
    """Normalize only the proven session-specific BT path; hash actual BT content."""
    import yaml
    path=static/"live_nav2.yaml";policy=e["nav_recovery_policy"]
    need(sha(path)==e["params_sha256"],"PARAMS_SHA")
    config=yaml.safe_load(path.read_text())
    params=config["bt_navigator"]["ros__parameters"]
    actual=params["default_nav_to_pose_bt_xml"]
    expected=Path.home()/".local/state/smartdish-e-product"/pin/"runs"/run/"a04_live/session/static/nav_recovery.safe.xml"
    need(actual==policy["generated_path"]==str(expected),"BT_PATH")
    need(sha(static/"nav_recovery.safe.xml")==policy["generated_sha256"] and sha(static/"nav_recovery.original.xml")==policy["original_sha256"],"BT_SHA")
    params["default_nav_to_pose_bt_xml"]="SHA256:"+policy["generated_sha256"]
    return hashlib.sha256(json.dumps(config,sort_keys=True,allow_nan=False).encode()).hexdigest()
def terminal_scope(e):
    """Recognize only the already observed post-mission shutdown fault.
    RED stays RED; this admits bounded motion-only diagnostic review, not acceptance."""
    if e["verdict"]=="E_QW08_DIAGNOSTIC_COMPLETE_NOT_ACCEPTANCE" and e["first_error"] is None:
        return "CLEAN_DIAGNOSTIC"
    need(e["verdict"]=="FAIL" and e["first_error"] in (
        "ValueError('ECM_TICK_TRUNCATED_OR_OVERFLOW')",
        "RuntimeError('E_LAUNCH_CHILD_EXIT_UNPROVEN')"),"UNRELATED_RED")
    q=e["quiescence"];lc=e["lifecycle_shutdown"];child=e["launch_child_review"]
    need(e["moving"]["nav_quiescent"] is True and q["paused"] is True and q["clock_quiescent"] is True
        and q["exit"]==0 and e["cleanup"]=={"exit":0,"forced":False}
        and set(lc)=={"a04_clearance_lifecycle","lifecycle_manager_localization","lifecycle_manager_navigation"}
        and all(v=="ACK" for v in lc.values())
        and child["pass"] is False and child["faults"]==["CRASH_OR_KILL:[gazebo-3] Segmentation fault (core dumped)"],
        "SHUTDOWN_SCOPE")
    if e["first_error"]=="RuntimeError('E_LAUNCH_CHILD_EXIT_UNPROVEN')":
        need(e["moving"]["ecm_review"]["pass"] is True and e["moving"]["ecm_review"]["completed_leg_count"]==3,"ECM_MOTION")
    return "POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY"
def review(root,pin,run):
    from smartdish_e_product_qa_adapter import wait_review
    from smartdish_e_product_odom import audit,ns
    from smartdish_e_product_mode import no_ai_session
    from smartdish_b_product_evidence_qa import service_review
    import yaml
    p=root/"session";e=js(p/"evidence.json")
    need(e["source_sha"]==pin and e["run_id"]==run,"IDENTITY")
    if e.get("navigate_to_pose_goals_sent")!=3 or not e.get("moving",{}).get("nav_quiescent"):
        raise ValueError("QW08_QA_MISSION_INCOMPLETE: "+str(e.get("first_error")))
    c=js(p/"qw08_capture.json")
    need(c["source_sha"]==pin and c["run_id"]==run and e["ai_enabled"] is False,"IDENTITY")
    need(e["velocity_commands_published"]==0,"DIRECT_VELOCITY")
    kind=e["qw08_camera"]["tray_mode"];need(kind==c["mode"] and kind in ("BASELINE","TRIGGERED"),"MODE")
    terminal=terminal_scope(e)
    need(e["stationary"]["stop_verified"] is True and e["stationary"]["cmd_nonzero_count"]==0,"START_STOP")
    original=p/"static/transfer_robot.qw08_baseline.sdf";before=p/"static/transfer_robot.before_contact.sdf"
    need(sha(original)==e["qw08_camera"]["source_sdf_sha256"] and sha(before)==e["qw08_camera"]["candidate_sha256"],"OVERLAY_HASH")
    expected=prepare(ET.parse(original).getroot(),"TRAY_TRIGGERED" if kind=="TRIGGERED" else "BASELINE")
    need(ET.tostring(expected)==ET.tostring(ET.parse(before).getroot()),"OVERLAY_ONLY")
    live=p/"static/transfer_robot.sdf"
    need(sha(live)==e["robot_sha256"],"LIVE_ROBOT_HASH")
    # Contact overlay is identical across arms after removing only two trigger fields.
    final=ET.parse(live).getroot()
    tray=one([s for s in final.iter("sensor") if s.get("name")=="smartdish_tray_rgb"],"TRAY")
    if kind=="TRIGGERED":
        need(tray.findtext("camera/triggered")=="true" and tray.findtext("camera/trigger_topic")==TRIGGER,"LIVE_TRIGGER")
        for k in ("triggered","trigger_topic"):tray.find("camera").remove(tray.find("camera/"+k))
        need(e["qw08_startup"]["scope"]=="TRANSPORT_ONLY_NO_RGB_FRAME" and e["qw08_startup"]["observer_received_frames"]==0 and "rgb" not in e and not (p/"tray.rgb").exists(),"STARTUP_NOT_FAKE_RGB")
    bridge=yaml.safe_load((p/"static/live_bridge.yaml").read_text())
    need(sha(p/"static/live_bridge.yaml")==e["bridge_sha256"],"LIVE_BRIDGE_HASH")
    tr=[x for x in bridge if x.get("ros_topic_name")==TRIGGER or x.get("gz_topic_name")==TRIGGER]
    need(tr==([dict(ros_topic_name=TRIGGER,gz_topic_name=TRIGGER,ros_type_name="std_msgs/msg/Bool",gz_type_name="gz.msgs.Boolean",direction="ROS_TO_GZ")] if kind=="TRIGGERED" else []),"TRIGGER_BRIDGE")
    bridge=[x for x in bridge if x not in tr]
    legs=e["moving"]["legs"];need([r["leg"] for r in legs]==list(LEGS) and all(r["status"]=="SUCCEEDED" and r["stop_verified"] is True for r in legs),"LEGS")
    stop=audit(p/"raw_stop",pin,run)
    nav=lines(p/"raw_stop/nav_events.jsonl")
    need([r["goal_uuid"] for r in stop["legs"]]==[r["goal_uuid"] for r in legs],"STOP_UUID")
    dds=lines(p/"collection_dds.jsonl");de=lines(p/"d_events.jsonl")
    transfers=[r["body"] for r in dds if r["topic"]=="dish_transfer_result"]
    need([r["operation"] for r in transfers]==["LOAD","UNLOAD"] and all(r["status"]=="ACK" for r in transfers),"TRANSFERS")
    load,unload=transfers
    need(load["entity_ids"]==unload["entity_ids"] and len(set(load["entity_ids"]))==3 and load["tray_count"]==3 and unload["tray_count"]==0,"ENTITY_IDS")
    need(all(c[k]==load[k] for k in ("request_id","transfer_id","stack_id")) and c["load_event_ns"]==load["event_sim_ns"] and c["load_receipt_sha256"]==load["receipt_sha256"] and c["arrival_uuid"]==legs[0]["goal_uuid"],"LOAD_CAPTURE_ID")
    need(sha(p/"qw08_loaded.rgb")==c["rgb_sha256"] and (p/"qw08_loaded.rgb").stat().st_size==921600,"RGB_ORIGINAL")
    waits=wait_review(lines(p/"raw_stop/odom_full.jsonl"),de,load["request_id"])
    journal=js(p/"product_receipts/transfers/transfer_journal.json");need(journal["locked"] is False,"JOURNAL")
    events=lines(p/"product_receipts/a_runtime_events.jsonl")
    for ack,wait,leg in zip(transfers,waits,legs):
        entry=journal["entries"][ack["transfer_id"]];need(entry["result"]==ack and entry["request"]==wait["request"],"JOURNAL_RECEIPT")
        file=p/"product_receipts/transfers"/(ack["receipt_sha256"]+".json")
        r=js(file);v=r["evidence"]
        need(sha(file)==ack["receipt_sha256"] and r["result"]=={k:x for k,x in ack.items() if k!="receipt_sha256"} and v["source_sha"]==pin and v["world_sha256"]==e["world_sha256"] and v["navigation"]["goal_uuid"]==leg["goal_uuid"],"PHYSICAL_RECEIPT")
        log=p/"product_receipts"/v["service_receipt_dir"]/"gazebo_service_calls.jsonl"
        need(sha(log)==v["service_calls_sha256"],"SERVICE_HASH")
        service_review(log,ack["operation"],[int(x) for x in load["entity_ids"]])
        published=one([x for x in events if x["event"]=="dish_transfer_result" and x["body"]==ack],"A_ACK")
        need(0<=ns(published["steady_s"])-wait["steady_ns"]<20_000_000_000,"TRANSFER_DEADLINE")
        if ack["operation"]=="LOAD":need(wait["steady_ns"]<c["received_steady_ns"]<ns(published["steady_s"]),"CAPTURE_BEFORE_ACK")
    no_ai_session(p,e,dds,de,js(p/"ui_events.json"),js(p/"ui_result.json"),load["request_id"],owner_off=True)
    ob=e["qw08_observer"];need(sha(p/"qw08_observer.jsonl")==ob["trace_sha256"],"OBSERVER_SHA")
    trigger=js(p/"qw08_trigger.json") if (p/"qw08_trigger.json").exists() else None
    camera=camera_trace(lines(p/"qw08_observer.jsonl"),ob,c,trigger,legs,nav,kind)
    a=p/"architecture_shadow";probe=a/"perf_native.json";r=js(a/"perf_native_receipt.json")
    need(r["source_sha"]==pin and r["run_id"]==run and r["measurement_sha256"]==sha(probe) and r["child_exit"]==0 and r["forced"] is False and r["error"] is None,"PROBE")
    spans={leg:(nav[3*i]["steady_ns"],nav[3*i+1]["steady_ns"]) for i,leg in enumerate(LEGS)}
    metric=measure(js(probe),spans,pin,run)
    renderer=[x.strip() for x in (root/"renderer.log").read_text().splitlines() if "OpenGL renderer string:" in x]
    need(len(renderer)==1 and "NVIDIA" in renderer[0] and "D3D12" in renderer[0],"RENDERER")
    # Normalize only session-specific observer output path; keep all physical inputs.
    world=ET.parse(p/"static/world.sdf").getroot()
    plug=one([x for x in world.iter("plugin") if x.get("name")=="smartdish::A04Observer"],"WORLD_OBSERVER")
    plug.find("output").text="SESSION_OUTPUT";plug.set("filename","PINNED_OBSERVER_BINARY")
    def digest(x):return hashlib.sha256(x).hexdigest()
    matched=dict(host=(root/"host.txt").read_text().strip(),renderer=renderer[0],
         packages=sha(root/"owner_packages.tsv"),robot=digest(ET.tostring(final)),world=digest(ET.tostring(world)),
         bridge=digest(json.dumps(bridge,sort_keys=True).encode()),params=normalized_params(p/"static",e,pin,run),map=e["map_sha256"],
         localization=e["localization_map_sha256"],observer=e["observer_plugin_sha256"],rviz_fps=e.get("qw02_rviz_fps"),
         perf_profile=e["perf_runtime_manifest"]["profile_contract"]["profile"])
    need(matched["rviz_fps"]==10 and matched["perf_profile"]=="ACCEPT","MATCHED_PROFILE")
    return dict(source_sha=pin,run_id=run,mode=kind,fingerprint=matched,rtf=metric["windows"],camera=camera,
         stop=stop["verdict"],first_error=e["first_error"],terminal_scope=terminal,scope="INDEPENDENT_R08_DIAGNOSTIC_NOT_FINAL_B_QA",
         native_gz_source_coverage=False,product_acceptance=False,goal_pass=False)
RAW_SPOOL="a04_live/session/architecture_shadow/raw/raw.spool"
def intake_qw08(tar,sidecar,dst):
    """Scoped R08 archive intake: only exact native spool gets a larger member cap.
    Keep total/count/path/type/index guards. Stream all file hashes, never buffer spool."""
    import tarfile,shutil
    from pathlib import PurePosixPath
    def safe(n):
        return bool(n and not PurePosixPath(n).is_absolute() and
                    all(v not in ("",".","..") for v in n.split("/")) and
                    chr(92) not in n and ":" not in n)
    digest=sha(tar);need(Path(sidecar).read_text().split()[0]==digest,"TAR_SHA")
    seen=set();total=0;raw_size=0
    with tarfile.open(tar,"r:gz") as archive:
        for m in archive:
            need(safe(m.name) and m.name not in seen and (m.isfile() or m.isdir()) and not m.issparse(),"TAR_MEMBER")
            need(m.name.split("/")[0]=="a04_live","TAR_ROOT")
            seen.add(m.name);total+=m.size
            cap=800_000_000 if m.name==RAW_SPOOL and m.isfile() else 400_000_000
            need(total<1_000_000_000 and len(seen)<3000 and 0<=m.size<=cap,"TAR_LIMIT")
            p=Path(dst)/m.name
            if m.isdir():p.mkdir(parents=True,exist_ok=True)
            else:
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open("xb") as f:shutil.copyfileobj(archive.extractfile(m),f,1024*1024)
                need(p.stat().st_size==m.size,"TAR_SIZE")
                if m.name==RAW_SPOOL:raw_size=m.size
    root=Path(dst)/"a04_live";index={}
    for line in (root/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1);n=n.removeprefix("./")
        need(safe(n) and n not in index and re.fullmatch("[0-9a-f]{64}",h),"INDEX")
        need(sha(root/n)==h,"INTERNAL_SHA");index[n]=h
    actual={x.relative_to(root).as_posix() for x in root.rglob("*") if x.is_file()}-{"SHA256SUMS"}
    need(set(index)==actual,"INDEX_SET")
    return root,dict(tar_sha256=digest,internal_files=len(index),expanded_bytes=total,raw_spool_bytes=raw_size,
                     intake_scope="QW08_EXACT_NATIVE_SPOOL_CAP_STREAMED_HASHES")
def archive(pin,run):
    need(re.fullmatch("[0-9a-f]{40}",pin) and re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run),"ARCHIVE_ID")
    root=Path.home()/".local/state/smartdish-e-product"/pin/"runs"/run
    with tempfile.TemporaryDirectory(prefix="qw08-qa-") as d:
        extracted,identity=intake_qw08(root/"a04-live.tar.gz",root/"a04-live.tar.gz.sha256",d)
        return review(extracted,pin,run)|identity
def compare(arms):
    need(len(arms) in (2,4) and [a["mode"] for a in arms]==["TRIGGERED","BASELINE","BASELINE","TRIGGERED"][:len(arms)],"ORDER")
    need(len({a["run_id"] for a in arms})==len(arms) and all(a["source_sha"]==arms[0]["source_sha"] and a["fingerprint"]==arms[0]["fingerprint"] for a in arms),"NOT_MATCHED")
    windows=(*LEGS,"ALL_ACTIVE");result={}
    for k in windows:
        a=[r["rtf"][k]["native_rtf"] for r in arms if r["mode"]=="BASELINE"]
        b=[r["rtf"][k]["native_rtf"] for r in arms if r["mode"]=="TRIGGERED"]
        need(all(math.isfinite(v) and v>0 for v in a+b),"RTF_VALUE")
        result[k]=dict(baseline=a,triggered=b,delta_pp=(sum(b)/len(b)-sum(a)/len(a))*100,
                        drift_pp=max(max(a)-min(a),max(b)-min(b))*100)
    replicated=len(arms)==4
    effect=replicated and all(x["drift_pp"]<=3 for x in result.values()) and result["ALL_ACTIVE"]["delta_pp"]>=3
    return dict(scope="MATCHED_DIAGNOSTIC_NOT_PRODUCT_ACCEPTANCE",replicated=replicated,
        result="REPLICATED_EFFECT_DIAGNOSTIC" if effect else "HOLD_DRIFT_OR_EFFECT" if replicated else "PAIR_ONLY_REPEAT_REQUIRED",
        windows=result,rtf80_diagnostic=replicated and all(min(x["triggered"])>=.8 for x in result.values()),
        native_gz_source_coverage=False,product_acceptance=False,goal_pass=False)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pin",required=True);p.add_argument("--run",required=True)
    a=p.parse_args();print(json.dumps(archive(a.pin,a.run),indent=2,allow_nan=False))
