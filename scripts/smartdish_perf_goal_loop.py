"""Persistent PERF06 controller. Only trusted, evidence-specific recipes.
No arbitrary agent patch, no safety threshold relaxation, no Owner execution.
"""
import argparse,hashlib,json,math,os,re,statistics,subprocess,tarfile,time,zipfile
from pathlib import Path
from smartdish_perf_orchestrator import api,need
from smartdish_perf_fault_archive import sha
from smartdish_perf_goal import collect

REPO="silverbjin/samsung_AXI"
PRODUCT="feat/smartdish-e-observation-performance"
CONTROLLER="feat/smartdish-perf-orchestrator"
REPORT=Path("docs/reports/smartdish/e/performance")
INITIAL_RUN=46608279326
INITIAL_PIN="813572337147a885886e8c3ed089b9da57d219dd"
INITIAL_CONTROLLER=46608212659
BASE="fd8499fcb5feb4d4a00b87d6216789a7b56f1847"
ADMISSION_DIFF={
 ".github/workflows/smartdish-perf-auto-state-l0.yml",
 ".github/workflows/smartdish-perf06-scan-recipe.yml",
 str(REPORT/"PERF06_SCAN_RECIPE.json"),
 str(REPORT/"PERF_GOAL_LOOP_ADMISSION_EDU_KO.md"),
}
def js(p):return json.loads(Path(p).read_text())
def put(p,v):Path(p).write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
def git(root,*args):
    return subprocess.check_output(["git",*args],cwd=root,timeout=120,text=True).strip()
def poll(rid,seconds):
    end=time.monotonic()+seconds
    while True:
        x=api(f"actions/runs/{rid}")
        need(x["id"]==rid and x["run_attempt"]==1,"LOOP_RUN_ID")
        if x["status"]=="completed":return x
        need(time.monotonic()<end,"LOOP_TERMINAL_WAIT_BOUND")
        time.sleep(20)
def choose_recipe(ev,used):
    if ev.get("pair_pass"):return "GOAL_PASS"
    reason=ev.get("original",{}).get("fault",{}).get("reason")
    r=ev.get("resource",{})
    if ("RECORDER_PRIORITY" not in used and reason=="E_MOVING_SENSOR_OR_GRAPH"
        and r.get("pressure_some_avg10",0)>=30 and r.get("recorder_cores",0)>=.5
        and r.get("raw_drop")==0 and r.get("raw_integrity")=="COMPLETE"
        and r.get("valid_near_fault_samples",0)>=2):
        return "RECORDER_PRIORITY"
    p=ev.get("pose_wait",{})
    if ("POSE_EARLY_NEAREST" not in used and reason in ("E_PENDING_ROBOT_POSE_STALE","E_POSE_PENDING_GAP")
        and p.get("all_original_predecessors_eligible") is True
        and p.get("missing_successor") is True
        and type(p.get("max_predecessor_skew_ns")) is int
        and 0<=p["max_predecessor_skew_ns"]<=25_000_000
        and p.get("source_identity_verified") is True):
        return "POSE_EARLY_NEAREST"
    return "NO_NEW_ADMISSIBLE_REPAIR"
