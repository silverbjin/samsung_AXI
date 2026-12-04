#!/usr/bin/env python3
"""Independent raw P3 arm replay; never a product acceptance or motion grant."""
import argparse
import hashlib
import json
import math
import re
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from smartdish_qw_to_return_p3_gate import route_geometry
from smartdish_qw08_archive_review import intake_qw08, normalized_params, sha, js, lines
from smartdish_e_rtf80_gate import measure, LEGS
from smartdish_e_product_odom import audit
from smartdish_qw_to_return_p3_runtime import ARMS, SCOPE, guard_inputs

FAULT="CRASH_OR_KILL:[gazebo-3] Segmentation fault (core dumped)"
NS=10**9
def need(ok,code):
    if not ok:raise ValueError("P3_QA_"+code)

def terminal_scope(e,supervisor,cleanup):
    need(e["moving"]["route_complete"] is True and e["moving"]["nav_quiescent"] is True
         and not e["moving"].get("route_first_error") and not e["moving"].get("unresolved_active_goal")
         and e["quiescence"]["paused"] is True and e["quiescence"]["clock_quiescent"] is True
         and e["cleanup"]=={"exit":0,"forced":False}
         and len(e["lifecycle_shutdown"])==3 and set(e["lifecycle_shutdown"].values())=={"ACK"}
         and e["launch_writer_shutdown"]["all_writers_exited"] is True,"TERMINAL_BASE")
    need(supervisor["reason"] is None and supervisor["cleanup"]["clean"] is True
         and not supervisor["cleanup"]["remaining"] and not supervisor["cleanup"]["forced_pids"]
         and cleanup["clean"] is True and not cleanup["remaining"] and not cleanup["forced_pids"],"RESIDUAL")
    if e["verdict"]=="P3_ACTUAL_ROUTE_COMPLETE_NOT_ACCEPTANCE":
        need(e["first_error"] is None and e["launch_child_review"]["pass"] is True
             and supervisor["process_exit"]==0,"CLEAN_SCOPE")
        return "CLEAN_DIAGNOSTIC"
    need(e["verdict"]=="FAIL" and e["first_error"]=="RuntimeError('P3_SHUTDOWN_RED')"
         and e["launch_child_review"]["pass"] is False and e["launch_child_review"]["faults"]==[FAULT]
         and supervisor["process_exit"]!=0,"UNRELATED_RED")
    return "POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY"

def ecm_copy(source,dest,last_leg_ns,terminal):
    """Preserve raw archive; only omit one provably post-route partial tail in a derivative."""
    bad=[];previous=None;count=0
    with source.open("rb") as f,dest.open("xb") as out:
        h=next(f);need(len(h.rstrip(b"\n").split(b"\t"))==38,"ECM_HEADER");out.write(h)
        for n,raw in enumerate(f,2):
            fields=raw.rstrip(b"\r\n").split(b"\t")
            if len(fields)!=38 or not raw.endswith(b"\n"):
                stamp=int(fields[0]) if fields[0].isdigit() else None
                need(terminal=="POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY" and not bad
                     and stamp is not None and stamp>last_leg_ns and previous is not None
                     and previous>=last_leg_ns and stamp>previous,"ECM_MALFORMED_SCOPE")
                bad.append(dict(line=n,fields=len(fields),sim_ns=stamp,sha256=hashlib.sha256(raw).hexdigest()))
                continue
            need(not bad,"ECM_MALFORMED_NOT_TAIL")
            stamp=int(fields[0]);need(previous is None or stamp>previous,"ECM_CLOCK")
            previous=stamp;count+=1;out.write(raw)
    need(count>0 and previous>=last_leg_ns,"ECM_COVERAGE")
    return dict(complete_rows=count,excluded_post_route_tail=bad,raw_sha256=sha(source),derivative_sha256=sha(dest))

