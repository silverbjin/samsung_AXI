"""Independent sealed-archive stationary I3 review, never motion authority."""
import argparse,gzip,hashlib,json,tempfile
from pathlib import Path
from smartdish_mvp_i3_live_no_goal import SCOPE,HEX40,RUN,HEX64
from smartdish_mvp_i2_mppi_profile import CANDIDATE_PARAMS
from smartdish_qw08_archive_review import intake_qw08,sha,js
from smartdish_e_rtf80_gate import window
from smartdish_mvp_gazebo_teardown import evaluate
from smartdish_qw02_shutdown_discriminator import audit as audit_ecm

def need(ok,code):
    if not ok:raise ValueError("MVP_I3_STATIONARY_REVIEW_"+code)
def review_core(e,w,release,n,t,pump,settle,log,binary_sha):
    pin=release["source_sha"];run=release["run_id"]
    need(e["source_sha"]==w["source_sha"]==settle["source_sha"]==t["source_sha"]==pin and e["run_id"]==w["run_id"]==settle["run_id"]==t["run_id"]==run,"ID")
    need(e["mvp_i3_stationary_admission"]==release and all(w.get(k)==v for k,v in release.items()) and w["scope"]==settle["scope"]==SCOPE,"RELEASE")
    need(e["motion_authorized"] is False and e["ai_enabled"] is False and e["product_acceptance"] is False and e["goal_pass"] is False and e["navigate_to_pose_goals_sent"]==e["velocity_commands_published"]==w["nav_goals"]==w["direct_velocity"]==0,"SCOPE")
    need(e["p3_runtime_preflight"]["motion_authorized"] is False and e["moving"]["nav_quiescent"] is True and e["stationary"]["cmd_nonzero_count"]==0 and e["stationary"]["stop_verified"] is True,"STATIONARY")
    need(type(w["start_ns"]) is int and type(w["end_ns"]) is int and w["end_ns"]-w["start_ns"]>=30_000_000_000,"DURATION")
    b=e["mvp_i3_live_batch"]["configuration"];v=b["live"]
    need(type(v["actual"]) is int and v["actual"]==v["expected"]==1500 and v["match"] is True and v["source_sha"]==pin and v["run_id"]==run and b["profile"]["candidate_params"]==CANDIDATE_PARAMS,"MPPI")
    need(binary_sha==release["native_binary_sha256"] and log.splitlines().count("MVP_I3_LIVE_DEPTH=16")==1 and settle["depth"]==16 and .25<=settle["elapsed_s"],"ACTIVATION")
    need(t["error"] is None and t["fault"] is None and n["status"]=="COMPLETE" and n["qos_events"]==0 and n["received"]==n["committed"]==t["accepted"] and n["received"]>0,"NATIVE")
    need(pump["error"] is None and 0<pump["high_water_chunks"]<=pump["capacity_chunks"]==128,"PUMP")
    return dict(received=n["received"],committed=n["committed"],qos_events=0,depth=16,mppi_batch=1500,pump_high_water=pump["high_water_chunks"],settle_s=settle["elapsed_s"])
def review(root,release):
    p=root/"session";a=p/"architecture_shadow";d=a/"safety/native_ingress"
    e=js(p/"evidence.json");w=js(p/"mvp_i3_native_measure_window.json")
    stats=review_core(e,w,release,js(d/"native.json"),js(a/"safety/native_terminal.json"),js(d/"pump_receipt.json"),js(d/"startup_settle.json"),(d/"native.log").read_text(),sha(root/"native_ingress/p4_native_ingress"))
    need(e["quiescence"]["paused"] and e["quiescence"]["clock_quiescent"] and e["launch_writer_shutdown"]["all_writers_exited"] and e["cleanup"]=={"exit":0,"forced":False} and len(e["lifecycle_shutdown"])==3 and set(e["lifecycle_shutdown"].values())=={"ACK"},"CLEANUP")
    sup=js(root/"supervisor.json");clean=js(root/"archive_cleanup.json")
    need(sup["reason"] is None and sup["cleanup"]["clean"] and clean["clean"] and not clean["forced_pids"] and not sup["cleanup"]["forced_pids"],"RESIDUAL")
    proc=js(a/"processes.json");need(not proc["errors"] and all(x["early_exit"] is None and x["exit"]==0 and not x["forced"] for x in proc["children"].values()),"OBSERVER")
    probe=js(a/"perf_native.json");rec=js(a/"perf_native_receipt.json")
    need(probe["source_sha"]==rec["source_sha"]==release["source_sha"] and probe["run_id"]==rec["run_id"]==release["run_id"] and rec["measurement_sha256"]==sha(a/"perf_native.json") and rec["child_exit"]==0 and not rec["forced"] and rec["error"] is None,"PROBE")
    need(probe["scope"]=="PERF_DIAGNOSTIC_ONLY" and probe["status"]=="MEASURED_REVIEW_REQUIRED" and probe["native_stats_received"]==len(probe["native_stats"]) and not probe["native_stats_truncated"] and probe["callback_errors"]==0,"STATS")
    m=window(probe["native_stats"],w["start_ns"],w["end_ns"]);need(m["samples"]>=80 and .95<=m["native_real_to_steady"]<=1.05,"COVERAGE")
    with gzip.open(a/"safety/history.jsonl.gz","rt") as f:rows=[x for line in f if w["start_ns"]<=round((x:=json.loads(line))["steady_s"]*1e9)<=w["end_ns"]]
    need(len(rows)>=2 and all(x["verdict"]["checks"]["ARCH_REQUIRED_SENSOR_INPUT_HEALTH"]["status"]=="PASS" for x in rows),"INPUT_HEALTH")
    shutdown=e["first_error"]
    teardown=evaluate(e);need(teardown["pass_gate"],"LAUNCH_CHILD")
    if shutdown is not None:
        need(shutdown=="RuntimeError('P3_SHUTDOWN_RED')" and teardown["waived"] and js(p/"evidence.progress.json")["verdict"]=="ACTUAL_E_MISSION_COMPLETE_PENDING_SHUTDOWN","UNRELATED_RED")
    ecm=audit_ecm(p/"ecm_ticks.tsv");need(ecm["rows"]>0 and ecm["bad"]==ecm["gaps"]==0,"ECM_INTEGRITY")
    return dict(scope="MVP_I3_STATIONARY_INDEPENDENT_REVIEW_ONLY",source_sha=release["source_sha"],run_id=release["run_id"],claim_id=release["claim_id"],activation=stats,health_samples=len(rows),stationary_rtf=m,shutdown=shutdown,decision="STATIONARY_LIVE_PASS",teardown=teardown,ecm_audit=ecm,live_dds_source_denominator="NOT_MEASURED",mission_rtf="NOT_MEASURED",product_acceptance=False,goal_pass=False,motion_authorization="NONE")
def main():
    p=argparse.ArgumentParser();p.add_argument("--release",type=Path,required=True);p.add_argument("--archive",type=Path,required=True);p.add_argument("--archive-sha",required=True);a=p.parse_args()
    r=js(a.release);need(HEX40.fullmatch(r["source_sha"]) and RUN.fullmatch(r["run_id"]) and HEX64.fullmatch(a.archive_sha),"ARG")
    need(sha(a.archive)==a.archive_sha,"EXPECTED_ARCHIVE")
    with tempfile.TemporaryDirectory(prefix="i3-stationary-review-") as tmp:
        root,i=intake_qw08(a.archive,a.archive.with_name(a.archive.name+".sha256"),tmp)
        print(json.dumps(review(root,r)|i,indent=2,allow_nan=False))
if __name__=="__main__":main()