def meta_archive(ev,out):
    # Reuse the hash-verified original from collect; reopen only its exact
    # metadata for a different diagnostic purpose, never repeat motion.
    original=ev.get("original")
    if not original or "fault" not in original:return ev
    rid=original["run_id"];aid=original["artifact_id"]
    p=out/"metadata.zip"
    with p.open("xb") as f:
        subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{aid}/zip"],stdout=f,check=True,timeout=180)
    need("sha256:"+sha(p)==original["artifact_digest"],"LOOP_META_ZIP")
    tar=out/"metadata.tar.gz"
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None,"LOOP_META_CRC")
        with z.open("a04-live.tar.gz") as f,tar.open("xb") as dest:
            while b:=f.read(1<<20):dest.write(b)
    need(sha(tar)==original["tar_sha256"],"LOOP_META_TAR")
    wanted={"architecture_shadow/resource_samples.jsonl","architecture_shadow/resource_receipt.json",
            "architecture_shadow/processes.json","architecture_shadow/raw/receipt.json",
            "motion_pose.jsonl","pose_dds_received.jsonl"}
    selected={}
    with tarfile.open(tar,"r:gz") as t:
        for m in t:
            n=m.name.removeprefix("a04_live/session/")
            if m.isfile() and n in wanted:
                need(n not in selected and m.size<=80_000_000,"LOOP_META_MEMBER")
                selected[n]=t.extractfile(m).read()
    p.unlink();tar.unlink()
    fault=original["fault"];ft=fault["steady_ns"];source=original["source_sha"];run_id=str(rid)
    raw=json.loads(selected.get("architecture_shadow/raw/receipt.json",b"{}"))
    proc=json.loads(selected.get("architecture_shadow/processes.json",b"{}"))
    rr=json.loads(selected.get("architecture_shadow/resource_receipt.json",b"{}"))
    rows=[json.loads(l) for l in selected.get("architecture_shadow/resource_samples.jsonl",b"").splitlines()]
    recorder=proc.get("children",{}).get("recorder",{}).get("pid")
    if (recorder is not None and rr.get("source_sha")==source and str(rr.get("run_id"))==run_id
        and rr.get("samples")==len(rows) and rr.get("stopped") is True and rr.get("error") is None
        and raw.get("source_sha")==source and str(raw.get("run_id"))==run_id):
        pressures=[];cores=[]
        for a,b in zip(rows,rows[1:]):
            if not (a["steady_ns"]<=ft+2_000_000_000 and b["steady_ns"]>=ft-2_000_000_000):continue
            if any(x.get("source_sha")!=source or str(x.get("run_id"))!=run_id for x in (a,b)):continue
            m=re.search(r"(?m)^some avg10=([0-9.]+)",b.get("cpu_pressure",{}).get("text",""))
            old={x["pid"]:x for x in a["processes"]};new={x["pid"]:x for x in b["processes"]}
            if not m or recorder not in old or recorder not in new:continue
            x,y=old[recorder],new[recorder];dt=(b["steady_ns"]-a["steady_ns"])/1e9
            if dt<=0 or x["start_ticks"]!=y["start_ticks"] or a["clock_ticks_per_s"]!=b["clock_ticks_per_s"]:continue
            dc=y["user_ticks"]+y["system_ticks"]-x["user_ticks"]-x["system_ticks"]
            if dc<0:continue
            pressures.append(float(m.group(1)));cores.append(dc/b["clock_ticks_per_s"]/dt)
        if pressures:
            ev["resource"]=dict(pressure_some_avg10=statistics.median(pressures),
                recorder_cores=statistics.median(cores),valid_near_fault_samples=len(cores),
                raw_drop=raw.get("dropped"),raw_integrity=raw.get("recorder_integrity"),causal_proof=False)
    c=fault.get("context",{});robot=c.get("robot")
    if fault["reason"] in ("E_PENDING_ROBOT_POSE_STALE","E_POSE_PENDING_GAP") and robot and c.get("leg")=="TO_RETURN":
        target=robot["sim_ns"];phase=c.get("phase");last=None
        for line in selected.get("motion_pose.jsonl",b"").splitlines():
            x=json.loads(line)
            if x["phase"]==phase and x["robot_world"]["sim_ns"]<target:last=x
        previous={p["name"]:p["sim_ns"] for p in (last or {}).get("dish_world",[])}
        histories={}
        for line in selected.get("pose_dds_received.jsonl",b"").splitlines():
            x=json.loads(line);p=x.get("pose",{});n=p.get("name","")
            if n.startswith("smartdish_product_dish_") and p["steady_s"]*1e9<=ft and p["sim_ns"]>previous.get(n,-1):
                histories.setdefault(n,[]).append(p)
        candidates=[];missing=False
        for i in range(3):
            n="smartdish_product_dish_"+str(i).zfill(2);h=histories.get(n,[])
            before=[x for x in h if x["sim_ns"]<=target and 0<=ft/1e9-x["steady_s"]<=.5]
            if not before:break
            candidates.append(target-before[-1]["sim_ns"])
            missing|=not any(x["sim_ns"]>=target for x in h)
        ev["pose_wait"]=dict(all_original_predecessors_eligible=len(candidates)==3,
            missing_successor=missing,max_predecessor_skew_ns=max(candidates) if candidates else None,
            source_identity_verified=True,scope="ORIGINAL_DDS_DIAGNOSTIC_ONLY")
    return ev
def replace_once(s,a,b):
    need(s.count(a)==1,"LOOP_PREIMAGE");return s.replace(a,b)
