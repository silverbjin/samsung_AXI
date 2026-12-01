"""Trusted event/gate verification; no model, no motion."""
import hashlib,json
from pathlib import Path
BRANCH="feat/smartdish-e-observation-performance"
WORKFLOWS={".github/workflows/smartdish-e-perf04-native-off-l2.yml":"perf04-native-l2-off-qa-", ".github/workflows/smartdish-e-perf03-off-l2.yml":"perf03-l2-off-qa-"}
PRIOR_RUN="46586870008"
PRIOR_SHA="260dacf86495e5ce4f888e145f0a23bd9529cc0f"
PRIOR_QA="sha256:7f94027969bef981da11c4a21ea16e8aabc94acffaac9f1d2825742e6acad095"
def need(ok,reason):
    if not ok:raise ValueError(reason)
def classify(run,jobs,*,event_run,event_sha,current_run,current_sha):
    need(run["head_branch"]==BRANCH and run["head_sha"]==event_sha and str(run["id"])==event_run and run["event"]=="push","EVENT_ID")
    path=run["path"].split("@")[0];need(path in WORKFLOWS,"EVENT_WORKFLOW")
    if event_run!=current_run:
        need((event_run,event_sha)==(PRIOR_RUN,PRIOR_SHA) and run["status"]=="completed" and run["conclusion"]=="success","HISTORICAL_SCOPE")
    else:need(event_sha==current_sha,"CURRENT_SOURCE")
    required=("apt-policy","actual-off","independent-qa")
    rows={k:[j for j in jobs if j["name"]==k] for k in required}
    need(all(len(v)==1 and v[0]["status"]=="completed" for v in rows.values()),"TERMINAL_JOBS")
    conclusions={k:v[0]["conclusion"] for k,v in rows.items()}
    if all(v=="success" for v in conclusions.values()):route="PROFILE"
    elif "failure" in conclusions.values() and all(v in ("success","failure","skipped") for v in conclusions.values()):route="DIAGNOSE"
    else:route="HOLD"
    return dict(event_run=event_run,event_sha=event_sha,route=route,jobs=conclusions,qa_name=WORKFLOWS[path]+event_run)
def check_green(root,receipt):
    root=Path(root);g=json.loads((root/"mode_gate.json").read_text())
    need(g["gate"]=="G03_OFF_PASS" and g["mode"]=="OFF" and g["source_sha"]==receipt["event_sha"] and str(g["run_id"])==receipt["event_run"],"QA_GATE")
    expected={"e_independent_qa.json":("verdict","E_INDEPENDENT_CI_PRODUCT_AI_OFF_PHYSICAL_QA_PASS"),"arch_shadow_review.json":("result","OBSERVATION_INTEGRITY_PASS"),"arch_safety_live_review.json":("result","NOMINAL_SHADOW_COMPARISON_PASS")}
    need(set(g["qa_sha256"])==set(expected),"QA_FILE_SET")
    for name,(key,value) in expected.items():
        raw=(root/name).read_bytes();q=json.loads(raw)
        need(hashlib.sha256(raw).hexdigest()==g["qa_sha256"][name] and q[key]==value and q["source_sha"]==receipt["event_sha"] and str(q["run_id"])==receipt["event_run"],"QA_INTEGRITY:"+name)
        a=q["archive"] if name=="e_independent_qa.json" else q
        need(a["tar_sha256"]==g["tar_sha256"] and a["internal_files"]==g["internal_files"],"QA_ARCHIVE:"+name)
    return dict(receipt,tar_sha256=g["tar_sha256"],internal_files=g["internal_files"],gate=g["gate"],profile_scope="CONTRACT_ONLY_NOT_RUNTIME")

def next_route(root,receipt):
    """Never repeat a completed immutable task or infer runtime admission."""
    root=Path(root);p=root/"docs/reports/smartdish/e/performance/PERF_AUTO_STATE.json"
    if receipt["route"]!="PROFILE" or not p.exists():return receipt
    state=json.loads(p.read_text())
    need(state["schema_version"]==1 and state["branch"]==BRANCH and state["source"]=="silverbjin/samsung_AXI" and state["motion_authorization"]=="NONE","AUTO_STATE_SCOPE")
    complete=state["completed"].get("PERF05_PROFILE_CONTRACT")
    if complete:
        need(complete["result"]=="PASS_L0_CONTRACT_ONLY" and hashlib.sha256((root/"scripts/smartdish_e_perf_profile.py").read_bytes()).hexdigest()==complete["blob_sha256"],"AUTO_COMPLETED_BLOB_DRIFT")
        need(state["next_task"] in ("PERF05_RUNTIME_MANIFEST","PERF06_INTEGRATION","PERF07_COMPACT","PERF08_OWNER"),"AUTO_TASK_UNKNOWN")
        return dict(receipt,route="NEXT_TASK_HOLD",next_task=state["next_task"],reason="TRUSTED_TASK_SCOPE_AND_TEST_RECIPE_REQUIRED")
    return receipt
