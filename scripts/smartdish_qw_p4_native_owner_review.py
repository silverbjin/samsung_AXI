#!/usr/bin/env python3
"""Independent stationary RTF review. Not mission RTF or owner acceptance."""
import argparse,gzip,json,math,tempfile,hashlib,subprocess
from xml.etree import ElementTree as ET
from pathlib import Path
from smartdish_qw08_archive_review import intake_qw08,normalized_params,sha,js
from smartdish_e_rtf80_gate import window
def need(ok,code):
    if not ok:raise ValueError("P4_NATIVE_QA_"+code)
def review(root,claim,mode):
    p=root/"session";a=p/"architecture_shadow";e=js(p/"evidence.json");w=js(p/"p4_native_measure_window.json");pin=claim["source"];arm=claim["arms"][mode];run=arm["run_id"]
    need(w["source_sha"]==e["source_sha"]==pin and w["run_id"]==e["run_id"]==run and w["claim_id"]==arm["id"] and w["release_join"]==claim["join"] and w["mode"]==mode,"ID")
    need(e["motion_authorized"] is False and e["ai_enabled"] is False and e["product_acceptance"] is False and e["goal_pass"] is False and e["navigate_to_pose_goals_sent"]==e["velocity_commands_published"]==w["nav_goals"]==w["direct_velocity"]==0,"SCOPE")
    need(e["p3_runtime_preflight"]["motion_authorized"] is False and e["moving"]["nav_quiescent"] is True and e["stationary"]["cmd_nonzero_count"]==0,"STATIONARY")
    need(e["quiescence"]["paused"] and e["quiescence"]["clock_quiescent"] and e["launch_writer_shutdown"]["all_writers_exited"] and e["cleanup"]=={"exit":0,"forced":False} and len(e["lifecycle_shutdown"])==3 and set(e["lifecycle_shutdown"].values())=={"ACK"},"CLEANUP")
    sup=js(root/"supervisor.json");clean=js(root/"archive_cleanup.json")
    need(sup["reason"] is None and sup["cleanup"]["clean"] and clean["clean"] and not clean["forced_pids"] and not sup["cleanup"]["forced_pids"],"RESIDUAL")
    if e["first_error"] is not None:
        need(e["first_error"]=="RuntimeError('P3_SHUTDOWN_RED')" and e["launch_child_review"]["faults"]==["CRASH_OR_KILL:[gazebo-3] Segmentation fault (core dumped)"],"UNRELATED_RED")
    proc=js(a/"processes.json");need(not proc["errors"] and all(x["early_exit"] is None and x["exit"]==0 and not x["forced"] for x in proc["children"].values()),"OBSERVER")
    probe=js(a/"perf_native.json");receipt=js(a/"perf_native_receipt.json")
    need(probe["source_sha"]==receipt["source_sha"]==pin and probe["run_id"]==receipt["run_id"]==run and receipt["measurement_sha256"]==sha(a/"perf_native.json") and receipt["child_exit"]==0 and not receipt["forced"] and receipt["error"] is None,"PROBE")
    need(probe["scope"]=="PERF_DIAGNOSTIC_ONLY" and probe["status"]=="MEASURED_REVIEW_REQUIRED" and probe["native_stats_received"]==len(probe["native_stats"]) and not probe["native_stats_truncated"] and probe["callback_errors"]==0,"STATS")
    need(w["end_ns"]-w["start_ns"]>=30_000_000_000,"DURATION")
    m=window(probe["native_stats"],w["start_ns"],w["end_ns"])
    need(m["samples"]>=80 and .95<=m["native_real_to_steady"]<=1.05,"COVERAGE")
    with gzip.open(a/"safety/history.jsonl.gz","rt") as f:
        rows=[x for line in f if w["start_ns"]<=round((x:=json.loads(line))["steady_s"]*1e9)<=w["end_ns"]]
    need(len(rows)>=2 and all(x["verdict"]["checks"]["ARCH_REQUIRED_SENSOR_INPUT_HEALTH"]["status"]=="PASS" for x in rows),"INPUT_HEALTH")
    if mode=="B_NATIVE":
        n=js(a/"safety/native_ingress/native.json");t=js(a/"safety/native_terminal.json")
        need(t["error"] is None and t["fault"] is None and n["status"]=="COMPLETE" and n["qos_events"]==0 and n["received"]==n["committed"]==t["accepted"] and n["received"]>0,"NATIVE_TERMINAL")
    else:
        need(not (a/"safety/native_terminal.json").exists(),"BASELINE_NATIVE")
        n=None
    static=p/"static"
    for name,key in (("world.sdf","world_sha256"),("transfer_robot.sdf","robot_sha256"),("live_bridge.yaml","bridge_sha256")):
        need(sha(static/name)==e[key],"STATIC_HASH")
    world=ET.parse(static/"world.sdf").getroot();pl=[v for v in world.iter("plugin") if v.get("name")=="smartdish::A04Observer"]
    need(len(pl)==1 and pl[0].findtext("pose_transport_diagnostics")=="true","WORLD_OBSERVER")
    pl[0].find("output").text="SESSION_OUTPUT";pl[0].set("filename","PINNED_OBSERVER_BINARY")
    renderer=[x.strip() for x in (root/"renderer.log").read_text().splitlines() if "OpenGL renderer string:" in x]
    need(len(renderer)==1 and "D3D12" in renderer[0] and "NVIDIA" in renderer[0],"RENDERER")
    fp={k:e[k] for k in ("robot_sha256","bridge_sha256","map_sha256","localization_map_sha256","observer_plugin_sha256","qw02_rviz_fps","front_camera_policy")}
    fp["world_normalized"]=hashlib.sha256(ET.tostring(world)).hexdigest()
    fp["params"]=normalized_params(static,e,pin,run)
    fp["packages"]=sha(root/"owner_packages.tsv")
    fp["renderer"]=renderer[0];fp["host"]=(root/"host.txt").read_text().strip()
    fp["profile"]=e["perf_runtime_manifest"]["profile_contract"]["profile"]
    if mode=="B_NATIVE" and (a/"safety/native_ingress/pump_receipt.json").exists():
        pump=js(a/"safety/native_ingress/pump_receipt.json")
        need(pump["error"] is None and 0<pump["high_water_chunks"]<=pump["capacity_chunks"]==128,"PUMP")
        n["pump"]=pump
    return dict(mode=mode,run_id=run,source_sha=pin,metrics=m,fingerprint=fp,health_samples=len(rows),native=n,shutdown=e["first_error"],product_acceptance=False)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("claim",type=Path);ap.add_argument("--baseline-claim",type=Path);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    c=js(a.claim);arms=[]
    base=js(a.baseline_claim) if a.baseline_claim else c
    for mode,claim in (("A_PYTHON",base),("B_NATIVE",c)):
        r=Path.home()/".local/state/smartdish-e-product"/claim["source"]/"runs"/claim["arms"][mode]["run_id"]
        with tempfile.TemporaryDirectory(prefix="p4-native-qa-") as d:
            root,i=intake_qw08(r/"a04-live.tar.gz",r/"a04-live.tar.gz.sha256",d)
            v=review(root,claim,mode)|i;arms.append(v);print(json.dumps(v),flush=True)
    need(arms[0]["fingerprint"]==arms[1]["fingerprint"],"FINGERPRINT")
    diff=subprocess.check_output(["git","diff","--name-only",base["source"],c["source"]],text=True).splitlines()
    allowed={"scripts/p4_native_sensor_contact/continuous_ingress.py","scripts/p4_native_sensor_contact/socket_pump.py","scripts/p4_native_sensor_contact/test_socket_pump.py","scripts/smartdish_qw_p4_native_owner.py","scripts/smartdish_qw_p4_native_owner_review.py"}
    need(all(p in allowed or p.startswith("docs/") for p in diff),"RUNTIME_DIFF")
    result=dict(runtime_diff=diff,scope="MATCHED_OWNER_GUI_STATIONARY_ONLY",arms=arms,delta_pp=100*(arms[1]["metrics"]["native_rtf"]-arms[0]["metrics"]["native_rtf"]),full_mission_rtf="NOT_MEASURED",product_acceptance=False,goal_pass=False)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main()