def wait_replay(odom,start,end,seconds):
    need(type(start) is int and type(end) is int and end-start>=seconds*NS,"WAIT_TIME")
    rows=[r for r in odom if not r["duplicate"] and start-300_000_000<=r["steady_ns"]<=end]
    need(len(rows)>=2 and rows[0]["steady_ns"]<=start and 0<=end-rows[-1]["steady_ns"]<=300_000_000
         and all(0<b["steady_ns"]-a["steady_ns"]<=300_000_000 for a,b in zip(rows,rows[1:]))
         and all(math.hypot(*r["linear"])<=.01 and math.hypot(*r["angular"])<=.02 for r in rows),"WAIT_RAW_STOP")
    return len(rows)

def safety_replay(rows,nav,source,run):
    need(rows and all(r["source_sha"]==source and r["run_id"]==run for r in rows)
         and all(a["steady_ns"]<=b["steady_ns"] for a,b in zip(rows,rows[1:])),"SAFETY_ID")
    for r in rows:
        guard_inputs(r["graph"],r["cm"],r["ages"],send=r["send"],stopped=r["stopped"])
        need(r["cm"]["cm_response"]["state"]==3 and r["cm"]["cm_response"]["error"] is None,"CM_LIFECYCLE")
    counts={}
    for i,leg in enumerate(LEGS):
        a,b,c=nav[3*i:3*i+3]
        phase="p3_"+leg
        before=[r for r in rows if r["phase"]==phase and r["send"] is True and r["steady_ns"]<=a["steady_ns"]]
        active=[r for r in rows if r["phase"]==phase and a["steady_ns"]<=r["steady_ns"]<=c["steady_ns"] and not r["send"]]
        need(before and active and 0<=a["steady_ns"]-before[-1]["steady_ns"]<=10*NS
             and active[0]["steady_ns"]-a["steady_ns"]<=NS and c["steady_ns"]-active[-1]["steady_ns"]<=NS
             and all(y["steady_ns"]-x["steady_ns"]<=NS for x,y in zip(active,active[1:])),"SAFETY_COVERAGE")
        counts[leg]=len(active)
    return counts

def transfer_identity(req,ack,nav,leg,source,run,receipt):
    # The wire ACK intentionally omits destination_id; the journal's request
    # and immutable navigation receipt bind destination, operation and UUID.
    expected={"LOAD":"T03","UNLOAD":"DISH_RETURN"}
    need(req["operation"] in expected and req["destination_id"]==expected[req["operation"]]
         and leg["destination_id"]==req["destination_id"] and nav["destination_id"]==req["destination_id"]
         and nav["goal_uuid"]==leg["goal_uuid"] and nav["leg"]==leg["leg"]
         and nav["request_id"]==req["request_id"]==leg["request_id"]
         and nav["terminal_status"]=="SUCCEEDED" and nav["stop_verified"] is True
         and all(req[k]==ack[k] for k in ("schema_version","profile","request_id","stack_id","transfer_id","operation"))
         and receipt["source_sha"]==source and receipt["run_id"]=="a04-"+run+"-candidate"
         and req["stack_id"]=="a04-"+run+"-candidate:T03","TRANSFER_IDENTITY")
    return True

