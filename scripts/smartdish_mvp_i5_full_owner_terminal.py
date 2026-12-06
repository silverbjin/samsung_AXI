"""Reconcile actual I5 terminal receipt, no motion, paid AI or product authority."""
import argparse,copy,json,re
from smartdish_mvp_ci_relay import CONTROLLER,PRODUCT,RECEIVER,PLAN,REPO,HEX,HASH,need,sha,head,decode
from smartdish_mvp_level5 import BASE,atomic_report,context,save
from smartdish_qw_copilot_reconcile import remote_bytes
from smartdish_qw_terminal import canonical
from smartdish_mvp_i5_terminal import LEDGER,NEXT
WAIT="WAIT_MVP_I5_FULL_OWNER_TERMINAL_JOIN"
SCOPE="I5_FULL_OWNER_ACTUAL_SERVER_PHASE_ATTRIBUTION"
PREFIX="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/"
def verify(raw,ledger,pin,job):
    e=decode(raw);c=e["closed_claim"];j=e["closed_job"];r=e["review"]
    need(HEX.fullmatch(pin) and re.fullmatch(r"job_[0-9a-f]{12}",job) and j["id"]==job==e["job_id"],"I5_FULL_JOB")
    need(c["purpose"]==SCOPE and e["scope"]==SCOPE and c["run_id"]==e["run_id"]==r["run_id"] and j["release_sha"]==e["source_sha"]==r["source_sha"],"I5_FULL_ID")
    need(e["product_acceptance"] is False and e["physical"]=="HOLD" and e["goal_pass"] is False and e["owner_acceptance"]=="HOLD" and r["product_acceptance"] is False and r["physical"]=="HOLD","I5_FULL_SCOPE")
    need(HASH.fullmatch(e["review_sha256"]) and HASH.fullmatch(r["terminal_sha256"]) and HASH.fullmatch(r["archive_sha256"]),"I5_FULL_HASH")
    i=ledger["integrated_profile"]["i5"]["full_owner_terminal"]
    need(ledger["next"]==dict(status=NEXT,claim=None,job=None) and ledger["owner_acceptance"]=="HOLD" and ledger["goal_pass"] is False and ledger["product_acceptance"] is False and i["review_sha256"]==e["review_sha256"] and i["job_id"]==job and i["next_detail"]==e["next_detail"],"I5_FULL_LEDGER")
    ident=dict(kind="i5_full_owner_terminal",job=job,claim_id=c["id"],run_id=c["run_id"])
    p00=c.get("diagnostic_scope")=="P00_BULLET_NATIVE_PRODUCT_QA"
    p01=p00 and c.get("p01_contact_native") is True
    p02=p01 and "p02_solver_affinity" in c
    p03=p02 and c.get("p03_nav_composition") is True
    p04=p02 and c.get("p04_launch_partition") is True
    p05=p02 and "p05_solver_mask" in c
    step2="physics_step_ns" in c
    split="bridge_partition" in c
    if split:need(step2 and c["bridge_partition"]=="CONTACT_ONLY_SEPARATE_BRIDGE_V1","BRIDGE_SPLIT_SCOPE")
    if step2:need(p02 and not p03 and not p04 and not p05 and type(c["physics_step_ns"]) is int and c["physics_step_ns"]==2000000,"STEP2MS_SCOPE")
    if p01 and r["review"]=="PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN":
        need(set(r["phases"])=={"TO_TABLE","TO_RETURN","TO_HOME"} and r["detector"]["detector"]=="bullet" and r["terminal"]["exit_code"]==0 and r["first_error"] is None,"P01_PHASE")
        need(r["metric"]["result"] in ("RTF80_METRIC_PASS","RTF80_TARGET_NOT_MET") and all(v is True for v in r["dds_cross"]["checks"].values()) and r["strict_physics"]["strict_result"]["pass"] is True,"P01_QA")
        q=r["contact_projection"]["receipt"]
        need(q["complete"] is True and q["projection_kind"]==2 and q["failed"]==0 and q["decoded"]==q["attempted"]>0 and r["contact_projection"]["rows"]>0 and type(r["effective_qos_verified"]) is bool,"P01_CONTACT")
        expected="I5_P01_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P01_CONTACT_NATIVE_COMPARISON_REVIEW"
        if p02:
            z=r["solver_affinity"];need(c["p02_solver_affinity"]==[12,13] and z["topology"]["pair"]==([12,13,14,15] if p05 else [12,13]) and (not p05 or c["p05_solver_mask"]==[12,13,14,15]) and z["rows"]>0 and all(x in z["topology"]["pair"] for x in z["observed_cpus"]) and all(x>0 for x in z["active_window_samples"].values()),"P02_AFFINITY")
            expected="I5_P02_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P02_SOLVER_AFFINITY_COMPARISON_REVIEW"
        if p03:
            n=r["nav_composition"];need(n["config"]["use_composition"] is True and n["config"]["intra_process_override"] is False and n["container_pid"]>0 and all(x>0 for x in n["active_window_samples"].values()),"P03_CONTAINER")
            expected="I5_P03_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P03_NAV_COMPOSITION_COMPARISON_REVIEW"
        if p04:
            z=r["launch_partition"];need(not p03 and z["config"]["excluded"]==[12,13] and z["config"]["host_wide_reservation"] is False and z["expected_child_mask"]==[x for x in range(16) if x not in (12,13)] and all(all(v>0 for v in w.values()) for w in z["active_window_samples"].values()),"P04_PARTITION")
            expected="I5_P04_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P04_LAUNCH_PARTITION_COMPARISON_REVIEW"
        if p05:
            need(not p03 and not p04 and r["scope"]=="P05_SOLVER_MASK_DIAGNOSTIC","P05_SCOPE")
            expected="I5_P05_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P05_SOLVER_MASK_COMPARISON_REVIEW"
        if step2:
            z=r["step2ms_evidence"];need(r["scope"]=="STEP2MS_P02_PHYSICS_DIAGNOSTIC" and z["expected_step_ns"]==2000000 and z["source_sha"]==r["source_sha"] and z["run_id"]==r["run_id"] and z["product_acceptance"] is False and set(z["native_samples"])=={"TO_TABLE","TO_RETURN","TO_HOME","ALL_ACTIVE"} and all(type(n) is int and n>=80 for n in z["native_samples"].values()),"STEP2MS_EVIDENCE")
            if split:
                b=z["bridge_partition"];need(b["scope"]==c["bridge_partition"] and b["source_sha"]==r["source_sha"] and b["run_id"]==r["run_id"] and b["checked_topics"]==46 and b["core_topics"]==18 and b["contact_topics"]==28 and b["product_acceptance"] is False and len(set(b["process_ids"]))==2 and HASH.fullmatch(b["manifest_sha256"]) and HASH.fullmatch(b["graph_sha256"]),"BRIDGE_SPLIT_EVIDENCE")
            expected="I5_STEP2MS_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_STEP2MS_COMPARISON_REVIEW"
        need(e["next_detail"]==expected,"P01_NEXT")
        nxt=dict(classification="P01_CONTACT_NATIVE_DIAGNOSTIC_REVIEW",native_active_aggregate=r["native_active_aggregate"],metric=r["metric"],effective_qos_verified=r["effective_qos_verified"],contact_projection=r["contact_projection"])
        if p02:nxt.update(classification="P02_SOLVER_AFFINITY_DIAGNOSTIC_REVIEW",solver_affinity=r["solver_affinity"])
        if p03:nxt.update(classification="P03_NAV_COMPOSITION_DIAGNOSTIC_REVIEW",nav_composition=r["nav_composition"])
        if p04:nxt.update(classification="P04_LAUNCH_PARTITION_DIAGNOSTIC_REVIEW",launch_partition=r["launch_partition"])
        if p05:nxt.update(classification="P05_SOLVER_MASK_DIAGNOSTIC_REVIEW",solver_affinity=r["solver_affinity"])
        if step2:nxt.update(classification="STEP2MS_DIAGNOSTIC_REVIEW",step2ms_evidence=r["step2ms_evidence"])
    elif p00 and not p01 and r["review"]=="PASS_P00_NATIVE_PRODUCT_QA_JOIN":
        need(set(r["phases"])=={"TO_TABLE","TO_RETURN","TO_HOME"} and r["detector"]["detector"]=="bullet" and r["terminal"]["exit_code"]==0 and r["first_error"] is None,"P00_PHASE")
        need(r["metric"]["result"] in ("RTF80_METRIC_PASS","RTF80_TARGET_NOT_MET") and all(v is True for v in r["dds_cross"]["checks"].values()) and r["strict_physics"]["strict_result"]["pass"] is True,"P00_QA")
        expected="I5_P00_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P00_NEXT_OPTIMIZATION_SELECTION"
        need(e["next_detail"]==expected,"P00_NEXT")
        nxt=dict(classification="P00_NATIVE_PRODUCT_QA_REVIEW",native_active_aggregate=r["native_active_aggregate"],metric=r["metric"],detector=r["detector"])
    elif r["review"]=="PASS_DIAGNOSTIC_PHASE_JOIN" and not p00:
        need(set(r["phases"])=={"TO_TABLE","TO_RETURN","TO_HOME"} and all("main_cpu_us" in x for x in r["phases"].values()),"I5_FULL_PHASE")
        t=r["phases"]["TO_RETURN"]
        nxt=dict(classification="SELECT_SAFE_OPTIMIZATION_FROM_FULL_OWNER_PHASE_COST",return_main_cpu_us=t["main_cpu_us"],return_physics_cpu_us=t["physics_cpu_us"],return_outside_physics_cpu_us=t["main_outside_physics_cpu_us"],return_scheduler_wait_us=t["scheduler"]["wait_ns"],return_raw_rtf=t["raw_rtf"])
    else:
        need(r["review"].startswith("HOLD"),"I5_FULL_RESULT")
        nxt=dict(classification="REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",first_error=r.get("first_error"),review_error=r.get("review_error"))
    if p00 and r["review"].startswith("HOLD"):
        need(e["next_detail"]==("I5_STEP2MS_TERMINAL_RED_REVIEW" if step2 else "I5_P05_TERMINAL_RED_REVIEW" if p05 else "I5_P04_TERMINAL_RED_REVIEW" if p04 else "I5_P03_TERMINAL_RED_REVIEW" if p03 else ("I5_P02_TERMINAL_RED_REVIEW" if p02 else ("I5_P01_TERMINAL_RED_REVIEW" if p01 else "I5_P00_TERMINAL_RED_REVIEW"))),"P00_RED_NEXT")
    if not p00 and c["probe_scope"].get("collision_detector")=="bullet":
        comp=r.get("bullet_comparison",{})
        need(e["next_detail"] in ("I5_BULLET_FULL_OWNER_COMPARISON_REVIEW","I5_BULLET_FULL_OWNER_TERMINAL_RED_SCOPE_REVIEW"),"BULLET_NEXT")
        nxt["classification"]="REVIEW_BULLET_COMPARISON_WITH_EXISTING_ODE_REFERENCE" if r["review"]=="PASS_DIAGNOSTIC_PHASE_JOIN" else "REVIEW_BULLET_ACTUAL_RED"
        nxt["bullet_decision"]=comp.get("decision","HOLD_TERMINAL")
        if "delta_all_active_pp" in comp:
            nxt.update(ode_all_active_native_rtf=comp["ode_all_active_native_rtf"],bullet_all_active_native_rtf=comp["bullet_all_active_native_rtf"],delta_all_active_pp=comp["delta_all_active_pp"],all_routes_matched=comp["all_routes_matched"])
    if split:nxt["bridge_partition"]=c["bridge_partition"]
    nxt.update(next_detail=e["next_detail"],local_dispatch=False,product_acceptance=False,physical="HOLD",ai_calls=0)
    return dict(event_id=sha(canonical(ident)),**ident,product_commit=pin,source_sha=e["source_sha"],review_sha256=e["review_sha256"],evidence_sha256=sha(raw),review=r["review"],next=NEXT,next_preparation=nxt,dispatch_authorized=False,product_acceptance=False)
