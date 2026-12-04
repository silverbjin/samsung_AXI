"""Explicit WSL2 GUI OFF ECM diagnostic. No new motion or final acceptance authority."""
import json,os,subprocess
from pathlib import Path
FLAG="SMARTDISH_E_MVP_OWNER_ECM_DIAG"
SCOPE="OWNER_WSL2_GUI_ECM_OFF_NATIVE_RTF_DIAGNOSTIC_ONLY"
VERDICT="E_MVP_OWNER_OFF_ECM_DIAGNOSTIC_COMPLETE_NOT_ACCEPTANCE"
RELEASE="docs/reports/smartdish/e/performance/MVP_G06_OWNER_DIAGNOSTIC_RELEASE.json"
BASE="MVP_ECM_DIAG"
INTEGRATED="MVP_LIGHT_INTEGRATED"
OPT_FLAGS={"SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER":"1","SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT":"1","SMARTDISH_E_RTF05_OFFLINE_TF":"1","SMARTDISH_E_RTF07_PASSIVE_RVIZ":"1","SMARTDISH_E_QW02_RVIZ_FPS":"10"}
FORBIDDEN=("SMARTDISH_E_MVP_PROFILE","SMARTDISH_E_MVP_ECM_SCREEN","SMARTDISH_E_MVP_QA_COMPACT","SMARTDISH_E_MVP_OFF_BASELINE","SMARTDISH_E_QW08_CAMERA_MODE","SMARTDISH_QW_P3_PHASE","SMARTDISH_P4_NATIVE_MODE","SMARTDISH_E_RTF06_TF_INGRESS","SMARTDISH_QW_P4_FACTOR","SMARTDISH_P4_NATIVE_RELEASE","SMARTDISH_E_ARCH_CONTACT_NATIVE","SMARTDISH_E_RTF04_CI_NATIVE_RECORDER")
def need(ok,code):
    if not ok:raise ValueError(code)
def selected(env):
    v=env.get(FLAG)
    if v is None:return False
    need(v=="1" and not any(env.get(k) not in (None,"","0") for k in FORBIDDEN),"MVP_OWNER_DIAG_FLAG")
    delegated(env)
    name=env.get("SMARTDISH_E_SENTINELX_OFF_PROFILE",BASE)
    if name==INTEGRATED:
        need(all(env.get(k)==v for k,v in OPT_FLAGS.items()),"MVP_OWNER_DIAG_INTEGRATED_FLAGS")
    else:
        need(all(env.get(k) in (None,"","0") for k in OPT_FLAGS if k!="SMARTDISH_E_QW02_RVIZ_FPS") and env.get("SMARTDISH_E_QW02_RVIZ_FPS","30")=="30","MVP_OWNER_DIAG_FLAG")
    return True
def delegated(env):
    flag=env.get("SMARTDISH_E_SENTINELX_DEV_OFF","0")
    name=env.get("SMARTDISH_E_SENTINELX_OFF_PROFILE")
    need((flag=="0" and name is None) or (flag=="1" and name in (BASE,INTEGRATED) and env.get(FLAG)=="1"),"MVP_OWNER_DIAG_FLAG")
    return flag=="1"
def check(env,kernel,tty,owner,*,product,ai_off,p3,fixture,container):
    need(selected(env) and product is True and ai_off is True and not p3 and not fixture and not container and isinstance(owner,dict) and owner.get("off") is True and owner.get("fixture") is False and owner.get("checkpoint") is None,"MVP_OWNER_DIAG_SCOPE")
    from smartdish_e_perf_owner_admission import check_candidate
    obs=check_candidate(env,kernel,tty,owner,product=True,container=container)
    need(obs["mode"]=="off" and env.get("SMARTDISH_E_PERF_NATIVE")=="1" and env.get("SMARTDISH_E_RTF80_MEASURE")=="1","MVP_OWNER_DIAG_PROBE")
    return True
