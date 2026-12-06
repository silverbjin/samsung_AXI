"""A01 formal OFF profile provenance and manual-request contract; no launch."""
import argparse
import json
import subprocess
from pathlib import Path

PROFILE = "MVP_OFF_ACCEPTANCE_V1"
FLAG = "SMARTDISH_E_MVP_OFF_ACCEPTANCE_PROFILE"
PIN = "0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55"
TESTED = "b42b9edeebc6a6b5e83787eb4d377cbe6b2f29db"
TRANSITION = "c67c1b28e338812c0d4a0e9c7fc7016e7ef93e74"
RUN = "20261206T135352Z-435"
ARCHIVE = "b5d58a340a4ce3b7047549669b4b117f1437378d66e65662958bcdb9c405b9d3"
RELEASE = "docs/reports/smartdish/e/performance/MVP_G06_OWNER_DIAGNOSTIC_RELEASE.json"
LEDGER = "docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
EVIDENCE = "docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_off_acceptance_transition_20261206.json"
OPTIONS = {
    "SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER": "1",
    "SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT": "1",
    "SMARTDISH_E_RTF05_OFFLINE_TF": "1",
    "SMARTDISH_E_RTF07_PASSIVE_RVIZ": "1",
    "SMARTDISH_E_QW02_RVIZ_FPS": "10",
}
FORBIDDEN = (
    "SMARTDISH_E_SENTINELX_DEV_OFF", "SMARTDISH_E_SENTINELX_OFF_PROFILE",
    "SMARTDISH_E_MVP_OWNER_ECM_DIAG", "SMARTDISH_E_DIAGNOSTIC_RUN_ID",
    "SMARTDISH_MVP_I3_LIVE_ROUTE", "SMARTDISH_MVP_I3_LIVE_NO_GOAL",
    "SMARTDISH_QW_P3_PHASE", "SMARTDISH_P4_NATIVE_MODE",
    "SMARTDISH_E_CI_PRODUCT_OFF", "SMARTDISH_E_CI_SYNTHETIC_L2",
    "SMARTDISH_E_MVP_QA_COMPACT", "SMARTDISH_E_MVP_ECM_SCREEN",
    "SMARTDISH_E_ARCH_CONTACT_NATIVE", "SMARTDISH_E_RTF06_TF_INGRESS",
    "SMARTDISH_C_V1_CHECKPOINT", "SMARTDISH_E_C_SITE_PACKAGES",
    "SMARTDISH_E_FIXTURE_SHA", "LD_PRELOAD",
)
RELEASE_FIELDS = dict(
    status="COMPONENT_QUALIFIED_EXPLICIT_DIAGNOSTIC_ONLY",
    scope="MVP_I3_C_I4_INTEGRATED_GUI_OFF_ROUTE_DIAGNOSTIC_ONLY",
    tested_source_sha=TESTED, run_id=RUN, product_acceptance=False,
    owner_acceptance="HOLD", strict_b="NOT_RUN",
    component_conclusion="success", component_artifact_verified=True,
    component_run=47657410501, physics_step_ns=2000000,
    bridge_partition="CONTACT_ONLY_SEPARATE_BRIDGE_V1", mppi_batch=1500,
    native_ingress="B_NATIVE_DEPTH16", odom_boundary="I1_SHARED_ORIGINAL_ODOM",
    optimization_flags=OPTIONS, wall_limit_s=1200)
CLAIM_FIELDS = dict(
    run_id=RUN, scope=RELEASE_FIELDS["scope"], tested_source_sha=TESTED,
    physics_step_ns=2000000, bridge_partition=RELEASE_FIELDS["bridge_partition"],
    stop_odom_reliability="RELIABLE", stop_odom_history_depth=32,
    p01_odom_writer_depth=64, p01_contact_native=True, p02_solver_affinity=[12,13],
    transport="LOCALHOST_DEFAULT", product_acceptance=False)
