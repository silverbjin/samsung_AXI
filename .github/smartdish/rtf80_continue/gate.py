"""Trusted RTF04 terminal gate; no execution of downloaded product code."""
import base64,hashlib,json,os,re,subprocess,sys,tarfile,zipfile,io
from pathlib import Path
REPO="silverbjin/samsung_AXI"
BRANCH="feat/smartdish-e-observation-performance"
SOURCE="c64477fe378084a1c8b88101498360eeec51125d"
RUN=46783003988
WORK=".github/workflows/smartdish-rtf04-product-protocol.yml"
D="docs/reports/smartdish/e/performance/"
QA={
"e_independent_qa.json":("verdict","E_INDEPENDENT_CI_PRODUCT_AI_OFF_PHYSICAL_QA_PASS"),
"arch_shadow_review.json":("result","OBSERVATION_INTEGRITY_PASS"),
"arch_safety_live_review.json":("result","NOMINAL_SHADOW_COMPARISON_PASS"),
"mode_gate.json":("gate","G03_OFF_PASS"),
"startup_review.json":("result","PERF06_OBSERVER_STARTUP_ORIGINAL_PASS"),
"scan_ingress_review.json":("result","PERF06_ACTUAL_SCAN_INGRESS_PASS"),
"native_archive_review.json":("result","RTF04_NATIVE_ARCHIVE_PARITY_PASS")}
def need(ok,code):
    if not ok:raise ValueError(code)
def api(path):
    return json.loads(subprocess.check_output(["gh","api","repos/"+REPO+"/"+path],timeout=60))
def head(branch):return api("branches/"+branch)["commit"]["sha"]
def digest(b):return "sha256:"+hashlib.sha256(b).hexdigest()
def identity(r,run=RUN,source=SOURCE):
    need(r["id"]==run and r["head_sha"]==source and r["head_branch"]==BRANCH and r["head_repository"]["full_name"]==REPO and r["path"].split("@")[0]==WORK and r["run_attempt"]==1,"RUN_IDENTITY")
def route(run,jobs,terminal):
    identity(run)
    if run["status"]!="completed":return "WAIT_TERMINAL"
    names={j["name"]:j for j in jobs}
    need(len(names)==len(jobs) and set(names)=={"protocol","actual-off","independent-qa","terminal"} and all(j["status"]=="completed" for j in jobs),"JOB_SET")
    need(names["terminal"]["conclusion"]=="success","TERMINAL_JOB")
    expected={k:names[n]["conclusion"] for k,n in (("PROTOCOL","protocol"),("OFF","actual-off"),("QA","independent-qa"))}
    need(terminal["source_sha"]==SOURCE and str(terminal["run_id"])==str(RUN) and str(terminal["attempt"])=="1" and terminal["jobs"]==expected and terminal["owner_acceptance"]=="HOLD" and terminal["goal_pass"] is False and terminal["motion_authorization"]=="NONE","TERMINAL_IDENTITY")
    green=all(v=="success" for v in expected.values())
    need(terminal["rtf04_ci_pass"] is green and terminal["next_task"]==("RTF05_OFFLINE_TF_EVIDENCE_PREPARE" if green else "RTF04_ANALYZE_FIRST_RED_ORIGINAL_EVIDENCE"),"TERMINAL_ROUTE")
    need((run["conclusion"]=="success")==green,"RUN_CONCLUSION")
    return "GREEN_RTF05" if green else "RED_DIAGNOSE"
def artifact(run,name,limit):
    rows=[a for a in api("actions/runs/"+str(run)+"/artifacts?per_page=100")["artifacts"] if a["name"]==name and not a["expired"]]
    need(len(rows)==1,"ARTIFACT_SET:"+name);a=rows[0]
    need(0<a["size_in_bytes"]<=limit and re.fullmatch("sha256:[0-9a-f]{64}",a["digest"]) is not None,"ARTIFACT_LIMIT")
    data=subprocess.check_output(["gh","api","repos/"+REPO+"/actions/artifacts/"+str(a["id"])+"/zip"],timeout=180)
    need(len(data)<=limit and digest(data)==a["digest"],"ARTIFACT_HASH")
    return data,dict(id=a["id"],digest=a["digest"],name=name)
