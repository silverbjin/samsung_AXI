"""Default branch event/schedule gate, never executes producer code."""
import base64,json,os,re,subprocess
REPO="silverbjin/samsung_AXI"
CTRL="feat/smartdish-perf-orchestrator"
PROD="feat/smartdish-e-observation-performance"
LOOP=".github/workflows/smartdish-perf-orch-goal-loop.yml"
WATCH=".github/workflows/smartdish-perf-watchdog.yml"
STATE="docs/reports/smartdish/e/performance/PERF_AUTO_STATE.json"
def api(p):return json.loads(subprocess.check_output(["gh","api",f"repos/{REPO}/{p}"],timeout=35))
def authentic(r,path):
    return (r["head_branch"]==CTRL and r["head_repository"]["full_name"]==REPO and r["repository"]["full_name"]==REPO and r["path"].split("@")[0]==path and r["run_attempt"]==1)
def route(state,owner,watches,claim):
    if state.get("motion_authorization")!="NONE" or state.get("branch")!=PROD:return "STATE_INVALID"
    g=state.get("goal",{})
    if g.get("result")=="GOAL_PASS":return "GOAL_COMPLETE"
    if g.get("result") in ("NO_NEW_ADMISSIBLE_REPAIR","BOUNDED_DISTINCT_CANDIDATES_EXHAUSTED"):return "EVIDENCE_BLOCKED"
    if not owner or owner["status"]!="completed":return "OWNER_ACTIVE_OR_ABSENT"
    if any(w["status"]!="completed" for w in watches):return "WATCHDOG_ACTIVE"
    if claim:return "ALREADY_CLAIMED"
    if len(watches)>=2:return "WATCHDOG_RETRY_BUDGET_EXHAUSTED"
    if watches and any(w["conclusion"]=="success" for w in watches):return "ALREADY_RECONCILED"
    return "DISPATCH"
def deployment_fixture(dry):
    # Single historical deployment fixture; identical event and scheduled
    # fallback paths. No product dispatch or change to the sealed goal.
    prior=46614724701;seed="75001"
    r=api("actions/runs/"+str(prior))
    assert authentic(r,WATCH) and r["head_sha"]=="ac1e20746cbb3942a762c86c6c16c4932fbef356" and r["display_title"]=="PERF watchdog fixture-crash "+seed and r["status"]=="completed" and r["conclusion"]=="failure"
    checkpoint=api("git/matching-refs/heads/ci/perf-watchdog-fixture-checkpoint-"+seed)
    assert any(x["ref"]=="refs/heads/ci/perf-watchdog-fixture-checkpoint-"+seed and x["object"]["sha"]==r["head_sha"] for x in checkpoint)
    key="refs/heads/ci/perf-watchdog-fixture-restart-"+str(prior)+"-1"
    claimed=any(x["ref"]==key for x in api("git/matching-refs/heads/ci/perf-watchdog-fixture-restart-"+str(prior)+"-1"))
    rows=api("actions/workflows/"+WATCH.split("/")[-1]+"/runs?branch=feat%2Fsmartdish-perf-orchestrator&event=workflow_dispatch&per_page=100")["workflow_runs"]
    matches=[x for x in rows if authentic(x,WATCH) and x["head_sha"]==r["head_sha"] and x["display_title"]=="PERF watchdog fixture-event "+seed]
    if claimed or any(x["status"]!="completed" for x in matches) or len(matches)>=2 or any(x["conclusion"]=="success" for x in matches):
        print("DEPLOY_FIXTURE_ALREADY_CLAIMED_OR_ACTIVE");return
    assert api("git/ref/heads/"+CTRL)["object"]["sha"]==r["head_sha"]
    if dry:
        print("MISSED_EVENT_FIXTURE_RECONCILE_DRY_RUN",prior);return
    payload={"ref":CTRL,"inputs":{"kind":"fixture-event","seed":seed,"parent_run":str(prior)}}
    subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/actions/workflows/{WATCH.split('/')[-1]}/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=40)
    print("MISSED_EVENT_FIXTURE_RECONCILE_DISPATCH_ACCEPTED",prior)

