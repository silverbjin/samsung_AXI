"""RTF05 registered static recipe; never run product code with a write token."""
import base64,hashlib,json,os,subprocess,sys
from pathlib import Path
import gate
from gate import REPO,BRANCH,D,need,api,head,artifact,zip_json
ROOT=Path(__file__).parent
RECIPE=json.loads((ROOT/"rtf05_runtime_recipe.json").read_text())
BASE=RECIPE["base"]
REG=D+"RTF05_RUNTIME_REGISTRATION.json"
WORK="smartdish-rtf04-product-protocol.yml"
def git(root,*args):return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=60).strip()
def raw(path,ref):
    return base64.b64decode(api("contents/"+path+"?ref="+ref)["content"])
def transform(path,old):
    for a,b in RECIPE["changes"][path]:
        need(old.count(a)==1,"RECIPE_ANCHOR:"+path);old=old.replace(a,b)
    return old
def apply(root):
    root=Path(root);need(git(root,"rev-parse","HEAD")==BASE,"RECIPE_BASE")
    for p in RECIPE["changes"]:
        need(not p.startswith(".github/workflows/"),"RECIPE_NO_WORKFLOW_WRITES")
        f=root/p;f.write_text(transform(p,f.read_text()))
    for p,s in RECIPE["add"].items():
        f=root/p;need(not f.exists(),"RECIPE_DEST");f.write_text(s)
def prior():
    r=api("actions/runs/"+str(RECIPE["prior_run"]))
    need(r["status"]=="completed" and r["conclusion"]=="success" and r["head_branch"]=="main","PRIOR_RUN")
    b,m=artifact(RECIPE["prior_run"],"rtf05-verified-"+RECIPE["prior_base"],2_000_000)
    need(m["id"]==RECIPE["prior_artifact"] and m["digest"]==RECIPE["prior_digest"],"PRIOR_ARTIFACT")
    z=zip_json(b,"verified.json")
    need(z["candidate"]==RECIPE["prior_base"] and z["result"]=="RTF05_AUTO_SUCCESSOR_INDEPENDENT_REPLAY_PASS" and z["goal_pass"] is False and z["motion_authorization"]=="NONE","PRIOR_RESULT")
    return m
def validate_candidate(pin):
    r=json.loads(raw(REG,pin));c=api("git/commits/"+pin)
    need(len(c["parents"])==1 and c["parents"][0]["sha"]==BASE and r["base"]==BASE and r["prior_artifact"]==RECIPE["prior_artifact"] and r["goal_pass"] is False and r["owner_acceptance"]=="HOLD","CANDIDATE_ID")
    for p in RECIPE["changes"]:
        need(raw(p,pin).decode()==transform(p,raw(p,BASE).decode()),"CANDIDATE_CHANGE:"+p)
    for p,s in RECIPE["add"].items():need(raw(p,pin).decode()==s,"CANDIDATE_ADD:"+p)
    return r
