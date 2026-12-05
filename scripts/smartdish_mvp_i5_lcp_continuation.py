"""Bounded Level5 terminal -> durable mirror -> automatic read-only server budget.
No product writes, motion, AI calls, or new local dispatch."""
import argparse,copy,json,math,os,re
from pathlib import Path
from smartdish_mvp_ci_relay import CONTROLLER,PRODUCT,RECEIVER,PLAN,REPO,HEX,HASH,need,sha,read,head,decode,identity,number
from smartdish_mvp_level5 import BASE,atomic_report,context,scope,save
from smartdish_qw_copilot_reconcile import remote_bytes
from smartdish_qw_terminal import canonical
from smartdish_mvp_i5_terminal import LEDGER,NEXT
PREFIX="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/"
LCP=PREFIX+"i5_dart_lcp_group.json"
CHILD=PREFIX+"i5_dart_child_phase.json"
ARCH=PREFIX+"i5_i2_i3_archive_bottleneck.json"
PHASE=PREFIX+"i5_payload_transition.json"
REG=".github/smartdish/qw_copilot/mvp_i5_lcp_registry.json"
DETAIL="LCP_ASSEMBLY_IMPULSE_ATTRIBUTION_AND_FULL_SERVER_BUDGET"
def validate(raw,child_raw,ledger,commit,job):
    e=decode(raw);c=decode(child_raw);r=e["receipt"];v=e["review"];i=ledger["integrated_profile"]["i5"]
    need(HEX.fullmatch(commit) and e["review_job"]==job and re.fullmatch(r"script_job_[0-9a-f]{32}",job),"LCP_ID")
    need(ledger["branch"]==PRODUCT and ledger["owner_acceptance"]=="HOLD" and ledger["product_acceptance"] is False and ledger["goal_pass"] is False and ledger["next"]==dict(status=NEXT,claim=None,job=None),"LCP_LEDGER")
    for a,k in ((e,"lcp_group_attribution"),(c,"child_phase_attribution")):
        need(a["physical"]=="HOLD" and a["formal_baab"]=="HOLD_INCOMPLETE" and a["product_acceptance"] is False and a["owner_acceptance"]=="HOLD" and a["goal_pass"] is False and HASH.fullmatch(a["review_sha256"]) and i[k]["review_sha256"]==a["review_sha256"] and i[k]["source_sha"]==a["source_sha"] and a["receipt"]["source_sha"]==a["source_sha"],"LCP_EVIDENCE_SCOPE")
    need(r["original_archive"]==c["receipt"]["original_archive"] and r["normalized_scene_sha256"]==c["receipt"]["normalized_scene_sha256"] and r["dart_sha256"]==c["receipt"]["dart_sha256"],"LCP_INPUT_DRIFT")
    need(v["independent_review"]=="PASS_TRACE_LCP_DIMENSION_AND_RESULT" and c["review"]["independent_review"]=="PASS_TRACE_AND_HOLD_REPRODUCED","LCP_INDEPENDENT_REVIEW")
    arms={a["arm"]:a for a in r["arms"]}
    need(set(arms)=={"A_empty","B_loaded"} and len(c["receipt"]["arms"])==4,"LCP_ARMS")
    for name,a in arms.items():
        g=a["group_lcp_means"];iv=v["arms"][name]
        need(a["rows"]==2000 and a["settled_rows"]==1000 and a["group_lcp_totals"]==dict(groups=1000,dantzig_calls=1000,dantzig_fail=0,pgs_calls=0,pgs_fail=0) and a["physical"]==iv["physical"] and iv["trace_sha256"] in a["trace_sha256"].values(),"LCP_RAW_BIND")
        need(all(math.isclose(g[k],iv["means"][k],abs_tol=1e-8) for k in ("groups","constraints","dim_sum","group_cpu_ns","dantzig_cpu_ns","pgs_cpu_ns")),"LCP_RAW_MEANS")
    need(arms["A_empty"]["physical"]=="PASS_DIAGNOSTIC_ONLY" and arms["B_loaded"]["physical"]=="HOLD_DIRECT_SUPPORT","LCP_PHYSICAL")
    a,b=[arms[k]["group_lcp_means"] for k in ("A_empty","B_loaded")]
    group=b["group_cpu_ns"]-a["group_cpu_ns"];lcp=b["dantzig_cpu_ns"]-a["dantzig_cpu_ns"]
    need(0<lcp<group and math.isclose(group,i["lcp_group_attribution"]["group_cpu_delta_us"],abs_tol=1e-6),"LCP_DELTA")
    ident=dict(kind="i5_lcp_group_screen",review_job=job,original_run=r["original_run"])
    return dict(event_id=sha(canonical(ident)),**ident,product_commit=commit,receipt_sha256=sha(raw),child_receipt_sha256=sha(child_raw),independent_review_sha256=e["review_sha256"],child_review_sha256=c["review_sha256"],physical="HOLD",next=NEXT,next_detail=DETAIL,group_delta_us=group,lcp_delta_us=lcp,group_other_delta_us=group-lcp,empty_dim=a["dim_sum"],loaded_dim=b["dim_sum"],dispatch_authorized=False,product_acceptance=False)
