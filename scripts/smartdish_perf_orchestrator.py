"""PERF controller: exact terminal event admission; never interprets model output as authority."""
import argparse, hashlib, json, re, subprocess, time, zipfile
from pathlib import Path

REPO="silverbjin/samsung_AXI"
BRANCH="feat/smartdish-e-observation-performance"
WORKFLOWS={
 "smartdish-perf05-archive-l1-perf06.yml":("perf05-l1-perf06-final-",("archive-l1","seal-l1","perf06-pair / apt-policy","perf06-pair / actual-off","perf06-pair / independent-qa","perf06-pair / actual-on","perf06-pair / independent-on-qa","perf06-pair / completion","final")),
 "smartdish-perf06-startup-retry.yml":("perf06-startup-final-",("startup-l0","startup-dds","pair / apt-policy","pair / actual-off","pair / independent-qa","pair / actual-on","pair / independent-on-qa","pair / completion","final")),
 "smartdish-perf06-scan-recipe.yml":("perf06-scan-final-",("scan-l0","scan-dds","pair / apt-policy","pair / actual-off","pair / independent-qa","pair / actual-on","pair / independent-on-qa","pair / completion","final"))
}
def need(ok,code):
    if not ok:raise ValueError(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def api(path):
    return json.loads(subprocess.check_output(["gh","api",f"repos/{REPO}/{path}"],timeout=45))
def get_run(run):
    return api(f"actions/runs/{run}")
def valid_run(r,run,source):
    need(type(run) is int and run>0 and re.fullmatch("[0-9a-f]{40}",source) is not None,"ORCH_EVENT_FORMAT")
    need(r["id"]==run and r["head_sha"]==source and r["head_branch"]==BRANCH and r["run_attempt"]==1 and r["event"] in ("push","workflow_dispatch"),"ORCH_EVENT_ID")
    need(r["head_repository"]["full_name"]==REPO and r["repository"]["full_name"]==REPO,"ORCH_REPOSITORY")
    path=r["path"].split("@")[0].removeprefix(".github/workflows/")
    need(path in WORKFLOWS,"ORCH_WORKFLOW")
    return path
def classify(r,jobs,receipt,run,source):
    path=valid_run(r,run,source);need(r["status"]=="completed","ORCH_NOT_TERMINAL")
    names=WORKFLOWS[path][1];states={}
    for name in names:
        selected=[j for j in jobs if j["name"]==name]
        need(len(selected)==1 and selected[0]["status"]=="completed","ORCH_JOB:"+name)
        states[name]=selected[0]["conclusion"]
    need(receipt["source_sha"]==source and str(receipt["run_id"])==str(run) and receipt["owner_acceptance"]=="HOLD" and receipt["motion_authorization"]=="NONE","ORCH_RECEIPT")
    need(states["final"]=="success","ORCH_FINALIZER")
    if r["conclusion"]=="success" and all(v=="success" for v in states.values()):
        need(receipt["result"] in ("REVIEW_PERF06_PAIR_EVIDENCE","REVIEW_PERF06_CHANGED_PAIR_EVIDENCE") and all(v=="success" for v in receipt["stages"].values()),"ORCH_GREEN_RECEIPT")
        route="VERIFY_PAIR_THEN_PERF07";fault=None
    elif r["conclusion"]=="failure" and "failure" in states.values() and all(v in ("success","failure","skipped") for v in states.values()):
        need(receipt["result"]=="HOLD_OR_FAIL","ORCH_RED_RECEIPT")
        route="DIAGNOSE_READ_ONLY";fault=next(n for n in names if states[n]=="failure")
    else:route="HOLD";fault=None
    return dict(schema_version=1,event_key=f"{run}:1:{source}",run_id=run,source_sha=source,workflow=path,route=route,first_failed_job=fault,jobs=states,motion_authorization="NONE",owner_acceptance="HOLD")
def artifact(run,name,out):
    rows=api(f"actions/runs/{run}/artifacts?per_page=100")["artifacts"]
    selected=[a for a in rows if a["name"]==name and a["expired"] is False]
    need(len(selected)==1,"ORCH_ARTIFACT:"+name);a=selected[0]
    need(type(a["size_in_bytes"]) is int and 0<a["size_in_bytes"]<=10_000_000,"ORCH_ARTIFACT_SIZE")
    raw=subprocess.check_output(["gh","api",f"repos/{REPO}/actions/artifacts/{a['id']}/zip"],timeout=60)
    need(a["digest"]=="sha256:"+sha(raw),"ORCH_ARTIFACT_DIGEST")
    out.write_bytes(raw)
    with zipfile.ZipFile(out) as z:
        names=z.namelist()
        need(len(names)==len(set(names)) and all(not n.startswith("/") and ".." not in Path(n).parts for n in names) and sum(x.file_size for x in z.infolist())<=30_000_000,"ORCH_ZIP_SCOPE")
        need(z.testzip() is None,"ORCH_ZIP_CRC")
    return dict(id=a["id"],digest=a["digest"],name=name)
def pair_gate(run,source,root,*,scan=False):
    """Require full independent OFF and ON receipts, not the aggregate job alone."""
    result={};gates={}
    for mode in ("OFF","ON"):
        p=root/(mode.lower()+".zip");a=artifact(run,f"perf06-{mode.lower()}-qa-{run}",p)
        with zipfile.ZipFile(p) as z:
            g=json.loads(z.read("mode_gate.json"))
            need(g["gate"]==("G03_OFF_PASS" if mode=="OFF" else "G04_ON_PASS") and g["mode"]==mode and g["source_sha"]==source and str(g["run_id"])==str(run),"ORCH_MODE_GATE:"+mode)
            for name,field in (("e_independent_qa.json","verdict"),("arch_shadow_review.json","result"),("arch_safety_live_review.json","result")):
                raw=z.read(name);q=json.loads(raw)
                need(g["qa_sha256"][name]==sha(raw) and q["source_sha"]==source and str(q["run_id"])==str(run),"ORCH_QA:"+name)
                if field=="result":need(q[field]==("OBSERVATION_INTEGRITY_PASS" if name=="arch_shadow_review.json" else "NOMINAL_SHADOW_COMPARISON_PASS"),"ORCH_QA_RESULT")
                else:need(q[field]==("E_INDEPENDENT_CI_PRODUCT_AI_OFF_PHYSICAL_QA_PASS" if mode=="OFF" else "E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS"),"ORCH_B_RESULT")
                archive=q["archive"] if field=="verdict" else q
                need(archive["tar_sha256"]==g["tar_sha256"] and archive["internal_files"]==g["internal_files"],"ORCH_QA_ARCHIVE")
            if scan:
                sr=json.loads(z.read("scan_ingress_review.json"));st=json.loads(z.read("startup_review.json"))
                need(sr["result"]=="PERF06_ACTUAL_SCAN_INGRESS_PASS" and st["result"]=="PERF06_OBSERVER_STARTUP_ORIGINAL_PASS","ORCH_SCAN_STARTUP_REVIEW")
                for q in (sr,st):need(q["source_sha"]==source and str(q["run_id"])==str(run) and q["motion_authorization"]=="NONE","ORCH_SCAN_REVIEW_ID")
                need(sr["archive"]["tar_sha256"]==st["tar_sha256"]==g["tar_sha256"] and sr["archive"]["internal_files"]==st["internal_files"]==g["internal_files"],"ORCH_SCAN_REVIEW_ARCHIVE")
        gates[mode]=g
        result[mode]=a|{"tar_sha256":g["tar_sha256"],"gate":g["gate"]}
    # Same exact common contract as product gate; avoid importing ROS/QA dependencies.
    for k in ("base_ref","inputs","installed_common_modules","packages_sha256","resolved_runtime","nav_recovery","amcl_policy","launch_policy","launch_argv"):
        need(gates["OFF"]["common"][k]==gates["ON"]["common"][k],"ORCH_COMMON_DRIFT:"+k)
    need(gates["OFF"]["common"].get("contact_projection")==gates["ON"]["common"].get("contact_projection"),"ORCH_CONTACT_PROJECTION")
    result["common"]={"result":"G03_G04_COMMON_MODE_REGRESSION_PASS","motion_authorization":"NONE"}
    return result
def wait(run,source,seconds,out):
    until=time.monotonic()+seconds
    while True:
        r=get_run(run);path=valid_run(r,run,source)
        if r["status"]=="completed":break
        need(time.monotonic()<until,"ORCH_WAIT_BOUND")
        time.sleep(20)
    info=artifact(run,WORKFLOWS[path][0]+str(run),out/"final.zip")
    with zipfile.ZipFile(out/"final.zip") as z:receipt=json.loads(z.read("result.json"))
    jobs=api(f"actions/runs/{run}/jobs?per_page=100")["jobs"]
    decision=classify(r,jobs,receipt,run,source);decision["terminal_artifact"]=info
    if decision["route"]=="VERIFY_PAIR_THEN_PERF07":
        decision["pair"]=pair_gate(run,source,out,scan=path=="smartdish-perf06-scan-recipe.yml")
        decision["route"]="PERF07_COMPACT"
    (out/"decision.json").write_text(json.dumps(decision,indent=2)+"\n")
    print(json.dumps(decision))
    return decision
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run",type=int,required=True);p.add_argument("--source",required=True);p.add_argument("--seconds",type=int,default=0);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    need(0<=a.seconds<=6600,"ORCH_WAIT_LIMIT");a.out.mkdir(parents=True,exist_ok=False);wait(a.run,a.source,a.seconds,a.out)
