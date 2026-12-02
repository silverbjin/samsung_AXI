"""Default-branch, evidence-scoped recovery reconciliation. No AI or motion.
Explicit dispatch is the fast path. This watchdog only fills a missing
successor after its parent is terminal and the grace interval has passed.
Unknown failures are held, never retried with the same recipe.
"""
import base64,datetime,json,os
from recovery import api,head,verify_red,strict_pass,dispatch,need,REPO,PB,REC,PROD,REPAIR_BASE,LATEST_RED,WORK,D

def decide(repair, verify, integrate, controller_moved, product_moved):
    if product_moved:
        return "CHECK_PRODUCT_RECEIPT"
    if len(repair)>1 or len(verify)>1 or len(integrate)>1:
        return "ACTIVE_BLOCKED_DUPLICATE"
    if not repair:
        return "ACTIVE_BLOCKED_CONTROLLER_DRIFT" if controller_moved else "DISPATCH_REPAIR"
    r=repair[0]
    if r["status"]!="completed":return "WAIT_REPAIR"
    if r["conclusion"]!="success":return "ACTIVE_BLOCKED_REPAIR_RED"
    if not controller_moved:return "ACTIVE_BLOCKED_NO_REPAIR_COMMIT"
    if not verify:return "DISPATCH_VERIFY"
    v=verify[0]
    if v["status"]!="completed":return "WAIT_VERIFY"
    if v["conclusion"]!="success":return "ACTIVE_BLOCKED_UNREGISTERED_VERIFY_RED"
    if not integrate:return "DISPATCH_INTEGRATE"
    i=integrate[0]
    if i["status"]!="completed":return "WAIT_INTEGRATE"
    return "ACTIVE_BLOCKED_NO_PRODUCT_COMMIT" if i["conclusion"]=="success" else "ACTIVE_BLOCKED_INTEGRATE_RED"

def read(path,ref):
    return json.loads(base64.b64decode(api("contents/"+str(path)+"?ref="+ref)["content"]))

def authentic(r,main):
    return (r["head_branch"]=="main" and r["head_sha"]==main and
        r["head_repository"]["full_name"]==REPO and
        r["path"].split("@")[0]==".github/workflows/"+WORK and r["run_attempt"]==1)

def old_enough(r):
    now=datetime.datetime.now(datetime.timezone.utc)
    return (now-datetime.datetime.fromisoformat(r["updated_at"].replace("Z","+00:00"))).total_seconds()>=120

def main():
    need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF"]=="refs/heads/main","WATCHDOG_SCOPE")
    main_sha=os.environ["GITHUB_SHA"]
    need(head("main")==main_sha,"WATCHDOG_STALE_MAIN")
    product=head(PB);controller=head(REC)
    goal=read(D/"RTF80_GOAL.json",product)
    need(goal["id"]=="OWNER_OFF_RTF80" and goal["status"]=="ACTIVE" and goal["target_native_rtf"]==.8 and goal["motion_authorization"]=="NONE" and goal["owner_acceptance"]=="HOLD","WATCHDOG_GOAL")
    if product==PROD:
        need(goal["next"]=="RTF51_ACTUAL_DDS_QUALIFICATION","WATCHDOG_NEXT")
    rows=api("actions/workflows/"+WORK+"/runs?branch=main&per_page=100")["workflow_runs"]
    rows=[r for r in rows if authentic(r,main_sha)]
    def runs(phase,parent):
        return [r for r in rows if r["display_title"]==f"RTF51 recovery {phase} {parent}"]
    repair=runs("repair",LATEST_RED)
    verify=runs("verify",repair[0]["id"]) if len(repair)==1 else []
    integrate=runs("integrate",verify[0]["id"]) if len(verify)==1 else []
    decision=decide(repair,verify,integrate,controller!=REPAIR_BASE,product!=PROD)
    status=dict(decision=decision,main=main_sha,product=product,controller=controller,registered_red=LATEST_RED,repair=[r["id"] for r in repair],verify=[r["id"] for r in verify],integrate=[r["id"] for r in integrate],goal_pass=False,motion_authorization="NONE")
    print(json.dumps(status),flush=True)
    if decision=="CHECK_PRODUCT_RECEIPT":
        need(len(repair)==len(verify)==len(integrate)==1 and integrate[0]["status"]=="completed" and integrate[0]["conclusion"]=="success","SUCCESSOR_NOT_PROVEN")
        proof=strict_pass(verify[0]["id"],controller)
        need(goal["next"]=="RTF04_NATIVE_PRODUCT_STARTUP_SHUTDOWN_INTEGRATION" and goal["stages"]["RTF04"]["rtf51_recovery"]==proof,"SUCCESSOR_RECEIPT")
        print("RTF51_RECOVERY_AND_SUCCESSOR_PROVEN",product,flush=True)
        return
    if decision=="DISPATCH_REPAIR":
        # Main deployment push normally created repair; schedule is the fallback.
        if os.environ["GITHUB_EVENT_NAME"]!="schedule":return
        verify_red()
        need(head(PB)==PROD and head(REC)==REPAIR_BASE,"REPAIR_HEAD_DRIFT")
        current=api("actions/workflows/"+WORK+"/runs?branch=main&per_page=100")["workflow_runs"]
        if any(authentic(x,main_sha) and x["display_title"]==f"RTF51 recovery repair {LATEST_RED}" for x in current):return
        dispatch("repair",REPAIR_BASE,LATEST_RED)
    elif decision in ("DISPATCH_VERIFY","DISPATCH_INTEGRATE"):
        r=repair[0]
        receipt=read(D/"RTF51_RECOVERY_RECEIPT.json",controller)
        need(receipt["repair_run"]==r["id"] and receipt["trusted_main"]==main_sha and all(receipt.get(k)==v for k,v in verify_red().items()),"WATCHDOG_REPAIR_RECEIPT")
        parent=r if decision=="DISPATCH_VERIFY" else verify[0]
        if not old_enough(parent):
            print("RTF51_EXPLICIT_DISPATCH_GRACE",flush=True);return
        if decision=="DISPATCH_INTEGRATE":strict_pass(parent["id"],controller)
        need(head(PB)==PROD and head(REC)==controller and head("main")==main_sha,"WATCHDOG_HEAD_DRIFT")
        # Re-read immediately before dispatch; workflow jobs retain their own
        # concurrency + immutable HEAD checks as a second barrier.
        current=api("actions/workflows/"+WORK+"/runs?branch=main&per_page=100")["workflow_runs"]
        phase="verify" if decision=="DISPATCH_VERIFY" else "integrate"
        if any(authentic(x,main_sha) and x["display_title"]==f"RTF51 recovery {phase} {parent['id']}" for x in current):return
        dispatch(phase,controller,parent["id"])
    elif decision.startswith("ACTIVE_BLOCKED"):
        # Durable workflow log records exact unregistered RED; no same-recipe retry.
        print("RTF51_ACTIVE_HOLD",json.dumps(status),flush=True)
if __name__=="__main__":main()