def transition(plan,event):
    need(plan["repository"]==REPO and plan["branch"]==CONTROLLER and plan["activation"] is False,"LCP_CONTROLLER")
    p=copy.deepcopy(plan);m=p["mvp_runtime_lightweight"];j=m.setdefault("i5_lcp_journal",{})
    need(m["activation"] is False and m["repair_authorized"] is False and m["dispatch_authorized"] is False and m["active_local_diagnostic"] is None,"LCP_ACTIVE")
    key=event["event_id"]
    if key in j:
        need(j[key]==event,"LCP_CONFLICT");return plan,"DUPLICATE_NOOP"
    need(m["next"]==NEXT and event["physical"]=="HOLD" and not event["dispatch_authorized"] and not event["product_acceptance"],"LCP_SCOPE")
    j[key]=event;m["i5_lcp_group_attribution"]=event
    return p,"I5_LCP_MIRRORED"
def budget(event,arc,phase):
    c=arc["candidate"];legs=c["legs"];ret=legs["TO_RETURN"]
    need(c["run_id"]==event["original_run"]==phase["run_id"] and c["archive"]["tar_sha256"]==phase["archive_sha256"],"BUDGET_ARCHIVE")
    sim=sum(x["sim_s"] for x in legs.values());wall=sum(x["real_s"] for x in legs.values())
    cap=sim/.8;nonreturn=legs["TO_TABLE"]["real_s"]+legs["TO_HOME"]["real_s"]
    need(cap>nonreturn,"BUDGET_NONRETURN")
    remaining=cap-nonreturn
    ret_ms=ret["wall_ms_per_step"];cpu=ret["server_main_cpu_ms_per_step"]
    # This is a deliberately optimistic counterfactual, not causal transfer from headless.
    lcp_saving=event["lcp_delta_us"]/1000
    group_saving=event["group_delta_us"]/1000
    whole=phase["route"]["TO_RETURN"]["dds_recorder_received"]
    contacts={k:v for k,v in whole.items() if k.startswith("/smartdish/a04/contact/")}
    need(len(contacts)>=2,"BUDGET_CONTACT")
    bytes_per_step=sum(v["cdr_bytes"] for v in contacts.values())/ret["steps"]
    return dict(scope="BOUND_READ_ONLY_ARCHIVE_BUDGET_NOT_PRODUCT_FORECAST",event_id=event["event_id"],original_run=c["run_id"],current_all_active=c["all_active"],matched_legs_sim_s=sim,matched_legs_real_s=wall,target_matched_legs_wall_s=cap,nonreturn_real_s=nonreturn,return_wall_budget_if_other_legs_unchanged_s=remaining,return_required_rtf_if_other_legs_unchanged=ret["sim_s"]/remaining,return_wall_ms_per_step=ret_ms,return_server_main_cpu_ms_per_step=cpu,target_wall_ms_per_step=1.25,optimistic_return_rtf_if_lcp_increment_removed=1/(ret_ms-lcp_saving),optimistic_return_rtf_if_group_increment_removed=1/(ret_ms-group_saving),contacts=contacts,observed_contact_cdr_bytes_per_step_lower_bound=bytes_per_step,classification="MULTIPLE_LEGS_AND_SERVER_NON_LCP_COST_REQUIRED",next_detail="MEASURE_MATRIX_ASSEMBLY_IMPULSE_AND_GAZEBO_CONTACT_SERIALIZATION",dispatch_authorized=False,product_acceptance=False,physical="HOLD",ai_calls=0)
