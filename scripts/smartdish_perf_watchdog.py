"""Independent PERF06 watchdog. Durable event claims, no identical motion replay."""
import argparse,base64,json,os,re,subprocess,time
from pathlib import Path
from smartdish_perf_orchestrator import api,need,valid_run
from smartdish_perf_goal_loop import INITIAL_RUN,INITIAL_PIN,INITIAL_CONTROLLER,BASE,collect,exact_source,choose_recipe,meta_archive,prepare,dispatch,persist,put
REPO="silverbjin/samsung_AXI"
CTRL="feat/smartdish-perf-orchestrator"
PROD="feat/smartdish-e-observation-performance"
LOOP=".github/workflows/smartdish-perf-orch-goal-loop.yml"
WATCH=".github/workflows/smartdish-perf-watchdog.yml"
STATE="docs/reports/smartdish/e/performance/PERF_AUTO_STATE.json"
def read_state():
    pin=api("git/ref/heads/"+PROD)["object"]["sha"]
    r=api("contents/"+STATE+"?ref="+pin)
    return pin,json.loads(base64.b64decode(r["content"]))
def authenticate(r,path,branch=CTRL):
    need(r["head_branch"]==branch and r["repository"]["full_name"]==REPO and r["head_repository"]["full_name"]==REPO and r["run_attempt"]==1 and r["path"].split("@")[0]==path,"WD_RUN_ID")
def plan(state,owner):
    goal=state.get("goal",{})
    need(state["motion_authorization"]=="NONE" and state["branch"]==PROD,"WD_STATE_SCOPE")
    if goal.get("result")=="GOAL_PASS":
        need(state["completed"]["PERF06_INTEGRATION"]["run_id"]==goal["product_run"] and state["next_task"]=="PERF07_COMPACT","WD_SEAL")
        return "STOP_GOAL_PASS"
    if goal.get("result") in ("NO_NEW_ADMISSIBLE_REPAIR","BOUNDED_DISTINCT_CANDIDATES_EXHAUSTED"):
        return "STOP_EVIDENCE_BLOCKED"
    if owner["status"]!="completed":return "KEEP_ACTIVE"
    if owner["conclusion"] in ("failure","timed_out","cancelled","success"):
        return "RECOVER_CHECKPOINT"
    return "STOP_UNSUPPORTED_TERMINAL"
def claim(key,sha):
    need(re.fullmatch(r"[a-z0-9-]{1,100}",key) is not None and re.fullmatch("[0-9a-f]{40}",sha),"WD_CLAIM_FORMAT")
    ref="refs/heads/ci/perf-watchdog-"+key
    # REST create-ref is atomic; an existing ref is never moved.
    p=subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/git/refs","--input","-"],input=json.dumps({"ref":ref,"sha":sha}),text=True,capture_output=True,timeout=45)
    if p.returncode==0:
        need(json.loads(p.stdout)["ref"]==ref,"WD_CLAIM_RECEIPT")
        return True
    matches=api("git/matching-refs/heads/ci/perf-watchdog-"+key)
    if any(x["ref"]==ref for x in matches):return False
    raise RuntimeError("WD_CLAIM_API:"+p.stderr[:500])
def post(path,inputs):
    subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/actions/workflows/{Path(path).name}/dispatches","--input","-"],input=json.dumps({"ref":CTRL,"inputs":inputs}),text=True,check=True,timeout=45)
def find(path,title,pin,seconds=180):
    end=time.monotonic()+seconds
    while True:
        rows=api(f"actions/workflows/{Path(path).name}/runs?branch=feat%2Fsmartdish-perf-orchestrator&event=workflow_dispatch&per_page=100")["workflow_runs"]
        rows=[r for r in rows if r["display_title"]==title and r["head_sha"]==pin]
        need(len(rows)<=1,"WD_DUPLICATE_DISPATCH")
        if rows:
            authenticate(rows[0],path);return rows[0]
        need(time.monotonic()<end,"WD_DISPATCH_UNOBSERVED");time.sleep(5)
