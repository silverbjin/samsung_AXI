"""Trusted Level5 RTF80 reconciliation, separate from sealed PERF06.
One registered successor, no arbitrary agent execution or motion."""
import base64,json,os,subprocess
from watchdog_trigger import api,authentic,REPO,CTRL,PROD
D="docs/reports/smartdish/e/performance/"
CTRL_PIN="c912f20a8bcc05a318b3263bb45583593d994313"
PRODUCT_BASE="f044517069f06fd226ecc3ec035c4390ae4041a6"
PARENT=46630446386
WORK=".github/workflows/smartdish-rtf80-continuation.yml"
QUAL=".github/workflows/smartdish-rtf80-goal.yml"
def need(ok,code):
    if not ok:raise RuntimeError(code)
def read(path,sha):
    return json.loads(base64.b64decode(api("contents/"+path+"?ref="+sha)["content"]))
def route(goal,product,claim,develop,verify,receipt):
    if goal["id"]!="OWNER_OFF_RTF80" or goal["target_native_rtf"]!=.8 or goal["motion_authorization"]!="NONE":return "INVALID_GOAL"
    if goal["status"]!="ACTIVE":return "STOP_NOT_ACTIVE"
    if goal["ai_on"]!="HOLD_UNTIL_GOAL_PASS":return "INVALID_ON_POLICY"
    if product==PRODUCT_BASE:
        if goal["next"]!="RTF04_PRODUCT_SPOOL_51_TOPIC_QUALIFICATION_AND_RTF05_06_INTEGRATION":return "UNREGISTERED_NEXT_ACTIVE_HOLD"
        if claim:return "CLAIMED_AWAIT_COMMIT_OR_HOLD"
        if develop:return "DEVELOP_ALREADY_REQUESTED"
        return "DISPATCH_DEVELOP"
    if not receipt or receipt.get("base")!=PRODUCT_BASE or receipt.get("controller_source")!=CTRL_PIN or receipt.get("parent_run")!=PARENT:return "UNREGISTERED_PRODUCT_ACTIVE_HOLD"
    if goal["next"]!="RTF51_ACTUAL_DDS_QUALIFICATION":return "UNREGISTERED_NEXT_ACTIVE_HOLD"
    if len(develop)!=1 or develop[0]["id"]!=receipt["controller_run"] or develop[0]["status"]!="completed":return "DEVELOP_ACTIVE_OR_UNCERTAIN"
    if verify:return "VERIFY_ALREADY_REQUESTED"
    if develop[0]["conclusion"]!="success":return "COMMIT_EXISTS_PARENT_FAILED_ACTIVE_HOLD"
    return "DISPATCH_VERIFY"
def main():
    event=os.environ["GITHUB_EVENT_NAME"];ref=os.environ["GITHUB_REF"]
    need(os.environ["GITHUB_REPOSITORY"]==REPO,"RTF_REPO")
    dry=ref=="refs/heads/infra/smartdish-rtf80-watchdog" and event=="push"
    need(dry or ref=="refs/heads/main","RTF_TRIGGER_SCOPE")
    if event=="workflow_run":
        with open(os.environ["GITHUB_EVENT_PATH"]) as f:e=json.load(f)["workflow_run"]
        r=api("actions/runs/"+str(e["id"]))
        need(r["head_sha"]==e["head_sha"] and r["status"]=="completed" and (authentic(r,QUAL) or authentic(r,WORK)),"RTF_EVENT_SCOPE")
    ctrl=api("git/ref/heads/"+CTRL)["object"]["sha"]
    if ctrl!=CTRL_PIN:
        print("RTF_CONTROLLER_CHANGED_ACTIVE_HOLD");return
    parent=api("actions/runs/"+str(PARENT))
    need(authentic(parent,QUAL) and parent["status"]=="completed" and parent["conclusion"]=="success" and parent["head_sha"]=="8bb0c9f3b7ab750f9d61ac1dc6542b3041f83d59","RTF_PARENT")
    q=read(D+"RTF80_CONTINUATION_REQUEST.json",ctrl)
    need(q["parent_run"]==PARENT and q["product_base"]==PRODUCT_BASE and q["target"]==.8 and q["motion_authorization"]=="NONE","RTF_REQUEST")
    product=api("git/ref/heads/"+PROD)["object"]["sha"]
    goal=read(D+"RTF80_GOAL.json",product)
    rows=api("actions/workflows/"+WORK.split("/")[-1]+"/runs?branch=feat%2Fsmartdish-perf-orchestrator&event=workflow_dispatch&per_page=100")["workflow_runs"]
    rows=[r for r in rows if authentic(r,WORK) and r["head_sha"]==CTRL_PIN]
    develops=[r for r in rows if r["display_title"]=="RTF80 continuation develop "+str(PARENT)]
    key="refs/heads/ci/rtf80-next-"+str(PARENT)+"-1"
    claims=api("git/matching-refs/heads/ci/rtf80-next-"+str(PARENT)+"-1")
    claimed=any(x["ref"]==key and x["object"]["sha"]==CTRL_PIN for x in claims)
    receipt=None
    if product!=PRODUCT_BASE:
        try:receipt=read(D+"RTF80_CONTINUATION_RECEIPT.json",product)
        except Exception:pass
    verifies=[r for r in rows if receipt and r["display_title"]=="RTF80 continuation verify "+str(receipt["controller_run"])]
    decision=route(goal,product,claimed,develops,verifies,receipt)
    print(json.dumps(dict(decision=decision,product=product,controller=ctrl,parent=PARENT,dry_run=dry,goal_status=goal["status"],goal_pass=False,motion_authorization="NONE")))
    if dry:
        need(decision=="DISPATCH_DEVELOP","RTF_DRY_ROUTE");return
    if decision not in ("DISPATCH_DEVELOP","DISPATCH_VERIFY"):return
    payload={"ref":CTRL,"inputs":{"phase":"develop" if decision=="DISPATCH_DEVELOP" else "verify","parent_run":str(PARENT if decision=="DISPATCH_DEVELOP" else receipt["controller_run"]),"candidate_sha":product}}
    subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/actions/workflows/{WORK.split('/')[-1]}/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=45)
    print("RTF80_WATCHDOG_DISPATCH_ACCEPTED",decision)
if __name__=="__main__":main()
