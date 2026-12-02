"""Trusted publisher: only pre-reviewed static files, never execute product code with write token."""
import json,os,subprocess,shutil
from pathlib import Path
from gate import api,head,need,BASE,BRANCH,REPO,D,WORK
def git(*args):return subprocess.check_output(["git","-C","product",*args],text=True,timeout=45).strip()
def main():
    rid=int(os.environ["GITHUB_RUN_ID"]);main=os.environ["GITHUB_SHA"]
    need(os.environ["GITHUB_REF"]=="refs/heads/main" and head("main")==main and head(BRANCH)==BASE and git("rev-parse","HEAD")==BASE,"PUBLISH_SCOPE")
    jobs=api("actions/runs/"+str(rid)+"/jobs?per_page=100")["jobs"]
    required=["mvp_l0-static","mvp_l1-l2-simulation","a_l0-contract","a_l1-ros","d_l0-contract","d_l1-ros-build","dai_l0-aion","dai_l1-aion","e_l0-ad-contract","e_l1-ros-packages","eai_e-l0","eai_e-l1"]
    # GitHub job display names are explicit; check exact names derived from workflow.
    names=["L0 / syntax and isolated contract","L1 build + L2 real Gazebo no-goal smoke","L0 / JSON contract and fail-closed map poses","L1 / ROS Jazzy ament build and node discovery (NO GOAL)","D L0 / Python FSM + UI pixel contract (MOCK_ONLY)","D L1 / ROS Jazzy ament build + manager no-goal smoke","D-AION L0 / synthetic admission, FSM, C unknown + E AI OFF regression","D-AION L1 / Jazzy D+C+A build and model-less ROS contract","E A+D L0 Python contract (MOCK_ONLY)","E A+D L1 ROS Jazzy build and interface (NO_GOAL)","E AI integration L0 / thresholds, owner rights scope, C17, D/E AI OFF","E AI integration L1 / Jazzy 3pkgs + DDS owner threshold runtime"]
    need(len(names)==len(required) and all(sum(j["name"]==n and j["status"]=="completed" and j["conclusion"]=="success" for j in jobs)==1 for n in names),"QUALIFICATION_JOBS")
    proof=dict(status="FROZEN",base=BASE,trusted_main=main,qualification_run=rid,job_ids=[j["id"] for j in jobs if j["name"] in names],suites=6,motion_authorization="NONE",owner_acceptance="HOLD",goal_pass=False)
    root=Path("product");d=root/D;src=Path(__file__).parent
    for name,dest in (("native_lifecycle.py","scripts/smartdish_e_rtf80_native_lifecycle.py"),("test_native_lifecycle.py","tests/test_smartdish_e_rtf80_native_lifecycle.py")):
        need(not (root/dest).exists(),"DEST_EXISTS");shutil.copyfile(src/name,root/dest)
    (d/"LEVEL5_MVP_FREEZE_RECEIPT.json").write_text(json.dumps(proof,indent=2)+"\n")
    (d/"LEVEL5_MVP_FREEZE_RTF04_RESUME_EDU_KO.md").write_text("# Level5 MVP frozen; RTF04 resumed automatically\nSix trusted PR-equivalent qualification suites passed on "+BASE+". Run "+str(rid)+". Original bot PR checks remain historical action_required; no approval policy changed. Registered native child lifecycle candidate applied; independent L0 verification pending. Live C++ owner protocol / startup data / product activation pending. No motion, paid AI or RTF80 goal pass.\n")
    goal=json.loads((d/"RTF80_GOAL.json").read_text());need(goal["next"]=="RTF04_NATIVE_PRODUCT_STARTUP_SHUTDOWN_INTEGRATION","GOAL_NEXT")
    goal["stages"]["RTF04"]["lifecycle_candidate"]=dict(status="IMPLEMENTED_PENDING_INDEPENDENT_L0",qualification_run=rid,base=BASE,motion_authorization="NONE")
    (d/"RTF80_GOAL.json").write_text(json.dumps(goal,indent=2)+"\n")
    need(head(BRANCH)==BASE and head("main")==main,"PUBLISH_DRIFT")
    git("add","scripts/smartdish_e_rtf80_native_lifecycle.py","tests/test_smartdish_e_rtf80_native_lifecycle.py",D+"LEVEL5_MVP_FREEZE_RECEIPT.json",D+"LEVEL5_MVP_FREEZE_RTF04_RESUME_EDU_KO.md",D+"RTF80_GOAL.json")
    git("-c","user.name=smartdish-ci","-c","user.email=smartdish-ci@users.noreply.github.com","commit","-m","feat(SmartDish): freeze Level5 MVP and auto-resume RTF04 lifecycle candidate")
    pin=git("rev-parse","HEAD")
    git("push","origin","HEAD:refs/heads/"+BRANCH)
    payload=dict(ref="main",inputs=dict(phase="verify",candidate=pin))
    subprocess.run(["gh","api","-X","POST","repos/"+REPO+"/actions/workflows/"+WORK+"/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=45)
    print("LEVEL5_MVP_FROZEN_RTF04_AUTO_RESUMED",pin,flush=True)
if __name__=="__main__":main()
