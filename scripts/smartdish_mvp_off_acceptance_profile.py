"""A01 formal OFF profile provenance and manual-request contract; no launch."""
import argparse
import hashlib
import json
import os
import re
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
    "SMARTDISH_E_MVP_PROFILE", "SMARTDISH_E_QW08_CAMERA_MODE",
    "SMARTDISH_MVP_I3_DIAGNOSTIC_DEPTH", "SMARTDISH_QW_P3_ARM",
    "SMARTDISH_QW_P3_RELEASE_JOIN", "SMARTDISH_QW_P4_FACTOR",
    "SMARTDISH_P4_NATIVE_RELEASE", "SMARTDISH_I5_SERVER_PROBE_SO",
    "SMARTDISH_I5_SERVER_PROBE_TRACE", "SMARTDISH_I5_SERVER_PROBE_DART",
    "SMARTDISH_I5_BRIDGE_SPLIT_MANIFEST", "SMARTDISH_I5_P04_LAUNCH_PARTITION",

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
    need(not any(k in env for k in FORBIDDEN),"CONFLICTING_SCOPE")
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

FORMAL_RELEASE="docs/reports/smartdish/e/performance/MVP_OFF_ACCEPTANCE_RELEASE.json"
FORMAL_SCOPE="MVP_OFF_ACCEPTANCE_MANUAL_CANDIDATE_V1"
DELEGATE_FLAG="SMARTDISH_E_MVP_OFF_SENTINELX_DELEGATED"
DELEGATED_SCOPE="SENTINELX_A03_OWNER_AUTHORIZED"
def delegated(env):
    if DELEGATE_FLAG not in env:return False
    need(env[DELEGATE_FLAG]=="1" and selected(env) and os.geteuid()!=0
         and os.uname().nodename.lower()=="desktop-edhhfag","DELEGATION_SCOPE")
    return True
def operator_scope(row):
    if row.get("manual_owner_only") is True:
        need("delegated_run_id" not in row and "operator_scope" not in row,"MANUAL_SCOPE")
        return "MANUAL_OWNER"
    check(row,dict(manual_owner_only=False,operator_scope=DELEGATED_SCOPE,
                   authorization="USER_EXPLICIT_A03_SENTINELX_ONE_RUN"))
    need(RUN_ID.fullmatch(row.get("delegated_run_id","")) and row["delegated_run_id"]!=RUN,"DELEGATED_RUN")
    return DELEGATED_SCOPE
def require_operator(row,env,run=None):
    actual=DELEGATED_SCOPE if delegated(env) else "MANUAL_OWNER"
    need(actual==operator_scope(row),"OPERATOR_SCOPE")
    if actual==DELEGATED_SCOPE and run is not None:need(row["delegated_run_id"]==run,"DELEGATED_RUN")
    return actual
READY="READY_MVP_OFF_MANUAL_OWNER_ACCEPTANCE"
HEX40=re.compile("[a-f0-9]{40}")
HEX64=re.compile("[a-f0-9]{64}")
RUN_ID=re.compile("[0-9]{8}T[0-9]{6}Z-[0-9]+")
def selected(env):
    if FLAG not in env:return False
    need(env[FLAG]==PROFILE,"UNKNOWN_PROFILE")
    return True