def zip_json(data,name):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        rows=[i for i in z.infolist() if i.filename==name or i.filename=="qa/"+name or i.filename=="terminal/"+name or i.filename=="proof/"+name]
        need(len(rows)==1 and rows[0].file_size<=4_000_000,"ZIP_JSON:"+name)
        return json.loads(z.read(rows[0]))
def check_green(data):
    rows={n:zip_json(data,n) for n in QA}
    for n,(k,v) in QA.items():
        q=rows[n]
        need(q[k]==v and q["source_sha"]==SOURCE and str(q["run_id"])==str(RUN),"QA_ID:"+n)
        if n not in ("e_independent_qa.json","mode_gate.json"):need(q["motion_authorization"]=="NONE","QA_AUTH")
    m=rows["mode_gate.json"];a=m["tar_sha256"];count=m["internal_files"]
    need(m["mode"]=="OFF" and re.fullmatch("[0-9a-f]{64}",a) and type(count) is int and count>0,"MODE_ARCHIVE")
    for n,q in rows.items():
        ar=q.get("archive",q)
        need(ar["tar_sha256"]==a and ar["internal_files"]==count,"QA_ARCHIVE:"+n)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in ("e_independent_qa.json","arch_shadow_review.json","arch_safety_live_review.json"):
            path=n if n in z.namelist() else "qa/"+n
            need(hashlib.sha256(z.read(path)).hexdigest()==m["qa_sha256"][n],"MODE_QA_HASH")
    return dict(tar_sha256=a,internal_files=count,qa={n:q[QA[n][0]] for n,q in rows.items()})
def red_receipts(data):
    result={}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries=[i for i in z.infolist() if i.filename.endswith("a04-live.tar.gz")]
        need(len(entries)==1 and entries[0].file_size<=800_000_000,"RED_TAR")
        side=[i for i in z.infolist() if i.filename.endswith("a04-live.tar.gz.sha256")]
        need(len(side)==1 and side[0].file_size<=1000,"RED_SIDECAR")
        b=z.read(entries[0]);need(hashlib.sha256(b).hexdigest()==z.read(side[0]).decode().split()[0],"RED_TAR_HASH")
        wanted=("session/evidence.json","supervisor.json","session/architecture_shadow/raw/native_receipt.json","session/architecture_shadow/raw/red_custody.json","session/ui_result.json")
        with tarfile.open(fileobj=io.BytesIO(b),mode="r:gz") as t:
            seen=set();total=0
            for m in t:
                total+=m.size;need(total<=2_000_000_000 and len(seen)<3000 and m.name not in seen and not m.name.startswith("/") and ".." not in Path(m.name).parts and (m.isfile() or m.isdir()),"RED_TAR_LIMIT")
                seen.add(m.name)
                for n in wanted:
                    if m.name=="a04_live/"+n:
                        need(m.isfile() and m.size<=4_000_000,"RED_JSON_LIMIT")
                        q=json.load(t.extractfile(m))
                        result[n]={k:q[k] for k in ("first_error","verdict","navigate_to_pose_goals_sent","process_exit","reason","received","written","dropped","complete","writer_stopped","scope","source_sha","run_id","state","completed","product_pass") if k in q}
    return result
