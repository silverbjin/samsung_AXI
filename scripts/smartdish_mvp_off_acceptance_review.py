"""MVP OFF camera and no-goal evidence, independent of the legacy RGB capture.
Read-only; no acceptance, dispatch, or motion authority.
"""
import hashlib,json
from pathlib import Path
from xml.etree import ElementTree as ET
from smartdish_qw02_camera_policy import prepare,sensors,one,FRONT,TRAY,TRIGGER
from smartdish_mvp_g01_camera import FRONT_TOPICS
def need(ok,reason):
    if not ok:raise ValueError("MVP_OFF_QA_"+reason)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def zero_frame_trace(rows,receipt,nav):
    need(receipt["scope"]=="INDEPENDENT_DDS_RECEIVE_ONLY" and receipt["profile"]=="MVP_LIGHT" and receipt["joined"] is True and receipt["error"] is None and receipt["reported_lost"]==receipt["frames"]==receipt["trigger_count"]==0 and len(rows)==receipt["rows"]>1,"OBSERVER")
    need(all(x["kind"]=="heartbeat" and x["seq"]==i and x["lost"]==0 and type(x["steady_ns"]) is int and type(x["sim_ns"]) is int and x["sim_ns"]>=0 for i,x in enumerate(rows,1)),"TRACE_ROWS")
    need(all(a["steady_ns"]<b["steady_ns"] and a["sim_ns"]<=b["sim_ns"] for a,b in zip(rows,rows[1:])),"TRACE_ORDER")
    need(len(nav)==9 and nav[0]["kind"]=="accepted" and nav[-1]["kind"]=="stop_verified","NAV")
    lo,hi=nav[0]["steady_ns"],nav[-1]["steady_ns"]
    before=[x for x in rows if x["steady_ns"]<=lo and x["image_publishers"]==x["clock_publishers"]==1 and x["sim_ns"]>0]
    after=[x for x in rows if x["steady_ns"]>=hi and x["image_publishers"]==x["clock_publishers"]==1 and x["sim_ns"]>0]
    active=[x for x in rows if lo<x["steady_ns"]<hi]
    need(bool(before and after and active),"COVERAGE")
    coverage=[before[-1],*active,after[0]]
    need(all(x["image_publishers"]==x["clock_publishers"]==1 and x["sim_ns"]>0 for x in coverage),"GRAPH")
    gaps=[b["steady_ns"]-a["steady_ns"] for a,b in zip(coverage,coverage[1:])]
    need(max(gaps)<=3_000_000_000,"COVERAGE_GAP")
    return dict(frames=0,triggers=0,heartbeat_count=len(rows),mission_coverage_samples=len(coverage),max_observer_gap_ns=max(gaps),scope="DDS_RECEIVE_COVERAGE_NOT_NATIVE_PUBLICATION_COMPLETENESS")
def camera(p,e,source,run):
    import yaml
    p=Path(p);s=p/"static";c=e["mvp_camera_policy"];ob=e["mvp_camera_observer"]
    need(e["source_sha"]==source and e["run_id"]==run and e["ai_enabled"] is False,"IDENTITY")
    need(c["profile"]=="MVP_LIGHT" and c["front_rgb"] is False and c["tray_policy"]=="REQUEST_ONLY_640X480" and c["ai_off_frames"]==0 and c["product_acceptance"] is False,"POLICY")
    original=s/"transfer_robot.mvp_qa_full.sdf";before=s/"transfer_robot.before_contact.sdf";live=s/"transfer_robot.sdf"
    need(sha(original)==c["original_sha256"] and sha(before)==c["candidate_sha256"] and sha(live)==e["robot_sha256"],"SDF_HASH")
    expected=prepare(ET.parse(original).getroot(),"MVP_LIGHT_640")
    need(ET.tostring(expected,encoding="utf-8",xml_declaration=True)==before.read_bytes(),"EXACT_CAMERA_OVERLAY")
    root=ET.parse(live).getroot()
    need(not any(x.get("name")==FRONT for _,x in sensors(root)),"FRONT_SENSOR")
    for name in ("tb3_imu","hls_lfcd_lds",TRAY):
        need(ET.tostring(one(root,name)[1])==ET.tostring(one(expected,name)[1]),"SENSOR_DRIFT_"+name)
    tray=one(root,TRAY)[1]
    need((tray.findtext("camera/image/width"),tray.findtext("camera/image/height"),tray.findtext("camera/triggered"),tray.findtext("camera/trigger_topic"))==("640","480","true",TRIGGER),"TRAY")
    cfg=s/"live_bridge.yaml";need(sha(cfg)==e["bridge_sha256"],"BRIDGE_HASH")
    rows=yaml.safe_load(cfg.read_text());trigger=[x for x in rows if x["ros_topic_name"]==TRIGGER or x["gz_topic_name"]==TRIGGER]
    need(trigger==[dict(ros_topic_name=TRIGGER,gz_topic_name=TRIGGER,ros_type_name="std_msgs/msg/Bool",gz_type_name="gz.msgs.Boolean",direction="ROS_TO_GZ")] and not any(x["ros_topic_name"] in FRONT_TOPICS or x["gz_topic_name"] in FRONT_TOPICS for x in rows),"BRIDGE_CAMERA")
    need(e["mvp_startup"]["scope"]=="TRANSPORT_ONLY_NO_RGB_FRAME" and e["mvp_startup"]["observer_received_frames"]==0 and "rgb" not in e and not any((p/x).exists() for x in ("tray.rgb","tray.png","loaded.rgb","loaded.png","mvp_trigger.json")),"NO_FAKE_CAPTURE")
    f=p/"qw08_observer.jsonl";need(sha(f)==ob["trace_sha256"],"TRACE_HASH")
    nav=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").read_text().splitlines()]
    need(all(x["source_sha"]==source and x["run_id"]==run for x in nav),"NAV_ID")
    v=zero_frame_trace([json.loads(x) for x in f.read_text().splitlines()],ob,nav)
    return v|dict(front_sensor=False,tray_resolution=[640,480],source_sha=source,run_id=run,trace_sha256=sha(f),product_acceptance=False,motion_authorization="NONE")
def no_goal(p,e,repo,source,run):
    import smartdish_b_product_evidence_qa as b
    p=Path(p)
    c=camera(p,e,source,run)
    g,rc,floor,obs=b.geometry(p/"static",p)
    return dict(camera=c,geometry=g,map=b.map_check(p/"static",Path(repo),floor,obs),plans=b.no_goal_geometry(p,e,floor,obs),scope="MVP_OFF_NO_GOAL_GEOMETRY_AND_CAMERA_REVIEW_ONLY",product_acceptance=False)