def route():
    need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF"]=="refs/heads/main","SCOPE")
    pin=head(BRANCH)
    if pin==BASE:
        prior();decision=dict(route="PUBLISH",candidate=BASE)
    else:
        validate_candidate(pin)
        rows=api("actions/workflows/"+WORK+"/runs?branch=feat%2Fsmartdish-e-observation-performance&per_page=100")["workflow_runs"]
        rs=[r for r in rows if r["head_sha"]==pin and r["head_branch"]==BRANCH and r["head_repository"]["full_name"]==REPO and r["path"].split("@")[0]==".github/workflows/"+WORK and r["run_attempt"]==1 and r["event"] in ("push","workflow_dispatch")]
        need(len(rs)<=1,"DUPLICATE_CANDIDATE_RUN")
        if not rs:decision=dict(route="DISPATCH",candidate=pin)
        elif rs[0]["status"]!="completed":decision=dict(route="WAIT",candidate=pin,run_id=rs[0]["id"])
        else:decision=dict(route="TERMINAL",candidate=pin,run_id=rs[0]["id"])
    print(json.dumps(decision),flush=True)
    Path("rtf05-route.json").write_text(json.dumps(decision,indent=2)+"\n")
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        for k,v in decision.items():f.write(k+"="+str(v)+"\n")
def publish(root):
    root=Path(root);proof=prior();need(head("main")==os.environ["GITHUB_SHA"] and head(BRANCH)==BASE,"PUBLISH_DRIFT")
    apply(root)
    goal=json.loads((root/D/"RTF80_GOAL.json").read_text())
    need(goal["id"]=="OWNER_OFF_RTF80" and goal["status"]=="ACTIVE" and goal["next"]=="RTF05_OFFLINE_TF_EVIDENCE_PRODUCT_INTEGRATION" and goal["owner_acceptance"]=="HOLD" and goal["motion_authorization"]=="NONE","GOAL")
    reg=dict(base=BASE,prior_run=RECIPE["prior_run"],prior_artifact=RECIPE["prior_artifact"],controller_run=int(os.environ["GITHUB_RUN_ID"]),controller_sha=os.environ["GITHUB_SHA"],goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE",scope="RTF05_RUNTIME_OFF_ONLY",paid_ai=False)
    (root/REG).write_text(json.dumps(reg,indent=2)+"\n")
    goal["stages"]["RTF05"]["status"]="RUNTIME_CANDIDATE_PENDING_ACTUAL_OFF";goal["stages"]["RTF05"]["independent_replay"]=proof;goal["stages"]["RTF05"]["runtime_registration"]=reg
    (root/D/"RTF80_GOAL.json").write_text(json.dumps(goal,indent=2)+"\n")
    st=json.loads((root/D/"PERF_AUTO_STATE.json").read_text());st["rtf_goal"]=goal;st["task_status"]="RTF80_ACTIVE_RTF05_RUNTIME_CANDIDATE";(root/D/"PERF_AUTO_STATE.json").write_text(json.dumps(st,indent=2)+"\n")
    doc=D+"RTF05_RUNTIME_CANDIDATE_EDU_KO.md"
    (root/doc).write_text("# RTF05 automatic product runtime candidate\n\n"+json.dumps(reg,indent=2)+"\nExisting RTF04 safety/QA retained; offline TF only after clean supervisor. Actual OFF qualification required.\n")
    paths=list(RECIPE["changes"])+list(RECIPE["add"])+[REG,D+"RTF80_GOAL.json",D+"PERF_AUTO_STATE.json",doc]
    git(root,"add","--",*paths);git(root,"-c","user.name=smartdish-ci","-c","user.email=smartdish-ci@users.noreply.github.com","commit","-m","feat(SmartDish): auto-integrate RTF05 offline TF evidence runtime")
    pin=git(root,"rev-parse","HEAD");need(head(BRANCH)==BASE and head("main")==os.environ["GITHUB_SHA"],"PRE_PUSH_DRIFT")
    git(root,"push","origin","HEAD:refs/heads/"+BRANCH)
    print("RTF05_RUNTIME_AUTO_PUBLISHED",pin,flush=True)
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("candidate="+pin+"\n")
def dispatch(pin):
    need(head(BRANCH)==pin and head("main")==os.environ["GITHUB_SHA"],"DISPATCH_DRIFT");validate_candidate(pin)
    rs=api("actions/workflows/"+WORK+"/runs?branch=feat%2Fsmartdish-e-observation-performance&per_page=100")["workflow_runs"]
    if any(r["head_sha"]==pin for r in rs):print("RTF05_EXISTING_RUN_NO_DUPLICATE");return
    subprocess.run(["gh","api","-X","POST","repos/"+REPO+"/actions/workflows/"+WORK+"/dispatches","--input","-"],input=json.dumps(dict(ref=BRANCH)),text=True,check=True,timeout=60)
    print("RTF05_ACTUAL_OFF_DISPATCHED",pin,flush=True)
def terminal(pin,rid):
    need(head(BRANCH)==pin,"TERMINAL_DRIFT");validate_candidate(pin)
    r=api("actions/runs/"+str(rid));need(r["status"]=="completed" and r["head_sha"]==pin and r["head_branch"]==BRANCH and r["head_repository"]["full_name"]==REPO and r["path"].split("@")[0]==".github/workflows/"+WORK and r["run_attempt"]==1,"TERMINAL_ID")
    jobs=api("actions/runs/"+str(rid)+"/jobs?per_page=100")["jobs"];names={j["name"]:j for j in jobs}
    need(set(names)=={"protocol","actual-off","independent-qa","terminal"} and all(j["status"]=="completed" for j in jobs),"TERMINAL_JOBS")
    out=Path("rtf05-terminal");out.mkdir(exist_ok=True)
    decision=dict(source_sha=pin,run_id=rid,goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE",paid_ai=False)
    green=all(j["conclusion"]=="success" for j in jobs) and r["conclusion"]=="success"
    t,tm=artifact(rid,"rtf04-terminal-"+str(rid),2_000_000);v=zip_json(t,"result.json")
    need(v["source_sha"]==pin and str(v["run_id"])==str(rid) and v["goal_pass"] is False and v["owner_acceptance"]=="HOLD" and v["motion_authorization"]=="NONE" and v["rtf05_ci_pass"] is green,"TERMINAL_RECEIPT")
    decision["terminal_artifact"]=tm
    if green:
        gate.SOURCE=pin;gate.RUN=rid
        gate.QA["rtf05_tf_evidence_review.json"]=("result","RTF05_ACTUAL_OFF_TF_EVIDENCE_PARITY_PASS")
        b,bm=artifact(rid,"rtf04-native-off-qa-"+str(rid),40_000_000)
        decision["proof"]=gate.check_green(b);decision["qa_artifact"]=bm
        original,om=artifact(rid,"rtf04-native-off-"+str(rid),800_000_000)
        import io,zipfile
        with zipfile.ZipFile(io.BytesIO(original)) as z:
            entries=[i for i in z.infolist() if i.filename.endswith("a04-live.tar.gz")]
            need(len(entries)==1 and entries[0].file_size<=800_000_000,"RTF05_TAR")
            h=hashlib.sha256()
            with z.open(entries[0]) as f:
                for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
            need(h.hexdigest()==decision["proof"]["tar_sha256"],"RTF05_TAR_HASH")
        decision["off_artifact"]=om
        perf=json.loads((Path(D)/"RTF80_STAGE_PERFORMANCE_LEDGER.json").read_text())
        need(perf["goal"]=="OWNER_OFF_RTF80" and perf["status"]=="ACTIVE" and perf["goal_pass"] is False and perf["motion_authorization"]=="NONE" and perf["policy"]["stage_measurement_required"] is True,"STAGE_PERFORMANCE_SCOPE")
        for stage in ("RTF04","RTF05"):
            item=perf["stages"][stage]
            need(item["ci"]["status"]=="PASS" and item["local_diagnostic"]["status"].startswith("PASS_") and item["local_diagnostic"]["summary_sha256"] and item["full_product"]["status"] in ("WAITING_REQUIRED_OWNER_CONSENT","A_DIAGNOSTIC_ONLY_SHUTDOWN_RED_B_NOT_RUN","C_NOT_RUN_OWNER_A_SHUTDOWN_RED") and item["full_product"]["native_rtf_delta"] is None,"STAGE_PERFORMANCE_RECORD:"+stage)
        need(perf["stages"]["RTF05"]["ci"]["source"]==pin and perf["stages"]["RTF05"]["ci"]["run"]==rid,"STAGE_PERFORMANCE_SOURCE")
        decision["stage_performance"]={stage:perf["stages"][stage] for stage in ("RTF04","RTF05")}
        decision["route"]="GREEN_RTF06_REGISTRATION_REQUIRED"
        decision["full_product_attribution"]="HOLD_MATCHED_OWNER_GUI_AB"
        decision["rtf06_performance_requirement"]="MATCHED_SENTINELX_LOCAL_MEASUREMENT_AND_OWNER_AB;NO_GOAL_PASS_ON_FIXTURE"
    else:
        decision["route"]="ACTIVE_BLOCKED_UNREGISTERED_RTF05_RED"
        try:
            b,bm=artifact(rid,"rtf04-native-off-"+str(rid),800_000_000);decision["off_artifact"]=bm;decision["receipts"]=gate.red_receipts(b)
        except Exception as e:decision["evidence_error"]=str(e)
        decision["failed_jobs"]=[dict(name=j["name"],id=j["id"]) for j in jobs if j["conclusion"]=="failure"]
    (out/"result.json").write_text(json.dumps(decision,indent=2)+"\n");(out/"EDU_KO.md").write_text("# RTF05 terminal evidence\n\n"+json.dumps(decision,indent=2)+"\n")
    print(json.dumps(decision),flush=True)
if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="route":route()
    elif cmd=="apply":apply(sys.argv[2])
    elif cmd=="publish":publish(sys.argv[2])
    elif cmd=="dispatch":dispatch(sys.argv[2])
    elif cmd=="terminal":terminal(sys.argv[2],int(sys.argv[3]))
    else:raise ValueError("COMMAND")
