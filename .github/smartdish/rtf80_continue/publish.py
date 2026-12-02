"""Static RTF05 successor publication, no untrusted code execution."""
import json,os,subprocess,shutil
from pathlib import Path
from gate import REPO,BRANCH,SOURCE,RUN,D,head,need
def git(*args):return subprocess.check_output(["git","-C","product",*args],text=True,timeout=60).strip()
def main():
    root=Path("product");d=root/D;src=Path(__file__).parent
    r=json.loads(Path("decision/result.json").read_text());hist=json.loads(Path("historical/historical_result.json").read_text())
    need(r["route"]=="GREEN_RTF05" and r["source_sha"]==SOURCE and r["run_id"]==RUN and r["current_head"]==SOURCE and r["goal_pass"] is False and r["owner_acceptance"]=="HOLD" and r["motion_authorization"]=="NONE","DECISION")
    need(hist["result"]=="RTF05_OFFLINE_TF_RECONSTRUCTION_PASS" and hist["safety_rows"]==8489 and hist["tf_rows"]==4245 and hist["history_sha256"]=="59c76824900c62bf3f9168c3ce4658ad97d5d826e984e06dd35025194e1c39b6" and hist["snapshot_sha256"]=="267e218ea11d60731635ad713d276d4670901029f00d337cfaea980d17fd2f30","HISTORICAL")
    need(head("main")==os.environ["GITHUB_SHA"] and head(BRANCH)==SOURCE and git("rev-parse","HEAD")==SOURCE,"PUBLISH_PIN")
    goal=json.loads((d/"RTF80_GOAL.json").read_text())
    need(goal["id"]=="OWNER_OFF_RTF80" and goal["status"]=="ACTIVE" and goal["next"]=="RTF04_NATIVE_PRODUCT_STARTUP_SHUTDOWN_INTEGRATION" and goal["owner_acceptance"]=="HOLD" and goal["target_native_rtf"]==.8 and goal["motion_authorization"]=="NONE","GOAL")
    paths=["scripts/smartdish_e_rtf05_offline_tf.py","tests/test_smartdish_e_rtf05_offline_tf.py"]
    need(all(not (root/p).exists() for p in paths),"DEST_EXISTS")
    shutil.copyfile(src/"offline_tf.py",root/paths[0])
    test=(src/"test_offline_tf.py").read_text().replace("from offline_tf import reconstruct","from smartdish_e_rtf05_offline_tf import reconstruct").replace("import gzip,hashlib,json,tempfile,unittest","import gzip,hashlib,json,tempfile,unittest,sys").replace("from pathlib import Path\n","from pathlib import Path\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))\n")
    (root/paths[1]).write_text(test)
    proof={k:r[k] for k in ("source_sha","run_id","terminal_artifact","qa_artifact","off_artifact","proof","goal_pass","owner_acceptance","motion_authorization")}
    proof.update(controller_run=int(os.environ["GITHUB_RUN_ID"]),controller_sha=os.environ["GITHUB_SHA"],historical_replay=hist,successor="RTF05_OFFLINE_TF_EVIDENCE_CANDIDATE")
    (d/"RTF04_GREEN_CONTINUATION_RECEIPT.json").write_text(json.dumps(proof,indent=2)+"\n")
    (d/"RTF04_GREEN_RTF05_RESUME_EDU_KO.md").write_text("# RTF04 CI 실제 제품 OFF PASS → RTF05 자동 개발 재개\n\n"+json.dumps(proof,ensure_ascii=False,indent=2)+"\n\nRTF05 offline reconstruction code and tests published. No runtime activation, no Owner PASS, no RTF80 measured. Independent exact successor verification required.\n")
    goal["stages"]["RTF04"]["status"]="PASS_ACTUAL_CI_OFF_STRICT_QA_OWNER_HOLD"
    goal["stages"]["RTF04"]["ci_off"]=dict(status="PASS_ACTUAL_CI_OFF_STRICT_QA",**proof)
    goal["stages"]["RTF05"]=dict(status="OFFLINE_RECONSTRUCTION_CANDIDATE_PENDING_INDEPENDENT_VERIFY",historical=hist,scope="OFFLINE_ONLY",motion_authorization="NONE")
    goal["next"]="RTF05_OFFLINE_TF_EVIDENCE_PRODUCT_INTEGRATION"
    (d/"RTF80_GOAL.json").write_text(json.dumps(goal,indent=2)+"\n")
    a=json.loads((d/"PERF_AUTO_STATE.json").read_text());a["rtf_goal"]=goal;a["next_task"]=goal["next"];a["task_status"]="RTF80_ACTIVE_RTF05_OFFLINE_CANDIDATE";(d/"PERF_AUTO_STATE.json").write_text(json.dumps(a,indent=2)+"\n")
    paths += [D+n for n in ("RTF04_GREEN_CONTINUATION_RECEIPT.json","RTF04_GREEN_RTF05_RESUME_EDU_KO.md","RTF80_GOAL.json","PERF_AUTO_STATE.json")]
    need(head("main")==os.environ["GITHUB_SHA"] and head(BRANCH)==SOURCE,"PUBLISH_DRIFT")
    git("add","--",*paths)
    git("-c","user.name=smartdish-ci","-c","user.email=smartdish-ci@users.noreply.github.com","commit","-m","feat(SmartDish): seal RTF04 actual OFF and auto-resume RTF05 offline TF evidence")
    pin=git("rev-parse","HEAD")
    git("push","origin","HEAD:refs/heads/"+BRANCH)
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("candidate="+pin+"\n")
    print("RTF05_AUTO_PUBLISHED",pin)
if __name__=="__main__":main()