def terminal(rid,path,seconds=6500):
    end=time.monotonic()+seconds
    while True:
        r=api(f"actions/runs/{rid}");authenticate(r,path)
        if r["status"]=="completed":return r
        need(time.monotonic()<end,"WD_WAIT_BOUND");time.sleep(10)
def checkpoint(owner,pin,state):
    """Reconstruct the exact active product from durable product state/API."""
    g=state.get("goal",{})
    if not g:
        need(pin in (INITIAL_PIN,BASE),"WD_INITIAL_DRIFT")
        r=api(f"actions/runs/{INITIAL_RUN}");valid_run(r,INITIAL_RUN,INITIAL_PIN)
        return INITIAL_RUN,INITIAL_PIN,["POSE_ORIGINAL_BRACKET"]
    need(g.get("status")=="RUNNING","WD_CHECKPOINT_STATE")
    origin=g["controller_run"];ancestor=owner
    for _ in range(4):
        if ancestor==origin:break
        parent=api(f"actions/runs/{ancestor}");authenticate(parent,LOOP)
        m=re.fullmatch(r"PERF06 recovery ([0-9]+)",parent["display_title"])
        need(m is not None,"WD_CHECKPOINT_LINEAGE");ancestor=int(m.group(1))
    need(ancestor==origin,"WD_CHECKPOINT_OWNER")
    used=g["used_recipes"];need(1<=len(used)<=3 and len(set(used))==len(used),"WD_RECIPE_HISTORY")
    rows=api("actions/runs?head_sha="+pin+"&event=workflow_dispatch&per_page=100")["workflow_runs"]
    rows=[r for r in rows if r["head_branch"]==PROD and r["display_title"]=="PERF06 isolated Scan recipe "+str(origin) and r["head_sha"]==pin]
    # No blind POST after an ambiguous interruption between dispatch and receipt.
    need(len(rows)==1,"WD_DISPATCH_UNCERTAIN_OR_DUPLICATE")
    r=rows[0];valid_run(r,r["id"],pin);return r["id"],pin,used
def verify_seal(pin,state,out):
    g=state["goal"];r=api(f"actions/runs/{g['product_run']}");valid_run(r,g["product_run"],g["source_sha"])
    need(r["status"]=="completed" and r["conclusion"]=="success","WD_GREEN_RUN")
    actual=collect(g["product_run"],g["source_sha"],0,out/"verified")
    need(actual["pair_pass"] is True and actual["decision"]["pair"]==g["evidence"]["decision"]["pair"],"WD_GREEN_PAIR_DRIFT")
    return dict(result="STOP_GOAL_PASS",product_head=pin,product_run=g["product_run"],source_sha=g["source_sha"],pair=actual["decision"]["pair"],motion_authorization="NONE",owner_acceptance="HOLD")
def reconcile(owner_id,out):
    out.mkdir(parents=True,exist_ok=False)
    owner=api(f"actions/runs/{owner_id}");authenticate(owner,LOOP)
    pin,state=read_state();route=plan(state,owner)
    result=dict(result=route,owner_run=owner_id,product_head=pin,motion_authorization="NONE",owner_acceptance="HOLD")
    if route=="STOP_GOAL_PASS":result.update(verify_seal(pin,state,out))
    elif route=="RECOVER_CHECKPOINT":
        current,source,used=checkpoint(owner_id,pin,state)
        result.update(product_run=current,source_sha=source,used_recipes=used)
        key=f"resume-{owner_id}-1"
        if not claim(key,os.environ["GITHUB_SHA"]):
            result["result"]="DUPLICATE_HOLD"
        else:
            # Claim persists even if runner dies; a missing dispatch is explicit
            # uncertainty, not permission to run a second physical mission.
            result["result"]="RECOVERY_INTENT";put(out/"result.json",result)
            rid=os.environ["GITHUB_RUN_ID"]
            post(LOOP,dict(resume_parent=str(owner_id),watchdog_run=rid))
            recovery=find(LOOP,f"PERF06 recovery {owner_id}",os.environ["GITHUB_SHA"])
            result.update(result="RECOVERY_DISPATCHED",recovery_run=recovery["id"])
    put(out/"result.json",result);print(json.dumps(result))
    return result