def release(root,pin):
    root=Path(root)
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=10).strip()
    row=json.loads((root/RELEASE).read_text())
    need(row.get("status")=="COMPONENT_QUALIFIED_EXPLICIT_DIAGNOSTIC_ONLY" and row.get("product_acceptance") is False and type(row.get("local_dispatch_authorized")) is bool and row.get("strict_b")=="NOT_RUN","MVP_OWNER_DIAG_RELEASE_HOLD")
    need(git("rev-parse","HEAD")==pin and git("rev-parse","HEAD^")==row["tested_source_sha"] and not git("status","--porcelain","--untracked-files=no"),"MVP_OWNER_DIAG_RELEASE_PIN")
    from smartdish_mvp_i2_mppi_profile import admission as i2_admission,EQUIVALENCE_RECEIPT
    allowed={RELEASE,"docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json","docs/reports/smartdish/e/performance/MVP_G06_OWNER_DIAGNOSTIC_COMPONENT_JOIN_EDU_KO.md"}
    if row.get("i2_mppi") is not None:allowed.add(EQUIVALENCE_RECEIPT)
    need(set(git("diff","--name-only","HEAD^","HEAD").splitlines())<=allowed,"MVP_OWNER_DIAG_RELEASE_DIFF")
    need(row["component_conclusion"]=="success" and row["component_artifact_verified"] is True and row["ecm_reference_run"]==47263276014,"MVP_OWNER_DIAG_RELEASE_EVIDENCE")
    if delegated(os.environ):
        need(row.get("local_dispatch_authorized") is True and row.get("sentinelx_profile")==os.environ.get("SMARTDISH_E_SENTINELX_OFF_PROFILE") and (row.get("ecm_comparison") is not None or row.get("run_id")==os.environ.get("SMARTDISH_E_DIAGNOSTIC_RUN_ID")),"MVP_OWNER_DIAG_DELEGATED_RELEASE")
    if row.get("ecm_comparison") is not None:
        from smartdish_mvp_ecm_ab import arm_for_run
        need(delegated(os.environ) and os.environ.get("SMARTDISH_E_SENTINELX_OFF_PROFILE")==INTEGRATED,"MVP_OWNER_ECM_AB_SCOPE")
        arm_for_run(row,os.environ.get("SMARTDISH_E_DIAGNOSTIC_RUN_ID"))
    if row.get("i2_mppi") is not None:
        need(delegated(os.environ) and os.environ.get("SMARTDISH_E_SENTINELX_OFF_PROFILE")==INTEGRATED,"MVP_I2_DELEGATED_SCOPE")
    from smartdish_mvp_i3_live_route import requested as route_requested,check_release as route_check
    from smartdish_mvp_i3_live_admission import prepare as prior_prepare,LEDGER
    route=route_requested(os.environ)
    need(route==(row.get("i3_route") is not None),"MVP_I3_ROUTE_FLAG_RELEASE")
    if route:
        route_check(row,json.loads((root/LEDGER).read_bytes()),prior_prepare(root),pin,os.environ.get("SMARTDISH_E_DIAGNOSTIC_RUN_ID"),row["tested_source_sha"])
        return row
    i2=i2_admission(row,pin,os.environ.get("SMARTDISH_E_DIAGNOSTIC_RUN_ID"),root)
    if os.environ.get("SMARTDISH_E_SENTINELX_OFF_PROFILE")==INTEGRATED:
        need(row.get("optimization_flags")==OPT_FLAGS and row.get("mppi_batch")== (1500 if i2 else 2000) and row.get("native_ingress")=="HOLD_FULL_ROUTE" and row.get("odom_boundary")=="I1_SHARED_ORIGINAL_ODOM","MVP_OWNER_DIAG_INTEGRATED_RELEASE")
    return row
def requested(env,*,owner,product,ai_off,p3,fixture,container):
    if not selected(env):return False
    check(env,Path("/proc/sys/kernel/osrelease").read_text(),os.isatty(0),owner,product=product,ai_off=ai_off,p3=p3,fixture=fixture,container=container)
    from smartdish_e_perf_owner_admission import require_candidate
    require_candidate(owner,product=True)
    release(Path(__file__).resolve().parents[1],owner["pin"])
    from smartdish_qw_to_return_p3_runtime import verify_lock
    verify_lock(Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock")
    return True