def make_change(root,recipe):
    changed=[]
    if recipe=="RECORDER_PRIORITY":
        p=root/"scripts/smartdish_e_arch_session_shadow.py"
        a='''                    p=subprocess.Popen([sys.executable,"-u",str(Path(__file__).with_name(script)),*args],
                        stdout=log,stderr=subprocess.STDOUT,pass_fds=pass_fds)'''
        b='''                    argv=[sys.executable,"-u",str(Path(__file__).with_name(script)),*args]
                    if name=="recorder" and os.environ.get("SMARTDISH_E_PERF_POSE_BRACKET")=="1":
                        from smartdish_e_perf_recorder_priority import recorder_argv
                        argv=recorder_argv(argv,product=self.nominal_transition and self.owner_observation is None and self.negative_case is None and not self.preaccept)
                    p=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,pass_fds=pass_fds)'''
        p.write_text(replace_once(p.read_text(),a,b));changed.append(p)
        p=root/"scripts/smartdish_e_perf_recorder_priority.py"
        need(not p.exists(),"LOOP_RECIPE_ALREADY_APPLIED")
        p.write_text('''"""CI-only passive raw recorder scheduling experiment."""
from smartdish_e_perf_scan_ingress import admit
def recorder_argv(argv,*,product):
    admit(product=product,owner=None)
    if not isinstance(argv,list) or len(argv)<3 or not argv[2].endswith("/smartdish_e_arch_recorder_node.py"):
        raise RuntimeError("PERF_RECORDER_PRIORITY_SCOPE")
    return ["nice","-n","5",*argv]
''');changed.append(p)
        p=root/"tests/test_smartdish_e_perf_recorder_priority.py"
        need(not p.exists(),"LOOP_TEST_ALREADY_EXISTS")
        p.write_text('''import sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_recorder_priority import recorder_argv
class Priority(unittest.TestCase):
    def test_only_recorder(self):
        a=[sys.executable,"-u","/tmp/smartdish_e_arch_recorder_node.py"]
        with patch("smartdish_e_perf_recorder_priority.admit") as gate:
            self.assertEqual(recorder_argv(a,product=True),["nice","-n","5",*a]);gate.assert_called_once_with(product=True,owner=None)
            with self.assertRaises(RuntimeError):recorder_argv([sys.executable,"-u","/tmp/safety.py"],product=True)
    def test_actual_process_nice(self):
        a=subprocess.check_output(["nice","-n","5",sys.executable,"-c","import os;print(os.nice(0))"],text=True)
        self.assertGreaterEqual(int(a),5)
if __name__=="__main__":unittest.main()
''');changed.append(p)
    elif recipe=="POSE_EARLY_NEAREST":
        p=root/"scripts/smartdish_e_product_pose_window.py"
        a='                if not q or q[-1]["sim_ns"]<target:return None\n                limit=50_000_000'
        b='''                if not q:return None
                if q[-1]["sim_ns"]<target:
                    # Evidence-confirmed predecessor within half a 20Hz
                    # period. No re-use, interpolation, skipping or restamp.
                    if target-q[-1]["sim_ns"]>25_000_000:return None
                    limit=25_000_000
                else:limit=50_000_000'''
        p.write_text(replace_once(p.read_text(),a,b));changed.append(p)
        p=root/"tests/test_smartdish_e_perf_pose_bracket.py";s=p.read_text()
        s=replace_once(s,'q.seed(raw,hist);self.assertIsNone(q.choose())','q.seed(raw,hist);self.assertIsNotNone(q.choose())')
        s=replace_once(s,'q=PoseWindow("r",("d",),bracket=True);q.push(row("r",100));q.push(row("d",77));self.assertIsNone(q.choose())','q=PoseWindow("r",("d",),bracket=True);q.push(row("r",100));q.push(row("d",74));self.assertIsNone(q.choose())')
        s=replace_once(s,'q.push(row("d",127));r,d=q.choose();self.assertEqual(d[0]["sim_ns"],77000000);q.consume(r,d)','q.push(row("d",127));r,d=q.choose();self.assertEqual(d[0]["sim_ns"],74000000);q.consume(r,d)')
        s=replace_once(s,'q.push(row("r",150));self.assertIsNone(q.choose());q.push(row("d",177));r,d=q.choose();self.assertEqual(d[0]["sim_ns"],127000000)','q.push(row("r",150));r,d=q.choose();self.assertEqual(d[0]["sim_ns"],127000000);q.consume(r,d)')
        s=replace_once(s,'    def test_legacy_unchanged(self):','''    def test_early_original_boundary(self):
        q=PoseWindow("r",("d",),bracket=True);q.push(row("r",100));p=row("d",75);q.push(p)
        r,d=q.choose();self.assertIs(d[0],p);q.consume(r,d);q.push(row("r",150));self.assertIsNone(q.choose())
        q.push(row("d",124));self.assertIsNone(q.choose())
    def test_legacy_unchanged(self):''')
        p.write_text(s);changed.append(p)
    else:raise ValueError("LOOP_UNREGISTERED_RECIPE")
    return changed
