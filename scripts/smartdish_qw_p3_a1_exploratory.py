#!/usr/bin/env python3
"""Bounded offline A1 analysis. Not a reviewer, not a BAAB arm, no motion."""
import hashlib
import json
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
import yaml
from smartdish_qw08_archive_review import intake_qw08, normalized_params, sha, js, lines
from smartdish_qw_to_return_p3_review import terminal_scope, ecm_copy, safety_replay, transfer_review
from smartdish_e_product_odom import audit
from smartdish_e_rtf80_gate import measure, LEGS
from smartdish_a04_ecm import verify_ticks
from smartdish_a04_motion import contact_category
from smartdish_qw_to_return_p3_gate import route_geometry, geometry_match

SOURCE="52f751b10a0435e3540c2b63858a1cda2cc7f68c"
REVIEWER="0a0687e26811aac5f2ba9d8b8961776f66c14beb"
RUN="20261203T050341Z-300005"
HASH="5675781dda31e822427bc244d4ce6a184ab42907710d45106b938954a6531c2a"
B1_HASH="104024f8b1f1a09bfa24f1ddcae4584b86b074f017236633caeaf18aa9c5101f"
B1_PATH="docs/reports/smartdish/e/performance/evidence/p3_b1_20261203T011500Z-300004/full_review.json"

def need(ok,code):
    if not ok: raise ValueError(code)

