"""Authenticate terminal event, atomic claim, exact product CAS. Never declare RTF goal PASS."""
import base64,hashlib,json,os,re,subprocess,time,zipfile
from pathlib import Path
REPO="silverbjin/samsung_AXI";CTRL="feat/smartdish-perf-orchestrator";PROD="feat/smartdish-e-observation-performance"
D="docs/reports/smartdish/e/performance/"
Q=json.loads((Path(__file__).resolve().parents[1]/D/"RTF80_CONTINUATION_REQUEST.json").read_text())
WORK=".github/workflows/smartdish-rtf80-continuation.yml"
def api(p):return json.loads(subprocess.check_output(["gh","api",f"repos/{REPO}/{p}"],timeout=45))
def need(x,y):
    if not x:raise RuntimeError(y)
def pin(branch):return api("git/ref/heads/"+branch)["object"]["sha"]
def auth(r,path):
    need(r["head_branch"]==CTRL and r["head_repository"]["full_name"]==REPO and r["repository"]["full_name"]==REPO and r["run_attempt"]==1 and r["path"].split("@")[0]==path,"RTF_EVENT_ID")
def prior():
    r=api("actions/runs/"+str(Q["parent_run"]));auth(r,".github/workflows/smartdish-rtf80-goal.yml")
    need(r["status"]=="completed" and r["conclusion"]=="success" and r["head_sha"]==Q["parent_source"],"RTF_PARENT_TERMINAL")
    a=api("actions/artifacts/"+str(Q["parent_artifact"]));need(not a["expired"] and a["digest"]=="sha256:"+Q["parent_digest"] and a["workflow_run"]["id"]==r["id"],"RTF_PARENT_ARTIFACT")
    data=subprocess.check_output(["gh","api",f"repos/{REPO}/actions/artifacts/{a['id']}/zip"],timeout=60)
    need(hashlib.sha256(data).hexdigest()==Q["parent_digest"],"RTF_PARENT_HASH")
    import io
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        need(z.testzip() is None and z.namelist()==["result.json"],"RTF_PARENT_ZIP")
        v=json.loads(z.read("result.json"))
    need(v["controller_run"]==r["id"] and v["request"]["product_pin"]==Q["product_base"] and v["result"]=="RTF06_L0_PASS_RUNTIME_INTEGRATION_REQUIRED" and v["goal_pass"] is False,"RTF_PARENT_RECEIPT")
def claim():
    key="refs/heads/ci/rtf80-next-"+str(Q["parent_run"])+"-1"
    p=subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/git/refs","--input","-"],input=json.dumps(dict(ref=key,sha=os.environ["GITHUB_SHA"])),text=True,capture_output=True,timeout=45)
    if p.returncode==0:return True
    rows=api("git/matching-refs/heads/ci/rtf80-next-"+str(Q["parent_run"])+"-1")
    need(any(x["ref"]==key and x["object"]["sha"]==os.environ["GITHUB_SHA"] for x in rows),"RTF_CLAIM_ERROR")
    return False
def state(root):
    g=json.loads((root/D/"RTF80_GOAL.json").read_text())
    need(g["id"]==Q["goal"] and g["status"]=="ACTIVE" and g["target_native_rtf"]==.8 and g["ai_on"]=="HOLD_UNTIL_GOAL_PASS" and g["motion_authorization"]=="NONE","RTF_GOAL_SCOPE")
    return g
def dispatch(parent,candidate):
    payload=dict(ref=CTRL,inputs=dict(phase="verify",parent_run=str(parent),candidate_sha=candidate))
    subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/actions/workflows/{Path(WORK).name}/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=45)
def wait_parent(rid):
    end=time.monotonic()+240
    while True:
        r=api("actions/runs/"+str(rid));auth(r,WORK)
        need(r["head_sha"]==os.environ["GITHUB_SHA"] and r["display_title"]=="RTF80 continuation develop "+str(Q["parent_run"]),"RTF_DEVELOP_PARENT")
        if r["status"]=="completed":need(r["conclusion"]=="success","RTF_DEVELOP_FAILED");return
        need(time.monotonic()<end,"RTF_PARENT_WAIT");time.sleep(5)