def exact_source(root,source):
    current=git(root,"rev-parse","HEAD")
    if current==source:return
    need(source==INITIAL_PIN and current==BASE,"LOOP_SOURCE_DRIFT")
    need(set(git(root,"diff","--name-only",source,current).splitlines())==ADMISSION_DIFF,"LOOP_ADMISSION_DIFF")
def commit_push(root,paths,message,parent):
    expected={str(p.relative_to(root)) for p in paths}
    git(root,"add",*sorted(expected))
    need(set(git(root,"diff","--cached","--name-only").splitlines())==expected,"LOOP_CHANGED_SCOPE")
    git(root,"-c","user.name=smartdish-ci[bot]","-c","user.email=smartdish-ci[bot]@users.noreply.github.com","commit","-m",message)
    pin=git(root,"rev-parse","HEAD");need(pin!=parent,"LOOP_NO_CHANGE")
    need(api("git/ref/heads/"+PRODUCT)["object"]["sha"]==parent,"LOOP_REMOTE_DRIFT")
    git(root,"push","origin","HEAD:refs/heads/"+PRODUCT)
    need(api("git/ref/heads/"+PRODUCT)["object"]["sha"]==pin,"LOOP_PUSH_VERIFY")
    return pin
def prepare(root,event,recipe,used,controller_run):
    original=event["original"];source=original["source_sha"];exact_source(root,source)
    parent=git(root,"rev-parse","HEAD");changed=make_change(root,recipe)
    reg=root/REPORT/"PERF06_SCAN_RECIPE.json";q=js(reg)
    q.update(task="PERF06_GOAL_"+recipe,basis=parent,red_run=original["run_id"],
        red_source=source,red_artifact=original["artifact_id"],red_artifact_digest=original["artifact_digest"],max_ai_calls=0)
    for p in changed:q["functional_git_blob"][str(p.relative_to(root))]=git(root,"hash-object",str(p.relative_to(root)))
    for p,h in q["functional_git_blob"].items():need(git(root,"hash-object",p)==h,"LOOP_RECIPE_BLOB:"+p)
    put(reg,q);changed.append(reg)
    state=root/REPORT/"PERF_AUTO_STATE.json";s=js(state)
    s["task_status"]="PERF06_GOAL_NEXT_CHANGED_CANDIDATE"
    s["goal"]={"goal_id":"PERF06_NATIVE_OFF_ON","controller_run":controller_run,
        "used_recipes":used+[recipe],"last_original":{k:original[k] for k in ("run_id","source_sha","artifact_id","artifact_digest","tar_sha256")},
        "status":"RUNNING","recipe":recipe,"motion_authorization":"NONE","owner_acceptance":"HOLD"}
    put(state,s);changed.append(state)
    report=root/REPORT/f"PERF06_GOAL_{original['run_id']}_{recipe}_EDU_KO.md"
    report.write_text("# PERF06 automatic evidence-directed next cycle\n\n"+json.dumps({"recipe":recipe,"source":source,"evidence":event,"scope":"CI_ONLY_NO_SAFETY_RELAXATION"},ensure_ascii=False,indent=2)+"\n")
    changed.append(report)
    return commit_push(root,changed,"fix(SmartDish): evidence-directed "+recipe+" goal continuation",parent)