def transition(plan,event):
    need(plan["repository"]==REPO and plan["branch"]==CONTROLLER and plan["activation"] is False,"I5_FULL_CONTROLLER")
    p=copy.deepcopy(plan);m=p["mvp_runtime_lightweight"];journal=m.setdefault("i5_full_owner_journal",{});key=event["event_id"]
    if key in journal:
        need(journal[key]==event,"I5_FULL_CONFLICT");return plan,"DUPLICATE_NOOP"
    active=m["i5_full_owner_direct_job"]
    # Older dispatchers recorded RUNNING rather than WAIT_TERMINAL_JOIN.
    # Recover only a sealed, exact terminal event; never grant dispatch authority.
    legacy=active.get("status")=="RUNNING"
    if legacy:
        need(active.get("closed") is False and active.get("dispatch_authorized") is False and active.get("product_acceptance") is False and event.get("kind")=="i5_full_owner_terminal" and event.get("dispatch_authorized") is False and event.get("product_acceptance") is False and all(isinstance(event.get(k),str) and HASH.fullmatch(event[k]) for k in ("review_sha256","evidence_sha256")) and HEX.fullmatch(event.get("product_commit","")),"I5_FULL_LEGACY_RECEIPT")
    need(m["next"]==WAIT and m["active_local_diagnostic"] is None and m["activation"] is False and m["dispatch_authorized"] is False and m["repair_authorized"] is False and (active["status"]=="WAIT_TERMINAL_JOIN" or legacy) and active["job_id"]==event["job"] and active["claim_id"]==event["claim_id"] and active["run_id"]==event["run_id"] and active["source_sha"]==event["source_sha"],"I5_FULL_ACTIVE")
    journal[key]=event;m["i5_full_owner_direct_job"]=dict(active,status="CLOSED_DIAGNOSTIC_TERMINAL",closed=True,review_sha256=event["review_sha256"],product_commit=event["product_commit"]);m["next"]=NEXT;m["i5_next_detail"]=event["next_preparation"]["next_detail"];m["i5_full_owner_phase_preparation"]=event["next_preparation"]
    return p,"I5_FULL_OWNER_TERMINAL_CLOSED_NEXT_PREPARED"
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--proof",required=True);ap.add_argument("--job",required=True);a=ap.parse_args()
    pin,run,_=context((RECEIVER,),("workflow_dispatch",))
    need(head(PRODUCT)==a.proof,"I5_FULL_PROOF_PIN")
    ledger=decode(remote_bytes(LEDGER,a.proof));path=ledger["integrated_profile"]["i5"]["full_owner_terminal"]["evidence"]
    need(re.fullmatch(re.escape(PREFIX)+r"i5_full_owner_[0-9]{8}T[0-9]{6}Z-[0-9]+\.json",path),"I5_FULL_PATH")
    event=verify(remote_bytes(path,a.proof),ledger,a.proof,a.job)
    old=remote_bytes(PLAN,pin);p,state=transition(decode(old),event);parent=pin
    if state!="DUPLICATE_NOOP":
        parent=atomic_report(pin,old,p,BASE+"MVP_LEVEL5_I5_FULL_OWNER_"+event["event_id"][:16]+"_EDU_KO.md","# I5 full Owner terminal\n\n"+json.dumps(event,ensure_ascii=False,indent=2)+"\n")
    save("mvp-i5-full-owner-ack.json",dict(state=state,event=event,controller_commit=parent,run=run))
if __name__=="__main__":main()