def transfer_review(p,e,legs,odom,loaded):
    m=e["moving"];ts=m["transfers"];root=p/"product_receipts"
    if not loaded:
        need(ts==[] and not (root/"transfers/transfer_journal.json").exists(),"EMPTY_TRANSFER")
        w=m["empty_waits"];need([x["after_leg"] for x in w]==[1,2],"EMPTY_WAIT_ORDER")
        return [dict(operation="EMPTY_WAIT",samples=wait_replay(odom,x["wait_started_ns"],x["wait_finished_ns"],seconds)) for x,seconds in zip(w,(10,5))]
    from smartdish_b_product_evidence_qa import service_review
    need([x["request"]["operation"] for x in ts]==["LOAD","UNLOAD"],"TRANSFER_ORDER")
    journal=js(root/"transfers/transfer_journal.json");need(journal["locked"] is False and len(journal["entries"])==2,"JOURNAL")
    ids=legs[1]["loaded_entity_ids"];out=[]
    for i,(x,seconds) in enumerate(zip(ts,(10,5))):
        ack=x["ack"];req=x["request"];op=req["operation"];leg=legs[i]
        need(x["goal_uuid"]==leg["goal_uuid"] and ack["operation"]==op and ack["status"]=="ACK"
             and ack["entity_ids"]==[str(v) for v in ids] and ack["tray_count"]==(3 if i==0 else 0)
             and 0<=x["elapsed_wall_s"]<20. and req["request_id"]==leg["request_id"]
             and all(req[k]==ack[k] for k in ("request_id","stack_id","transfer_id","operation")),"TRANSFER_ACK")
        j=journal["entries"][ack["transfer_id"]];need(j["request"]==req and j["result"]==ack,"TRANSFER_JOURNAL")
        h=ack["receipt_sha256"];need(re.fullmatch("[0-9a-f]{64}",h),"RECEIPT_SHA")
        f=root/"transfers"/(h+".json");r=js(f);v=r["evidence"]
        need(sha(f)==h and r["result"]=={k:y for k,y in ack.items() if k!="receipt_sha256"}
             and v["source_sha"]==e["source_sha"]
             and v["world_sha256"]==e["world_sha256"] and v["navigation"]["goal_uuid"]==leg["goal_uuid"],"RECEIPT")
        transfer_identity(req,ack,v["navigation"],leg,e["source_sha"],e["run_id"],v)
        log=(root/v["service_receipt_dir"]/"gazebo_service_calls.jsonl").resolve()
        need(log.is_relative_to(root.resolve()) and sha(log)==v["service_calls_sha256"],"SERVICE_SHA")
        need(leg["end_sim_ns"]<=ack["event_sim_ns"]<legs[i+1]["start_sim_ns"],"TRANSFER_SIM_ORDER")
        out.append(dict(operation=op,ids=ids,receipt_sha256=h,service=service_review(log,op,ids),
                        samples=wait_replay(odom,x["wait_started_ns"],x["wait_finished_ns"],seconds)))
    return out