def dispatch(pin,rid):
    need(api("git/ref/heads/"+PRODUCT)["object"]["sha"]==pin,"LOOP_DISPATCH_PIN")
    payload=dict(ref=PRODUCT,inputs=dict(controller_run=str(rid),candidate_sha=pin))
    subprocess.run(["gh","api","-X","POST",f"repos/{REPO}/actions/workflows/smartdish-perf06-scan-recipe.yml/dispatches","--input","-"],input=json.dumps(payload),text=True,check=True,timeout=45)
    end=time.monotonic()+180
    while True:
        r=api("actions/runs?head_sha="+pin+"&event=workflow_dispatch&per_page=100")
        matches=[x for x in r["workflow_runs"] if x["head_branch"]==PRODUCT and x["head_sha"]==pin and x["display_title"]=="PERF06 isolated Scan recipe "+str(rid) and x["run_attempt"]==1]
        need(len(matches)<=1,"LOOP_DUPLICATE_RUN")
        if matches:return matches[0]["id"]
        need(time.monotonic()<end,"LOOP_DISPATCH_MISSING");time.sleep(10)
def persist(root,rid,event,used,status,controller_run):
    source=event["decision"]["source_sha"];exact_source(root,source)
    parent=git(root,"rev-parse","HEAD");d=root/REPORT
    state=d/"PERF_AUTO_STATE.json";s=js(state)
    result={"goal_id":"PERF06_NATIVE_OFF_ON","controller_run":controller_run,"product_run":rid,
        "source_sha":source,"result":status,"used_recipes":used,"motion_authorization":"NONE",
        "owner_acceptance":"HOLD","evidence":event}
    s["goal"]=result;s["task_status"]="PERF06_NATIVE_PAIR_PASS" if status=="GOAL_PASS" else "PERF06_GOAL_EVIDENCE_BLOCKED"
    if status=="GOAL_PASS":
        s["completed"]["PERF06_INTEGRATION"]={"source_sha":source,"run_id":rid,"result":"PASS_NATIVE_STRICT_OFF_SYNTHETIC_ON_PAIR","pair":event["decision"]["pair"]}
        s["next_task"]="PERF07_COMPACT"
    put(state,s);p=d/f"PERF06_GOAL_{rid}_RESULT.json";put(p,result)
    report=d/f"PERF06_GOAL_{rid}_EDU_KO.md";report.write_text("# PERF06 goal outcome\n\n"+json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    commit_push(root,[state,p,report],"docs(SmartDish): seal actual PERF06 goal outcome "+status,parent)
    return result
def main(root,out):
    out.mkdir(parents=True,exist_ok=False);rid=int(os.environ["GITHUB_RUN_ID"])
    used=["POSE_ORIGINAL_BRACKET"];current=INITIAL_RUN;source=INITIAL_PIN
    try:
        initial=poll(INITIAL_CONTROLLER,6500)
        need(initial["head_branch"]==CONTROLLER and initial["path"].split("@")[0]==".github/workflows/smartdish-perf-orch-goal.yml","LOOP_INITIAL_CONTROLLER")
        while True:
            folder=out/str(current)
            event=collect(current,source,6500,folder)
            if not event["pair_pass"]:event=meta_archive(event,folder)
            put(folder/"loop_evidence.json",event)
            recipe=choose_recipe(event,used)
            if recipe=="GOAL_PASS" or recipe=="NO_NEW_ADMISSIBLE_REPAIR" or len(used)>=3:
                status="GOAL_PASS" if recipe=="GOAL_PASS" else "NO_NEW_ADMISSIBLE_REPAIR" if recipe=="NO_NEW_ADMISSIBLE_REPAIR" else "BOUNDED_DISTINCT_CANDIDATES_EXHAUSTED"
                result=persist(root,current,event,used,status,rid);put(out/"result.json",result);print(status,current,source);return
            candidate=prepare(root,event,recipe,used,rid)
            put(folder/"candidate.json",dict(result="CHANGED_SOURCE_COMMITTED",recipe=recipe,source_sha=candidate,motion_authorization="NONE"))
            next_run=dispatch(candidate,rid)
            put(folder/"continuation.json",dict(result="NEW_CHANGED_CI_DISPATCHED",recipe=recipe,
                previous_run=current,previous_source=source,product_run=next_run,source_sha=candidate,motion_authorization="NONE"))
            used.append(recipe);current=next_run;source=candidate
            print("GOAL_CONTINUATION",recipe,current,source,flush=True)
    except Exception as exc:
        put(out/"result.json",dict(result="PLATFORM_OR_EVIDENCE_EXECUTION_BLOCKED",controller_run=rid,product_run=current,source_sha=source,error=type(exc).__name__+":"+str(exc),owner_acceptance="HOLD",motion_authorization="NONE"))
        raise
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--product",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();main(a.product,a.out)