def analyze(root, identity, b1):
    p=root/"session"; a=p/"architecture_shadow"; e=js(p/"evidence.json"); m=e["moving"]
    need(identity["tar_sha256"]==HASH and e["source_sha"]==SOURCE and e["run_id"]==RUN and m["arm"]=="A1_EMPTY" and e["ai_enabled"] is False and e["product_acceptance"] is False and e["goal_pass"] is False and e["velocity_commands_published"]==0,"SCOPE")
    release=js(p/"p3_route_release.json")
    need(release["source_sha"]==SOURCE and release["run_id"]==RUN and release["arm"]=="A1_EMPTY" and release["claim"]["id"]=="P3_A1_52f751b_300005","CLAIM")
    terminal=terminal_scope(e,js(root/"supervisor.json"),js(root/"archive_cleanup.json"))
    legs=m["legs"];need([r["leg"] for r in legs]==list(LEGS) and all(r["status"]=="SUCCEEDED" and r["stop_verified"] is True and not r["loaded_entity_ids"] for r in legs),"EMPTY_LEGS")
    proc=js(a/"processes.json"); events=js(a/"safety/identity_events.json")
    need(proc["source_sha"]==SOURCE and proc["run_id"]==RUN and proc["children"]["tf"]["exit"]==1 and events["first_fault"]=="ARCH_CHANNEL_BIND_REJECTED" and events["rows"][3]["event"]["loaded_ids"]==[],"KNOWN_RED")
    result=dict(scope="EXPLORATORY_METRIC_PHYSICS_ONLY_NOT_P3_ARM",source_sha=SOURCE,reviewer_library_sha=REVIEWER,run_id=RUN,archive=identity,official_reviewer="HOLD_P3_QA_OBSERVER_CLOSE",observer_identity="RED_ARCH_CHANNEL_BIND_REJECTED",baab_eligible=False,product_acceptance=False,goal_pass=False,motion_authorization="NONE",terminal_scope=terminal,sections={})
    def section(name,fn):
        try: result["sections"][name]=dict(status="MEASURED",value=fn())
        except Exception as ex: result["sections"][name]=dict(status="HOLD",error=type(ex).__name__+": "+str(ex))
    nav=lines(p/"raw_stop/nav_events.jsonl")
    def stop():
        v=audit(p/"raw_stop",SOURCE,RUN)
        need([x["goal_uuid"] for x in v["legs"]]==[x["goal_uuid"] for x in legs],"STOP_UUID")
        return dict(verdict=v["verdict"],goal_uuids=[x["goal_uuid"] for x in v["legs"]])
    section("raw_stop",stop)
    section("control_guard_replay_only",lambda:safety_replay(lines(p/"p3_route_safety.jsonl"),nav,SOURCE,RUN))
    section("empty_waits",lambda:transfer_review(p,e,legs,lines(p/"raw_stop/odom_full.jsonl"),False))
    def metric():
        receipt=js(a/"perf_native_receipt.json")
        need(receipt["source_sha"]==SOURCE and receipt["run_id"]==RUN and receipt["measurement_sha256"]==sha(a/"perf_native.json") and receipt["child_exit"]==0 and receipt["forced"] is False and receipt["error"] is None,"PROBE")
        need(len(nav)==9,"NAV_COUNT")
        for i,leg in enumerate(LEGS):
            x,y,z=nav[3*i:3*i+3]
            need([v["kind"] for v in (x,y,z)]==["accepted","terminal","stop_verified"] and all(v["source_sha"]==SOURCE and v["run_id"]==RUN and v["leg"]==leg and v["goal_uuid"]==legs[i]["goal_uuid"] for v in (x,y,z)) and y["terminal_status"]==z["terminal_status"]=="SUCCEEDED","NAV_ID")
        return measure(js(a/"perf_native.json"),{leg:(nav[3*i]["steady_ns"],nav[3*i+1]["steady_ns"]) for i,leg in enumerate(LEGS)},SOURCE,RUN)["windows"]
    section("native_metrics",metric)
    with tempfile.TemporaryDirectory(prefix="p3-explore-ecm-") as d:
        copy=Path(d)/"ticks.tsv"
        section("ecm_integrity",lambda:ecm_copy(p/"ecm_ticks.tsv",copy,legs[-1]["end_sim_ns"],terminal))
        if result["sections"]["ecm_integrity"]["status"]=="MEASURED":
            section("physical",lambda:verify_ticks(copy,p/"ecm_pairs.tsv",[dict(r,mission="e-product") for r in legs],js(p/"static/geometry.json"),contact_category,"product"))
            def route():
                r=result["sections"]["native_metrics"]["value"]["TO_RETURN"]
                stats=js(a/"perf_native.json")["native_stats"]
                selected=[x for x in stats if r["covered_start_ns"]<=x["steady_ns"]<=r["covered_end_ns"]]
                lo,hi=selected[0]["sim_ns"],selected[-1]["sim_ns"]
                points=[];last=None
                with copy.open() as f:
                    next(f)
                    for line in f:
                        v=line.rstrip("\n").split("\t");stamp=int(v[0])
                        if not lo<=stamp<=hi:continue
                        need((last is None and stamp==lo) or (last is not None and stamp-last==1_000_000),"ROUTE_GAP")
                        points.append((float(v[7]),float(v[8])));last=stamp
                need(last==hi and len(points)==(hi-lo)//1_000_000+1,"ROUTE_COVERAGE")
                g=route_geometry(points)
                return dict(geometry=g,comparison_to_b1=geometry_match(b1["route"],g))
            if result["sections"]["native_metrics"]["status"]=="MEASURED":section("route",route)
    def fingerprint():
        static=p/"static";robot=ET.parse(static/"transfer_robot.sdf").getroot()
        need(sha(static/"transfer_robot.sdf")==e["robot_sha256"] and sha(static/"world.sdf")==e["world_sha256"] and sha(static/"live_bridge.yaml")==e["bridge_sha256"],"CONFIG_HASH")
        sensors={v.get("name"):v for v in robot.iter("sensor")}
        for name,rate in (("camera",30),("smartdish_tray_rgb",5)):
            v=sensors[name];need(v.findtext("camera/image/width")=="640" and v.findtext("camera/image/height")=="480" and float(v.findtext("update_rate"))==rate and v.findtext("camera/triggered") not in ("true","1"),"CAMERA")
        need(float(sensors["hls_lfcd_lds"].findtext("update_rate"))==10 and float(sensors["tb3_imu"].findtext("update_rate"))==200,"SENSORS")
        world=ET.parse(static/"world.sdf").getroot();pl=[v for v in world.iter("plugin") if v.get("name")=="smartdish::A04Observer"]
        need(len(pl)==1 and pl[0].findtext("pose_transport_diagnostics")=="true","OBSERVER")
        pl[0].find("output").text="SESSION_OUTPUT";pl[0].set("filename","PINNED_OBSERVER_BINARY")
        renderer=[x.strip() for x in (root/"renderer.log").read_text().splitlines() if "OpenGL renderer string:" in x];need(len(renderer)==1 and "D3D12" in renderer[0] and "NVIDIA" in renderer[0],"RENDERER")
        digest=lambda x:hashlib.sha256(x).hexdigest()
        fp=dict(host=(root/"host.txt").read_text().strip(),renderer=renderer[0],packages=sha(root/"owner_packages.tsv"),robot=digest(ET.tostring(robot)),world=digest(ET.tostring(world)),bridge=digest(json.dumps(yaml.safe_load((static/"live_bridge.yaml").read_text()),sort_keys=True).encode()),params=normalized_params(static,e,SOURCE,RUN),map=e["map_sha256"],localization=e["localization_map_sha256"],observer=e["observer_plugin_sha256"],rviz_fps=e["qw02_rviz_fps"],perf_profile=e["perf_runtime_manifest"]["profile_contract"]["profile"],route_contract="P3_ROUTE_ADMISSION_V2")
        return dict(values=fp,mismatched_keys=[k for k in fp if fp[k]!=b1["fingerprint"][k]],matched=fp==b1["fingerprint"])
    section("configuration",fingerprint)
    if result["sections"]["native_metrics"]["status"]=="MEASURED":
        w=result["sections"]["native_metrics"]["value"]
        result["exploratory_delta_pp"]={k:(w[k]["native_rtf"]-b1["all_metrics"][k]["native_rtf"])*100 for k in w}
    return result

def main():
    repo=Path(__file__).resolve().parents[1]
    b1=repo/B1_PATH
    need(sha(b1)==B1_HASH,"B1_RECEIPT_SHA")
    source=Path.home()/".local/state/smartdish-e-product"/SOURCE/"runs"/RUN
    with tempfile.TemporaryDirectory(prefix="p3-a1-explore-") as d:
        root,identity=intake_qw08(source/"a04-live.tar.gz",source/"a04-live.tar.gz.sha256",d)
        result=analyze(root,identity,js(b1))
    print(json.dumps(result,allow_nan=False,sort_keys=True))
if __name__=="__main__":main()
