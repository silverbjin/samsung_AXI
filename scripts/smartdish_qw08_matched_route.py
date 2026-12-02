#!/usr/bin/env python3
"""Bounded R08 actual OFF contrast using existing approved QW07 launcher.
Stops on failed independent review. Does not grant final product acceptance."""
import argparse,datetime,json,os,re,subprocess,sys
from pathlib import Path
from smartdish_qw08_archive_review import archive,compare
from smartdish_qw02_auto_sensor_route import idle
def main():
    ap=argparse.ArgumentParser();ap.add_argument("pin");ap.add_argument("--resume-source");ap.add_argument("--first-run");ap.add_argument("--baseline-run");args=ap.parse_args()
    reviewer=args.pin;pin=args.resume_source or reviewer;repo=Path(__file__).resolve().parents[1]
    if not all(re.fullmatch("[0-9a-f]{40}",x) for x in (pin,reviewer)):raise SystemExit("PIN")
    def git(root,*args):return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
    if git(repo,"rev-parse","HEAD")!=reviewer or git(repo,"status","--porcelain","--untracked-files=no"):raise SystemExit("REVIEWER_PIN_DRIFT")
    if bool(args.resume_source)!=bool(args.first_run):raise SystemExit("RESUME_PAIR_REQUIRED")
    if args.baseline_run and (not args.first_run or not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",args.baseline_run) or args.baseline_run==args.first_run):raise SystemExit("BASELINE_RESUME_ID")
    execution_repo=repo
    if args.first_run:
        if not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",args.first_run):raise SystemExit("RUN_ID")
        subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",pin,reviewer],check=True)
        allowed={"scripts/smartdish_qw08_archive_review.py","scripts/smartdish_qw08_matched_route.py","tests/test_smartdish_qw08_archive_review.py","docs/reports/smartdish/e/performance/QW_STAGE_STATE.json","docs/reports/smartdish/e/performance/QW_R08_PHASE_RUNTIME_CYCLE3_EDU_KO.md",".github/smartdish/qw_qualification/request.json","docs/plans/QW_TO_RETURN_PAYLOAD_PHYSICS_BOTTLENECK_KO.md"}
        changed=set(git(repo,"diff","--name-only",pin,reviewer).splitlines())
        if not changed<=allowed:raise SystemExit("RUNTIME_CHANGED_REQUIRES_NEW_COMPARISON")
        execution_repo=Path.home()/"samsung_AXI_e_product_recovery"/pin
        if git(execution_repo,"rev-parse","HEAD")!=pin or git(execution_repo,"status","--porcelain","--untracked-files=no"):raise SystemExit("EXECUTION_PIN_DRIFT")
    if not idle() or os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("WSL_DISTRO_NAME"):raise SystemExit("HOST_OR_BUSY")
    state=Path.home()/".local/state/smartdish-rtf-stage-evidence"/("qw08-contrast-"+datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    state.mkdir(parents=True,exist_ok=False);arms=[];attempts=[]
    def save(status,**kw):
        row=dict(source_sha=pin,reviewer_sha=reviewer,status=status,attempts=attempts,arms=arms,goal_pass=False,owner_acceptance="HOLD",product_acceptance=False,**kw)
        tmp=state/"state.tmp";tmp.write_text(json.dumps(row,indent=2,allow_nan=False)+"\n");tmp.replace(state/"state.json")
    if args.first_run:
        for previous,kind in [(args.first_run,"TRIGGERED"),(args.baseline_run,"BASELINE")]:
            if not previous:continue
            attempt=dict(run_id=previous,mode=kind,reused_original=True);attempts.append(attempt);save("REVIEW_EXISTING")
            try:
                first=archive(pin,previous)
                if first["mode"]!=kind:raise ValueError("REUSE_ARM_MODE")
                arms.append(first)
                result=compare(arms) if len(arms)==2 else None
                attempt["review"]="PASS_DIAGNOSTIC";save("JOINED",comparison=result)
                print("QW08_REUSE_ORIGINAL",previous,first["tar_sha256"],flush=True)
            except Exception as exc:
                attempt["error"]=repr(exc);save("HOLD_REVIEW");return 2
    for i,kind in enumerate(("TRIGGERED","BASELINE","BASELINE","TRIGGERED")):
        if i<len(arms):continue
        if not idle():save("HOLD_BUSY");return 2
        run=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+str(os.getpid()*10+i)
        attempt=dict(run_id=run,mode=kind);attempts.append(attempt);save("RUNNING")
        print("QW08_DISPATCH",kind,pin,run,str(state),flush=True)
        env=os.environ|{"SMARTDISH_E_QW08_CAMERA_MODE":kind}
        proc=subprocess.run([sys.executable,str(execution_repo/"scripts/smartdish_qw07_sentinelx_native.py"),pin,run],env=env,cwd=execution_repo)
        attempt["exit"]=proc.returncode
        if not idle():save("HOLD_RESIDUAL");return 2
        try:
            review=archive(pin,run);arms.append(review);attempt["review"]="PASS_DIAGNOSTIC"
            result=compare(arms) if len(arms) in (2,4) else None
            if len(arms)==3 and arms[-1]["fingerprint"]!=arms[0]["fingerprint"]:raise ValueError("NOT_MATCHED")
            save("JOINED",comparison=result)
            print("QW08_JOIN",json.dumps(dict(run=run,mode=kind,rtf=review["rtf"],camera=review["camera"],first_error=review["first_error"],comparison=result)),flush=True)
        except Exception as exc:
            attempt["review"]="HOLD";attempt["error"]=repr(exc);save("HOLD_REVIEW")
            print("QW08_HOLD",run,repr(exc),flush=True);return 2
    save("TERMINAL_DIAGNOSTIC",comparison=compare(arms))
    print("QW08_TERMINAL",str(state),flush=True);return 0
if __name__=="__main__":sys.exit(main())