ROUTE_FIELDS = dict(depth=16, settle_s=.25, detailed_ecm=True,
                    teardown_policy="OWNER_20261205_GAZEBO_TEARDOWN_DIAGNOSTIC_ONLY")
PROBE_FIELDS = dict(collision_detector="bullet", attribution_enabled=False)

def need(ok, reason):
    if not ok:
        raise ValueError("MVP_OFF_ACCEPTANCE_"+reason)

def check(row, expected):
    for k, v in expected.items():
        need(k in row and type(row[k]) is type(v) and row[k] == v, "PROFILE_"+k.upper())

def historical_profile(release, ledger):
    """Project historical runtime settings; never transfer its claim or authority."""
    check(release, RELEASE_FIELDS)
    n=ledger["next"]
    check(n, {"status":"MVP_I3_C_I4_ROUTE_CLAIMED"})
    c=n["claim"]
    check(c, CLAIM_FIELDS | {"id":release["i3_route"]["claim_id"]})
    need(not any(k in c for k in ("p03_nav_composition","p04_launch_partition","p05_solver_mask")),
         "UNEXPECTED_VARIANT")
    check(release["i3_route"], ROUTE_FIELDS)
    check(release["i5_server_probe"], PROBE_FIELDS)
    return dict(profile=PROFILE, reference_release_sha=PIN, reference_tested_sha=TESTED,
                reference_run_id=RUN, reference_archive_sha256=ARCHIVE,
                physics_step_ns=2000000, collision_detector="bullet",
                bridge_partition=release["bridge_partition"], mppi_batch=1500,
                native_ingress_depth=16, native_settle_s=.25, stop_odom_reliability="RELIABLE",
                stop_odom_reader_depth=32, odom_writer_depth=64, solver_affinity=[12,13],
                transport="LOCALHOST_DEFAULT", detailed_ecm=True, qa_profile="QA_FULL",
                ai_mode="OFF", options=dict(OPTIONS), operator_scope="MANUAL_OWNER",
                teardown_policy=ROUTE_FIELDS["teardown_policy"], wall_limit_s=1200,
                launch_authorized=False, product_acceptance=False, owner_acceptance="HOLD",
                scope="A01_READ_ONLY_PROFILE_PREPARATION_NOT_RELEASE")

def manual_request(env, *, kernel, tty, euid):
    """Validate request shape only; no release, consent or launch authority."""
    if FLAG not in env:
        return False
    need(env[FLAG]==PROFILE,"UNKNOWN_PROFILE")
    need(tty and euid!=0 and "microsoft" in kernel.lower() and
         bool(env.get("WSL_DISTRO_NAME")) and bool(env.get("DISPLAY")) and
         env.get("CI","").lower()!="true" and not env.get("GITHUB_ACTIONS"),
         "MANUAL_TTY_GUI")
    need(not any(env.get(k) not in (None,"","0") for k in FORBIDDEN),"CONFLICTING_SCOPE")
    need(not any(k in env for k in OPTIONS),"EXTERNAL_OPTION_OVERRIDE")
    return True

def preflight(root):
    root=Path(root)
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=15).strip()
    need(git("rev-parse",PIN+"^")==TESTED,"REFERENCE_PARENT")
    for pin in (PIN,TRANSITION):
        subprocess.run(["git","-C",str(root),"merge-base","--is-ancestor",pin,"HEAD"],
                       check=True,timeout=15)
    m=historical_profile(json.loads(git("show",PIN+":"+RELEASE)),
                         json.loads(git("show",PIN+":"+LEDGER)))
    e=json.loads(git("show",TRANSITION+":"+EVIDENCE))
    check(e,dict(source_sha=PIN,run_id=RUN,archive_sha256=ARCHIVE,
                 product_acceptance=False,owner_acceptance="HOLD"))
    return m | dict(source_head=git("rev-parse","HEAD"),historical_evidence_sha=TRANSITION)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",required=True)
    print(json.dumps(preflight(parser.parse_args().repo),indent=2,sort_keys=True))