def seal(plan,event,result):
    p=copy.deepcopy(plan);m=p["mvp_runtime_lightweight"];key=event["event_id"]
    need(m["i5_lcp_journal"][key]==event and result["event_id"]==key,"NEXT_BINDING")
    j=m.setdefault("i5_lcp_next_journal",{})
    if key in j:
        need(j[key]==result,"NEXT_CONFLICT");return plan,"DUPLICATE_NOOP"
    j[key]=result;m["i5_lcp_server_budget"]=result
    return p,"I5_BUDGET_AUTO_EXECUTED"
def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=["receive","next"]);ap.add_argument("--proof");ap.add_argument("--review-job");a=ap.parse_args()
    if a.mode=="receive":
        pin,run,_=context((RECEIVER,),("workflow_dispatch",))
        need(decode(remote_bytes(REG,pin))==dict(events=["i5_lcp_group_screen"],controller_write=True,product_write=False,local_dispatch=False,ai=False),"LCP_REGISTRY")
        need(head(PRODUCT)==a.proof,"LCP_PRODUCT_PIN")
        event=validate(remote_bytes(LCP,a.proof),remote_bytes(CHILD,a.proof),decode(remote_bytes(LEDGER,a.proof)),a.proof,a.review_job)
        old=remote_bytes(PLAN,pin);p,state=transition(decode(old),event);parent=pin
        if state!="DUPLICATE_NOOP":
            parent=atomic_report(pin,old,p,BASE+"MVP_LEVEL5_I5_LCP_"+event["event_id"][:16]+"_EDU_KO.md","# I5 LCP terminal JOIN\n\n"+json.dumps(event,ensure_ascii=False,indent=2)+"\n")
        save("mvp-i5-lcp-ack.json",dict(state=state,event=event,controller_commit=parent,run=run))
    else:
        pin=os.environ["GITHUB_SHA"];run=number(os.environ["GITHUB_RUN_ID"])
        need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF_NAME"]==CONTROLLER and os.environ["GITHUB_RUN_ATTEMPT"]=="1","NEXT_CONTEXT")
        identity(read(f"actions/runs/{run}"),run,pin,CONTROLLER,RECEIVER,"workflow_dispatch");scope(pin)
        ack=decode(Path("mvp-i5-lcp-ack.json").read_bytes());e=ack["event"];parent=ack["controller_commit"]
        need(ack["run"]==run and head(CONTROLLER)==parent and head(PRODUCT)==e["product_commit"],"NEXT_HEAD")
        old=remote_bytes(PLAN,parent);p=decode(old)
        result=budget(e,decode(remote_bytes(ARCH,e["product_commit"])),decode(remote_bytes(PHASE,e["product_commit"])))
        updated,state=seal(p,e,result);final=parent
        if state!="DUPLICATE_NOOP":
            final=atomic_report(parent,old,updated,BASE+"MVP_LEVEL5_I5_BUDGET_"+e["event_id"][:16]+"_EDU_KO.md","# I5 자동 후속 비용 분석\n\n"+json.dumps(result,ensure_ascii=False,indent=2)+"\n")
        save("mvp-i5-lcp-next.json",dict(state=state,run=run,controller_commit=final,result=result))
if __name__=="__main__":main()