def release_row(root,pin):
    """Only a later exact A02 release commit can enable the manual path."""
    root=Path(root)
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=15).strip()
    need(HEX40.fullmatch(pin or "") and git("rev-parse","HEAD")==pin
         and not git("status","--porcelain","--untracked-files=no"),"SOURCE_PIN")
    f=root/FORMAL_RELEASE
    need(f.is_file() and not f.is_symlink(),"RUNTIME_NOT_RELEASED")
    r=json.loads(f.read_bytes());parent=git("rev-parse","HEAD^")
    check(r,dict(profile=PROFILE,scope=FORMAL_SCOPE,status=READY,
                 tested_source_sha=parent,
                 dispatch_authorized=False,product_acceptance=False,owner_acceptance="HOLD"))
    operator_scope(r)
    need(set(git("diff","--name-only","HEAD^","HEAD").splitlines())=={FORMAL_RELEASE,LEDGER},
         "RELEASE_DIFF")
    ledger=json.loads((root/LEDGER).read_bytes())
    check(ledger["next"],dict(status=READY,claim=None,job=None,dispatch_authorized=False))
    check(ledger,dict(product_acceptance=False,owner_acceptance="HOLD"))
    q=ledger["product_first"]["off_acceptance_a01"]
    check(q,dict(runtime_wiring=True,a02="PASS_INDEPENDENT_QUALIFICATION"))
    need(HEX64.fullmatch(r["native_binary_sha256"]) and HEX40.fullmatch(r["qualified_code_sha"]),
         "RELEASE_HASH")
    need(r["qualified_code_sha"]==q["qualified_code_sha"]
         and r["native_binary_sha256"]==q["native_binary_sha256"],"RELEASE_LEDGER_BIND")
    rel=r["a02_receipt"]
    need(isinstance(rel,str) and rel.startswith("docs/reports/smartdish/e/performance/evidence/")
         and ".." not in Path(rel).parts and (root/rel).is_file() and not (root/rel).is_symlink(),
         "A02_RECEIPT_PATH")
    raw=(root/rel).read_bytes()
    need(hashlib.sha256(raw).hexdigest()==r["a02_receipt_sha256"]==q["a02_receipt_sha256"],
         "A02_RECEIPT_HASH")
    check(json.loads(raw),dict(status="PASS_INDEPENDENT_QUALIFICATION",
          source_sha=r["qualified_code_sha"],native_binary_sha256=r["native_binary_sha256"],
          product_acceptance=False,owner_acceptance="HOLD"))
    subprocess.run(["git","-C",str(root),"merge-base","--is-ancestor",r["qualified_code_sha"],parent],
                   check=True,timeout=15)
    need(all(x.startswith("docs/") for x in git("diff","--name-only",r["qualified_code_sha"],parent).splitlines()),
         "POST_QUALIFICATION_CODE_DRIFT")
    preflight(root)
    return r

def route_from_release(r,pin,run):
    need(HEX40.fullmatch(pin or "") and RUN_ID.fullmatch(run or "") and run!=RUN,"NEW_MANUAL_SESSION")
    from smartdish_mvp_i5_full_owner_probe import P00_SPEC
    return dict(scope=FORMAL_SCOPE,mode="B_NATIVE",source_sha=pin,run_id=run,
        tested_source_sha=r["tested_source_sha"],claim_id="MANUAL_OWNER_"+run,
        depth=16,settle_s=.25,mppi_batch=1500,native_binary_sha256=r["native_binary_sha256"],
        detailed_ecm=True,physics_step_ns=2000000,bridge_partition=RELEASE_FIELDS["bridge_partition"],
        i5_server_probe=dict(P00_SPEC),dds_stop_reliable=True,stop_odom_history_depth=32,
        p01_contact_native=True,p01_odom_writer_depth=64,p02_solver_affinity=[12,13],
        product_acceptance=False,motion_authorization="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY")

def admit(env,pin,run,root=None):
    if not selected(env):return None
    root=Path(root or Path(__file__).resolve().parents[1])
    need(os.geteuid()!=0 and env.get("WSL_DISTRO_NAME") and env.get("DISPLAY")
         and env.get("CI","").lower()!="true" and not env.get("GITHUB_ACTIONS")
         and not any(k in env for k in FORBIDDEN),"RUNTIME_SCOPE")
    need(all(env.get(k)==v for k,v in OPTIONS.items()),"RUNTIME_OPTIONS")
    need(env.get("SMARTDISH_E_SOURCE_SHA")==pin==env.get("SMARTDISH_E_OWNER_RELEASE_SHA")
         and env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")==run
         and env.get("GZ_PARTITION")=="smartdish_a04_owner_"+run
         and env.get("SMARTDISH_E_MODEL_MODE")=="off"
         and env.get("SMARTDISH_E_OWNER_CONSENT")=="YES-E-OFF-TEST-GO"
         and env.get("SMARTDISH_E_PERF_PROFILE")=="ACCEPT"
         and env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","RUNTIME_ID")
    domain=env.get("ROS_DOMAIN_ID","")
    need(domain.isdecimal() and 80<=int(domain)<=179,"RUNTIME_DOMAIN")
    row=release_row(root,pin);require_operator(row,env,run)
    return route_from_release(row,pin,run)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",required=True)
    parser.add_argument("--entry-pin")
    a=parser.parse_args()
    if a.entry_pin:
        need(manual_request(os.environ,kernel=Path("/proc/sys/kernel/osrelease").read_text(),
                            tty=os.isatty(0),euid=os.geteuid()),"ENTRY_FLAG")
        row=release_row(a.repo,a.entry_pin)
        scope=require_operator(row,os.environ)
        if scope==DELEGATED_SCOPE:print("MVP_OFF_ACCEPTANCE_DELEGATED_RELEASE_VERIFIED")
        else:print("MVP_OFF_ACCEPTANCE_MANUAL_RELEASE_VERIFIED")
    else:print(json.dumps(preflight(a.repo),indent=2,sort_keys=True))
