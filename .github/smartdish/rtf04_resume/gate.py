import json,os,re,subprocess
REPO="silverbjin/samsung_AXI"
BASE="2b370157d5587ede206165b9c3241801b39adaa5"
BRANCH="feat/smartdish-e-observation-performance"
D="docs/reports/smartdish/e/performance/"
WORK="smartdish-product-qualification.yml"
def need(v,c):
    if not v:raise RuntimeError(c)
def api(p):return json.loads(subprocess.check_output(["gh","api","repos/"+REPO+"/"+p],timeout=30))
def head(b):return api("git/ref/heads/"+b)["object"]["sha"]
def read(path,pin):
    import base64
    return json.loads(base64.b64decode(api("contents/"+D+path+"?ref="+pin)["content"]))
def main():
    phase=os.environ["PHASE"];pin=os.environ["CANDIDATE"];ref=os.environ["GITHUB_REF"]
    need(os.environ["GITHUB_REPOSITORY"]==REPO and phase in ("qualify","verify") and re.fullmatch("[0-9a-f]{40}",pin),"SCOPE")
    need(ref in ("refs/heads/main","refs/heads/infra/smartdish-product-ci-mvp-freeze","refs/heads/infra/smartdish-product-ci-safe-directory"),"TRUSTED_REF")
    need(head(BRANCH)==pin,"PRODUCT_HEAD")
    goal=read("RTF80_GOAL.json",pin)
    need(goal["id"]=="OWNER_OFF_RTF80" and goal["status"]=="ACTIVE" and goal["owner_acceptance"]=="HOLD" and goal["motion_authorization"]=="NONE" and goal["next"]=="RTF04_NATIVE_PRODUCT_STARTUP_SHUTDOWN_INTEGRATION","GOAL")
    need(goal["stages"]["RTF04"]["rtf51_recovery"]["run"]==46771277186,"RTF51")
    if phase=="qualify":
        need(pin==BASE,"QUALIFY_PIN")
        r=api("actions/runs/46771470505")
        need(r["status"]=="completed" and r["conclusion"]=="success" and r["head_sha"]=="e102b9092feace3ce21d602621a75ee57be32095","PARENT")
    else:
        need(ref=="refs/heads/main" and pin!=BASE,"VERIFY_SCOPE")
        proof=read("LEVEL5_MVP_FREEZE_RECEIPT.json",pin)
        need(proof["base"]==BASE and proof["status"]=="FROZEN" and proof["motion_authorization"]=="NONE","FREEZE_RECEIPT")
        r=api("actions/runs/"+str(proof["qualification_run"]))
        need(r["head_sha"]==proof["trusted_main"] and r["head_branch"]=="main" and r["path"].split("@")[0]==".github/workflows/"+WORK,"QUALIFY_PARENT")
        # Parent publishes and dispatches from final job; wait for terminal status.
        import time
        for _ in range(24):
            if r["status"]=="completed":break
            time.sleep(5);r=api("actions/runs/"+str(proof["qualification_run"]))
        need(r["status"]=="completed" and r["conclusion"]=="success","QUALIFY_PARENT_RED")
        need(api("git/commits/"+pin)["parents"][0]["sha"]==BASE,"SUCCESSOR_PARENT")
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("phase="+phase+"\ncandidate="+pin+"\n")
    print("TRUSTED_PRODUCT_ADMITTED",phase,pin)
if __name__=="__main__":main()