def main():
    need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF"]=="refs/heads/main","CONTROLLER_SCOPE")
    out=Path("decision");out.mkdir(exist_ok=True)
    r=api("actions/runs/"+str(RUN));identity(r)
    current=head(BRANCH)
    decision=dict(source_sha=SOURCE,run_id=RUN,current_head=current,goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE",paid_ai=False)
    if current!=SOURCE:
        try:
            rec=json.loads(base64.b64decode(api("contents/"+D+"RTF04_GREEN_CONTINUATION_RECEIPT.json?ref="+current)["content"]))
            commit=api("git/commits/"+current)
            need(rec["source_sha"]==SOURCE and rec["run_id"]==RUN and rec["goal_pass"] is False and rec["owner_acceptance"]=="HOLD" and commit["parents"][0]["sha"]==SOURCE,"SUCCESSOR_ID")
            for path,name in (("scripts/smartdish_e_rtf05_offline_tf.py","offline_tf.py"),("tests/test_smartdish_e_rtf05_offline_tf.py","test_offline_tf.py")):
                raw=base64.b64decode(api("contents/"+path+"?ref="+current)["content"])
                want=Path(__file__).with_name(name).read_bytes()
                if name.startswith("test_"):want=want.replace(b"from offline_tf import reconstruct",b"from smartdish_e_rtf05_offline_tf import reconstruct").replace(b"import gzip,hashlib,json,tempfile,unittest",b"import gzip,hashlib,json,tempfile,unittest,sys").replace(b"from pathlib import Path\n",b"from pathlib import Path\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))\n")
                need(raw==want,"SUCCESSOR_FILE")
            # One independent verification result for the exact successor.
            runs=api("actions/workflows/smartdish-rtf80-stage-continuation.yml/runs?branch=main&per_page=50")["workflow_runs"]
            verified=False
            for prev in runs:
                if prev["status"]!="completed" or prev["conclusion"]!="success":continue
                arts=api("actions/runs/"+str(prev["id"])+"/artifacts?per_page=100")["artifacts"]
                if any(a["name"]=="rtf05-verified-"+current and not a["expired"] for a in arts):
                    verified=True;break
            decision["route"]="SUCCESSOR_VERIFIED" if verified else "VERIFY_SUCCESSOR"
            decision["candidate"]=current
        except Exception as e:
            decision["route"]="ACTIVE_BLOCKED_HEAD_DRIFT"
            decision["reason"]=type(e).__name__+":"+str(e)
    elif r["status"]!="completed":
        decision["route"]="WAIT_TERMINAL"
    else:
        jobs=api("actions/runs/"+str(RUN)+"/jobs?per_page=100")["jobs"]
        t,tm=artifact(RUN,"rtf04-terminal-"+str(RUN),2_000_000)
        decision["terminal_artifact"]=tm;decision["route"]=route(r,jobs,zip_json(t,"result.json"))
        if decision["route"]=="GREEN_RTF05":
            q,qm=artifact(RUN,"rtf04-native-off-qa-"+str(RUN),40_000_000)
            decision["qa_artifact"]=qm;decision["proof"]=check_green(q)
            arts=[a for a in api("actions/runs/"+str(RUN)+"/artifacts?per_page=100")["artifacts"] if a["name"]=="rtf04-native-off-"+str(RUN) and not a["expired"]]
            need(len(arts)==1 and re.fullmatch("sha256:[0-9a-f]{64}",arts[0]["digest"]),"OFF_ARTIFACT")
            b,bm=artifact(RUN,"rtf04-native-off-"+str(RUN),800_000_000)
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                names=[i for i in z.infolist() if i.filename.endswith("a04-live.tar.gz")]
                need(len(names)==1 and names[0].file_size<=800_000_000,"GREEN_TAR")
                h=hashlib.sha256()
                with z.open(names[0]) as f:
                    for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
                need(h.hexdigest()==decision["proof"]["tar_sha256"],"GREEN_TAR_HASH")
            decision["off_artifact"]=bm
        else:
            try:
                b,bm=artifact(RUN,"rtf04-native-off-"+str(RUN),800_000_000)
                decision["off_artifact"]=bm;decision["receipts"]=red_receipts(b)
            except Exception as e:decision["original_evidence_error"]=type(e).__name__+":"+str(e)
            decision["failed_jobs"]=[]
            for j in jobs:
                if j["conclusion"]!="failure":continue
                log=subprocess.check_output(["gh","api","repos/"+REPO+"/actions/jobs/"+str(j["id"])+"/logs"],timeout=90).decode(errors="replace")
                log=re.sub(r"(?:sk-(?:proj-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})","[REDACTED]",log)
                (out/("job-"+str(j["id"])+".log")).write_text(log[-100000:])
                decision["failed_jobs"].append(dict(id=j["id"],name=j["name"],markers=[x[-500:] for x in log.splitlines() if re.search(r"(RuntimeError|ValueError|QAError|E_CI_APT_|Traceback|\[error\])",x)][-20:]))
            decision["next"]="ACTIVE_BLOCKED_UNREGISTERED_RED"
            decision["automatic_patch"]=False
    (out/"result.json").write_text(json.dumps(decision,indent=2,ensure_ascii=False)+"\n")
    (out/"EDU_KO.md").write_text("# RTF80 종료 이벤트 독립 판정\n\n"+json.dumps(decision,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(decision,ensure_ascii=False),flush=True)
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("route="+decision["route"]+"\ncandidate="+decision.get("candidate","")+"\n")
if __name__=="__main__":main()