def resume(root,out,owner_id,watchdog_id):
    out.mkdir(parents=True,exist_ok=False)
    parent=api(f"actions/runs/{owner_id}");authenticate(parent,LOOP)
    wd=api(f"actions/runs/{watchdog_id}");authenticate(wd,WATCH)
    need(parent["status"]=="completed" and wd["head_sha"]==os.environ["GITHUB_SHA"],"WD_RESUME_OWNER")
    refs=api(f"git/matching-refs/heads/ci/perf-watchdog-resume-{owner_id}-1")
    need(any(x["ref"]==f"refs/heads/ci/perf-watchdog-resume-{owner_id}-1" and x["object"]["sha"]==wd["head_sha"] for x in refs),"WD_RESUME_CLAIM")
    pin,state=read_state()
    if plan(state,parent)!="RECOVER_CHECKPOINT":
        put(out/"result.json",{"result":"NO_RESUME_REQUIRED","motion_authorization":"NONE"});return
    current,source,used=checkpoint(owner_id,pin,state)
    if not claim("execute-resume-"+str(owner_id)+"-1",os.environ["GITHUB_SHA"]):
        put(out/"result.json",{"result":"DUPLICATE_RECOVERY_EXECUTION_BLOCKED","motion_authorization":"NONE"});return
    exact_source(root,source)
    rid=int(os.environ["GITHUB_RUN_ID"])
    while True:
        folder=out/str(current)
        e=collect(current,source,6500,folder)
        if not e["pair_pass"]:e=meta_archive(e,folder)
        put(folder/"loop_evidence.json",e)
        recipe=choose_recipe(e,used)
        if recipe in ("GOAL_PASS","NO_NEW_ADMISSIBLE_REPAIR") or len(used)>=3:
            status="GOAL_PASS" if recipe=="GOAL_PASS" else "NO_NEW_ADMISSIBLE_REPAIR" if recipe=="NO_NEW_ADMISSIBLE_REPAIR" else "BOUNDED_DISTINCT_CANDIDATES_EXHAUSTED"
            put(out/"result.json",persist(root,current,e,used,status,rid));return
        candidate=prepare(root,e,recipe,used,rid)
        put(folder/"candidate.json",{"source_sha":candidate,"recipe":recipe,"motion_authorization":"NONE"})
        next_run=dispatch(candidate,rid)
        put(folder/"continuation.json",{"product_run":next_run,"source_sha":candidate,"recipe":recipe})
        used.append(recipe);current=next_run;source=candidate
def fixture(phase,seed,prior,out):
    out.mkdir(parents=True,exist_ok=False);pin=os.environ["GITHUB_SHA"];rid=int(os.environ["GITHUB_RUN_ID"])
    need(re.fullmatch("[0-9]+",seed),"WD_FIXTURE_SEED")
    if phase=="fixture-crash":
        need(claim("fixture-checkpoint-"+seed,pin),"WD_FIXTURE_ALREADY_STARTED")
        put(out/"result.json",{"result":"CHECKPOINT_WRITTEN_BEFORE_INJECTED_FAILURE","run_id":rid,"seed":seed,"source_sha":pin,"motion_authorization":"NONE"})
        raise SystemExit(17)
    need(phase=="fixture-resume" and prior>0,"WD_FIXTURE_PHASE")
    r=api(f"actions/runs/{prior}");authenticate(r,WATCH)
    need(r["status"]=="completed" and r["conclusion"]=="failure" and r["head_sha"]==pin and r["display_title"]=="PERF watchdog fixture-crash "+seed,"WD_FIXTURE_PARENT")
    for key in ("fixture-checkpoint-"+seed,"fixture-restart-"+str(prior)+"-1"):
        refs=api("git/matching-refs/heads/ci/perf-watchdog-"+key)
        need(any(x["ref"]=="refs/heads/ci/perf-watchdog-"+key and x["object"]["sha"]==pin for x in refs),"WD_FIXTURE_CHECKPOINT")
    need(claim("fixture-complete-"+seed,pin),"WD_FIXTURE_DUPLICATE_RESUME")
    put(out/"result.json",{"result":"FIXTURE_RESUME_PASS","run_id":rid,"prior":prior,"seed":seed,"source_sha":pin,"motion_authorization":"NONE"})