def main():
    event=os.environ["GITHUB_EVENT_NAME"]
    assert os.environ["GITHUB_REPOSITORY"]==REPO
    ref=os.environ["GITHUB_REF"]
    dry=event=="push"
    assert (dry and ref in ("refs/heads/infra/smartdish-perf-watchdog-trigger","refs/heads/infra/smartdish-watchdog-missed-event")) or (not dry and ref=="refs/heads/main")
    if event=="workflow_run":
        with open(os.environ["GITHUB_EVENT_PATH"]) as f:e=json.load(f)["workflow_run"]
        r=api("actions/runs/"+str(e["id"]))
        assert r["head_sha"]==e["head_sha"] and r["status"]=="completed"
        if authentic(r,WATCH):
            # One immutable deployment fixture only; all other watchdog events
            # are ignored. No product state is modified, no recursive trigger.
            if r["head_sha"]!="ac1e20746cbb3942a762c86c6c16c4932fbef356" or r["display_title"]!="PERF watchdog fixture-crash 75001" or r["conclusion"]!="failure":
                print("WATCHDOG_NON_FIXTURE_EVENT_IGNORED");return
            checkpoint=api("git/matching-refs/heads/ci/perf-watchdog-fixture-checkpoint-75001")
            assert any(x["ref"]=="refs/heads/ci/perf-watchdog-fixture-checkpoint-75001" and x["object"]["sha"]==r["head_sha"] for x in checkpoint)
            assert api("git/ref/heads/"+CTRL)["object"]["sha"]==r["head_sha"]
            key="refs/heads/ci/perf-watchdog-fixture-restart-"+str(r["id"])+"-1"
            if any(x["ref"]==key for x in api("git/matching-refs/heads/ci/perf-watchdog-fixture-restart-"+str(r["id"])+"-1")):
                print("DEPLOY_FIXTURE_DUPLICATE_IGNORED");return
            payload={"ref":CTRL,"inputs":{"kind":"fixture-event","seed":"75001","parent_run":str(r["id"])}}
            subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/actions/workflows/{WATCH.split('/')[-1]}/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=40)
            print("DEFAULT_BRANCH_FIXTURE_EVENT_DISPATCH_ACCEPTED",r["id"]);return
        assert authentic(r,LOOP)
    if event in ("schedule","push"):
        deployment_fixture(dry)
    pin=api("git/ref/heads/"+PROD)["object"]["sha"]
    state=json.loads(base64.b64decode(api("contents/"+STATE+"?ref="+pin)["content"]))
    rows=api("actions/workflows/"+LOOP.split("/")[-1]+"/runs?branch=feat%2Fsmartdish-perf-orchestrator&per_page=30")["workflow_runs"]
    rows=[r for r in rows if authentic(r,LOOP) and r["event"] in ("push","workflow_dispatch")]
    owner=rows[0] if rows else None
    watches=[];claimed=False
    if owner:
        oid=owner["id"]
        ws=api("actions/workflows/"+WATCH.split("/")[-1]+"/runs?branch=feat%2Fsmartdish-perf-orchestrator&event=workflow_dispatch&per_page=100")["workflow_runs"]
        watches=[w for w in ws if authentic(w,WATCH) and w["display_title"]=="PERF watchdog reconcile "+str(oid)]
        refkey=f"refs/heads/ci/perf-watchdog-resume-{oid}-1"
        claimed=any(x["ref"]==refkey for x in api("git/matching-refs/heads/ci/perf-watchdog-resume-"+str(oid)+"-1"))
    decision=route(state,owner,watches,claimed)
    print(json.dumps({"decision":decision,"product_head":pin,"owner_run":owner["id"] if owner else None,"dry_run":dry,"motion_authorization":"NONE"}))
    if dry:
        assert decision=="GOAL_COMPLETE"
        return
    if decision!="DISPATCH":return
    assert owner and owner["conclusion"] in ("success","failure","timed_out","cancelled")
    payload={"ref":CTRL,"inputs":{"kind":"reconcile","seed":str(owner["id"]),"parent_run":str(owner["id"])}}
    subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/actions/workflows/{WATCH.split('/')[-1]}/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=40)
    print("WATCHDOG_EVENT_DISPATCH_ACCEPTED",owner["id"])
if __name__=="__main__":main()