def review(root,source,run,arm,archive_sha,*,p4=False,native=False):
    from smartdish_a04_ecm import verify_ticks
    from smartdish_a04_motion import contact_category
    import yaml
    p=root/"session";e=js(p/"evidence.json");m=e["moving"]
    need(e["source_sha"]==source and e["run_id"]==run and e["scope"]==SCOPE and m["arm"]==arm
         and e["product_acceptance"] is False and e["goal_pass"] is False and e["ai_enabled"] is False
         and e["owner_acceptance"]=="HOLD" and e["motion_authorized"] is True
         and e["navigate_to_pose_goals_sent"]==3 and e["velocity_commands_published"]==0,"IDENTITY")
    release=js(p/"p3_route_release.json")
    need(release["source_sha"]==source and release["run_id"]==run and release["arm"]==arm
         and release["policy"]["verdict"]=="DIAGNOSTIC_ROUTE_ENTRY_ELIGIBLE","RELEASE")
    need(not(p4 and native) and (release.get("stage")=="P4")==bool(p4 or native) and ("p4_profile" in e)==p4 and ("p4_native_profile" in e)==native,"REVIEW_STAGE")
    terminal=terminal_scope(e,js(root/"supervisor.json"),js(root/"archive_cleanup.json"))
    loaded=arm.endswith("LOADED")
    legs=m["legs"];need([r["leg"] for r in legs]==list(LEGS) and all(r["status"]=="SUCCEEDED" and r["stop_verified"] is True for r in legs),"LEGS")
    ids=legs[1]["loaded_entity_ids"] or []
    need(len(ids)==3 and len(set(ids))==3 and all(type(x) is int and x>0 for x in ids) if loaded else not ids,"DISH_IDS")
    need(not legs[0]["loaded_entity_ids"] and not legs[2]["loaded_entity_ids"],"EMPTY_LEGS")
    stop=audit(p/"raw_stop",source,run);nav=lines(p/"raw_stop/nav_events.jsonl")
    need([r["goal_uuid"] for r in stop["legs"]]==[r["goal_uuid"] for r in legs],"STOP_UUID")
    safety=safety_replay(lines(p/"p3_route_safety.jsonl"),nav,source,run)
    transfer=transfer_review(p,e,legs,lines(p/"raw_stop/odom_full.jsonl"),loaded)
    a=p/"architecture_shadow";proc=js(a/"processes.json")
    need(proc["source_sha"]==source and proc["run_id"]==run and proc["errors"]==[]
         and all(x["early_exit"] is None and x["exit"]==0 and not x["forced"] for x in proc["children"].values()),"OBSERVER_CLOSE")
    probe=js(a/"perf_native.json");receipt=js(a/"perf_native_receipt.json")
    need(receipt["source_sha"]==source and receipt["run_id"]==run and receipt["measurement_sha256"]==sha(a/"perf_native.json")
         and receipt["child_exit"]==0 and receipt["forced"] is False and receipt["error"] is None,"PROBE")
    spans={leg:(nav[3*i]["steady_ns"],nav[3*i+1]["steady_ns"]) for i,leg in enumerate(LEGS)}
    metrics=measure(probe,spans,source,run)["windows"]
    rtf=metrics["TO_RETURN"];need(rtf["samples"]>=80,"RTF_COUNT")
    selected=[r for r in probe["native_stats"] if rtf["covered_start_ns"]<=r["steady_ns"]<=rtf["covered_end_ns"]]
    lo,hi=selected[0]["sim_ns"],selected[-1]["sim_ns"]
    # Reuse strict every-step support verification in diagnostic scope only.
    # Mission label normalization is solely for the existing product-mode verifier.
    with tempfile.TemporaryDirectory(prefix="p3-ecm-") as d:
        copy=Path(d)/"ticks.tsv";tail=ecm_copy(p/"ecm_ticks.tsv",copy,legs[-1]["end_sim_ns"],terminal)
        g=js(p/"static/geometry.json")
        physical=verify_ticks(copy,p/"ecm_pairs.tsv",[dict(r,mission="e-product") for r in legs],g,contact_category,"product")
        need(physical["pass"] and physical["completed_leg_count"]==3,"PHYSICAL")
        points=[];last=None
        with copy.open() as f:
            next(f)
            for line in f:
                v=line.rstrip("\n").split("\t");stamp=int(v[0])
                if not lo<=stamp<=hi:continue
                need(last is None and stamp==lo or last is not None and stamp-last==1_000_000,"ROUTE_ECM_GAP")
                points.append((float(v[7]),float(v[8])));last=stamp
        need(last==hi and len(points)==(hi-lo)//1_000_000+1,"ROUTE_ECM_COVERAGE")
        route=route_geometry(points)
    static=p/"static";robot=ET.parse(static/"transfer_robot.sdf").getroot()
    need(sha(static/"transfer_robot.sdf")==e["robot_sha256"] and sha(static/"world.sdf")==e["world_sha256"]
         and sha(static/"live_bridge.yaml")==e["bridge_sha256"],"CONFIG_HASH")
    sensors={v.get("name"):v for v in robot.iter("sensor")}
    for name,rate in (("camera",30),("smartdish_tray_rgb",5)):
        v=sensors[name]
        need(v.findtext("camera/image/width")=="640" and v.findtext("camera/image/height")=="480"
             and float(v.findtext("update_rate"))==rate and v.findtext("camera/triggered") not in ("true","1"),"CAMERA")
    need(float(sensors["hls_lfcd_lds"].findtext("update_rate"))==10 and float(sensors["tb3_imu"].findtext("update_rate"))==200,"SENSORS")
    world=ET.parse(static/"world.sdf").getroot();pl=[v for v in world.iter("plugin") if v.get("name")=="smartdish::A04Observer"]
    need(len(pl)==1 and pl[0].findtext("pose_transport_diagnostics")=="true","OBSERVER")
    pl[0].find("output").text="SESSION_OUTPUT";pl[0].set("filename","PINNED_OBSERVER_BINARY")
    renderer=[x.strip() for x in (root/"renderer.log").read_text().splitlines() if "OpenGL renderer string:" in x]
    need(len(renderer)==1 and "D3D12" in renderer[0] and "NVIDIA" in renderer[0],"RENDERER")
    digest=lambda x:hashlib.sha256(x).hexdigest()
    fp=dict(host=(root/"host.txt").read_text().strip(),renderer=renderer[0],packages=sha(root/"owner_packages.tsv"),
        robot=digest(ET.tostring(robot)),world=digest(ET.tostring(world)),bridge=digest(json.dumps(yaml.safe_load((static/"live_bridge.yaml").read_text()),sort_keys=True).encode()),
        params=normalized_params(static,e,source,run),map=e["map_sha256"],localization=e["localization_map_sha256"],observer=e["observer_plugin_sha256"],
        rviz_fps=e["qw02_rviz_fps"],perf_profile=e["perf_runtime_manifest"]["profile_contract"]["profile"],route_contract="P3_ROUTE_ADMISSION_V2")
    need(fp["rviz_fps"]==10 and fp["perf_profile"]=="ACCEPT","PROFILE")
    result=dict(scope="P3_INDEPENDENT_ROUTE_DIAGNOSTIC",source_sha=source,run_id=run,arm=arm,mode="LOADED" if loaded else "EMPTY",
        archive_sha256=archive_sha,fingerprint=fp,leg="TO_RETURN",start_station="T03",destination_id="DISH_RETURN",goal_uuid=legs[1]["goal_uuid"],
        rtf=rtf,all_metrics=metrics,route=route,loaded_entity_ids=ids,stop_review=stop["verdict"],physical_review="P3_ECM_ROUTE_PASS",
        safety_review="P3_SAFETY_CHAIN_PASS",safety_samples=safety,transfer_review=transfer,physical=physical,ecm_tail=tail,
        terminal_scope=terminal,direct_velocity_commands=0,ai_enabled=False,product_acceptance=False,goal_pass=False)
    if p4:
        from smartdish_qw_p4_mppi import review_profile
        result.update(scope="P4_INDEPENDENT_LOADED_ROUTE_DIAGNOSTIC",p4_profile=review_profile(e,release,yaml.safe_load((static/"live_nav2.yaml").read_text()),fp["params"]))
    if native:
        from smartdish_qw_p4_native_owner import FACTOR
        from smartdish_qw_p4_mppi import BASELINE_PARAMS
        mode=release["claim"]["mode"];profile=e["p4_native_profile"]
        need(release["factor"]==FACTOR and mode in ("A_PYTHON","B_NATIVE") and profile==dict(factor=FACTOR,mode=mode,params=BASELINE_PARAMS,batch=2000) and fp["params"]==BASELINE_PARAMS and e["p4_native_live_batch"]==2000,"NATIVE_PROFILE")
        s=a/"safety";n=None
        if mode=="B_NATIVE":
            n=js(s/"native_ingress/native.json");t=js(s/"native_terminal.json");q=js(s/"native_ingress/pump_receipt.json")
            need(t["source_sha"]==source and t["run_id"]==run and t["error"] is None and t["fault"] is None and n["status"]=="COMPLETE" and n["qos_events"]==0 and n["received"]==n["committed"]==t["accepted"] and n["received"]>0 and q["error"] is None and 0<q["high_water_chunks"]<=q["capacity_chunks"]==128,"NATIVE_TERMINAL")
        else:need(not(s/"native_terminal.json").exists(),"UNEXPECTED_NATIVE")
        result.update(scope="P4_INDEPENDENT_NATIVE_LOADED_ROUTE_DIAGNOSTIC",native_mode=mode,native=n,claim_id=release["claim"]["id"])
    return result

def archive(source,run,arm,*,p4=False,native=False):
    need(re.fullmatch("[0-9a-f]{40}",source) and re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run) and arm in ARMS,"ARGS")
    root=Path.home()/".local/state/smartdish-e-product"/source/"runs"/run
    with tempfile.TemporaryDirectory(prefix="p3-qa-") as d:
        p,i=intake_qw08(root/"a04-live.tar.gz",root/"a04-live.tar.gz.sha256",d)
        return review(p,source,run,arm,i["tar_sha256"],p4=p4,native=native)|i

def main():
    p=argparse.ArgumentParser();p.add_argument("--pin",required=True);p.add_argument("--run",required=True);p.add_argument("--arm",required=True)
    a=p.parse_args();print(json.dumps(archive(a.pin,a.run,a.arm),allow_nan=False))
if __name__=="__main__":main()
