"""Fixed, read-only qualification suites for active QW and main-sync candidate."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REQUEST=ROOT/".github/smartdish/qw_qualification/request.json"
UI=("test_smartdish_e_qw02_ui_event_bridge.py","test_smartdish_e_qw02_ui_journal.py","test_smartdish_e_product_owner_off.py","test_smartdish_e_arch_safety_executor.py","test_smartdish_qw02_event_ui_rtf_join.py")
CAMERA=("test_smartdish_qw02_camera_policy.py","test_smartdish_qw02_table_camera_contract.py","test_smartdish_qw08_runtime.py","test_smartdish_qw08_archive_review.py")
CORE=("test_smartdish_e_rtf80_gate.py","test_smartdish_qw06_profile_candidate.py","test_smartdish_qw_to_return_p1.py","test_smartdish_qw_to_return_p1_review.py","test_smartdish_qw_to_return_p2.py","test_smartdish_qw_to_return_p2_schedstat.py","test_smartdish_qw_to_return_p3_gate.py","test_smartdish_qw_to_return_p3_admission.py","test_smartdish_qw_to_return_p3_runtime.py","test_smartdish_qw_to_return_p3_driver.py","test_smartdish_qw_to_return_p3_review.py","test_smartdish_qw_to_return_p3_localization_start.py","test_smartdish_qw_p3_observer_contract.py","test_smartdish_qw_p4_mppi.py","test_smartdish_qw_p4_native_route.py")
INFRA=(".github/smartdish/rtf04_resume/test_native_lifecycle.py",".github/smartdish/rtf51_recovery/test_level5_reconcile.py",".github/smartdish/rtf51_recovery/test_smartdish_e_rtf80_product_spool.py",".github/smartdish/rtf80_continue/test_gate.py",".github/smartdish/rtf80_continue/test_offline_tf.py",".github/smartdish/test_rtf80_watchdog.py",".github/smartdish/test_watchdog_trigger.py")
def main():
    r=json.loads(REQUEST.read_text())
    assert set(r)=={"schema","profile","request_id"} and r["schema"]==1 and isinstance(r["request_id"],str) and r["request_id"]
    profile=r["profile"];assert profile in ("UI","CAMERA","QW_COMPONENTS","MAIN_SYNC")
    branch=os.environ["GITHUB_REF_NAME"]
    probe=(branch=="feat/smartdish-qw-copilot-continuation" and os.environ.get("QW_CONTINUATION_PROBE")=="true" and os.environ.get("GITHUB_EVENT_NAME")=="workflow_dispatch")
    assert branch in ("feat/smartdish-rtf-qw-recovery","integration/smartdish-qw-main-sync") or probe
    assert profile!="MAIN_SYNC" or branch=="integration/smartdish-qw-main-sync"
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()==os.environ["GITHUB_SHA"]
    names=UI if profile=="UI" else CAMERA if profile=="CAMERA" else UI+CAMERA+CORE
    if probe:
        assert profile=="QW_COMPONENTS"
        names += ("test_smartdish_qw_copilot_scope.py","test_smartdish_qw_terminal.py","test_smartdish_qw_ci_collect.py","test_smartdish_qw_local_spool.py","test_smartdish_qw_local_receipt.py","test_smartdish_qw_relay_probe.py","test_smartdish_qw_local_recover.py")
    paths=[ROOT/"tests"/n for n in names]
    if profile=="MAIN_SYNC":paths += [ROOT/n for n in INFRA]
    results=[];out=ROOT/"proof";out.mkdir(exist_ok=True)
    for p in paths:
        assert p.is_file(),p
        cmd=[sys.executable,"-m","unittest","discover","-s",str(p.parent),"-p",p.name,"-v"]
        # Historical infrastructure tests import the exact candidate runtime and spawn children.
        env=os.environ.copy();env["PYTHONPATH"]=str(ROOT/"scripts");env["PYTHONNOUSERSITE"]="1"
        x=subprocess.run(cmd,cwd=ROOT,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (out/(p.name+".log")).write_text(x.stdout);print(x.stdout,flush=True)
        results.append(dict(path=str(p.relative_to(ROOT)),exit=x.returncode))
    report=dict(source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],profile=profile,request_id="INERT_QUALIFICATION_PROBE" if probe else r["request_id"],results=results,component_pass=all(x["exit"]==0 for x in results),scope="COMPONENT_REGRESSION_ONLY",product_acceptance=False,goal_pass=False)
    (out/"result.json").write_text(json.dumps(report,indent=2)+"\n")
    return 0 if report["component_pass"] else 1
if __name__=="__main__":sys.exit(main())