def exercise(out):
    out.mkdir(parents=True,exist_ok=False);seed=os.environ["GITHUB_RUN_ID"];pin=os.environ["GITHUB_SHA"]
    post(WATCH,dict(kind="fixture-crash",seed=seed,parent_run="0"))
    crash=find(WATCH,"PERF watchdog fixture-crash "+seed,pin)
    crash=terminal(crash["id"],WATCH,300)
    need(crash["conclusion"]=="failure","WD_INJECTED_FAILURE_NOT_OBSERVED")
    key="fixture-restart-"+str(crash["id"])+"-1"
    need(claim(key,pin),"WD_FIXTURE_RESTART_CLAIM")
    post(WATCH,dict(kind="fixture-resume",seed=seed,parent_run=str(crash["id"])))
    recovery=find(WATCH,"PERF watchdog fixture-resume "+seed,pin)
    recovery=terminal(recovery["id"],WATCH,300)
    need(recovery["conclusion"]=="success","WD_FIXTURE_RECOVERY_FAILED")
    need(not claim(key,pin),"WD_DUPLICATE_NOT_BLOCKED")
    result={"result":"ACTUAL_WATCHDOG_RESTART_AND_DEDUP_PASS","failed_run":crash["id"],"recovery_run":recovery["id"],"checkpoint_ref":"ci/perf-watchdog-fixture-checkpoint-"+seed,"duplicate_blocked":True,"motion_authorization":"NONE","owner_acceptance":"HOLD","ai_calls":0}
    put(out/"result.json",result);print(json.dumps(result))
def event_fixture(seed,prior,out):
    """A separate default-branch event delivers this isolated recovery request."""
    out.mkdir(parents=True,exist_ok=False);pin=os.environ["GITHUB_SHA"]
    need(seed=="75001","WD_EVENT_FIXTURE_SCOPE")
    r=api(f"actions/runs/{prior}");authenticate(r,WATCH)
    need(r["status"]=="completed" and r["conclusion"]=="failure" and r["head_sha"]==pin and r["display_title"]=="PERF watchdog fixture-crash "+seed,"WD_EVENT_FIXTURE_PARENT")
    refs=api("git/matching-refs/heads/ci/perf-watchdog-fixture-checkpoint-"+seed)
    need(any(x["ref"]=="refs/heads/ci/perf-watchdog-fixture-checkpoint-"+seed and x["object"]["sha"]==pin for x in refs),"WD_EVENT_FIXTURE_CHECKPOINT")
    key="fixture-restart-"+str(prior)+"-1"
    if not claim(key,pin):
        put(out/"result.json",{"result":"DUPLICATE_EVENT_HOLD","prior":prior,"motion_authorization":"NONE"});return
    post(WATCH,dict(kind="fixture-resume",seed=seed,parent_run=str(prior)))
    recovery=find(WATCH,"PERF watchdog fixture-resume "+seed,pin)
    recovery=terminal(recovery["id"],WATCH,300)
    need(recovery["conclusion"]=="success","WD_EVENT_RECOVERY_FAILED")
    need(not claim(key,pin),"WD_EVENT_DUPLICATE_NOT_BLOCKED")
    result=dict(result="DEFAULT_BRANCH_EVENT_RECOVERY_PASS",failed_run=prior,recovery_run=recovery["id"],source_sha=pin,duplicate_blocked=True,motion_authorization="NONE",owner_acceptance="HOLD",ai_calls=0)
    put(out/"result.json",result);print(json.dumps(result))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("kind");p.add_argument("--out",type=Path,required=True);p.add_argument("--parent",type=int,default=46609610574);p.add_argument("--seed",default="");p.add_argument("--watchdog",type=int);p.add_argument("--product",type=Path);a=p.parse_args()
    if a.kind=="reconcile":reconcile(a.parent,a.out)
    elif a.kind=="exercise":exercise(a.out)
    elif a.kind=="fixture-event":event_fixture(a.seed,a.parent,a.out)
    elif a.kind=="resume-goal":resume(a.product,a.out,a.parent,a.watchdog)
    else:fixture(a.kind,a.seed,a.parent,a.out)
