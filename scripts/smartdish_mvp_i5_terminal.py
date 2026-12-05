"""Level5 I5 scope-limited terminal reconciliation; no motion, AI or dispatch."""
import argparse,copy,json,math,re
from smartdish_mvp_ci_relay import CONTROLLER,PRODUCT,RECEIVER,PLAN,REPO,HEX,HASH,need,sha,read,head,decode
from smartdish_mvp_level5 import BASE,atomic_report,context,save
from smartdish_qw_copilot_reconcile import remote_bytes
from smartdish_qw_terminal import canonical
LEDGER="docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
EVIDENCE="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_dart_phase_attribution.json"
REG=".github/smartdish/qw_copilot/mvp_i5_diagnostic_registry.json"
NEXT="READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION"
SCOPE="ARCHIVE_GEOMETRY_SCREEN_ONLY_PHYSICAL_HOLD"
DETAIL="SOLVER_CHILD_PHASE_ATTRIBUTION_WITH_SUPPORT_AND_OVERHEAD_REVIEW"
def prove(raw,ledger,commit,job):
    e=decode(raw);g=e["geometry"];p=ledger["integrated_profile"]["i5"]["dart_phase_attribution"]
    need(HEX.fullmatch(commit) and re.fullmatch(r"script_job_[0-9a-f]{32}",job) and g["independent_review_job"]==job,"I5_IDENTITY")
    need(e["scope"]==SCOPE and e["product_acceptance"] is False and e["goal_pass"] is False and e["owner_acceptance"]=="HOLD" and e["automatic_terminal_join"] is False and e["execution_origin"]=="CHAT_TOOL_SENTINELX_ISOLATED_DIAGNOSTIC_DIRECT_JOIN" and g["new_gui_motion"] is False,"I5_SCOPE")
    need(ledger["branch"]==PRODUCT and ledger["product_acceptance"] is False and ledger["goal_pass"] is False and ledger["owner_acceptance"]=="HOLD" and ledger["next"]==dict(status=NEXT,claim=None,job=None),"I5_PRODUCT_STATE")
    need(p["scope"]==SCOPE and p["evidence"]==EVIDENCE and p["raw_review_sha256"]==g["independent_review_sha256"] and p["next_detail"]==DETAIL and p["formal_baab"]==g["formal_baab"]=="HOLD_INCOMPLETE","I5_LEDGER_PROOF")
    need(g["B1_loaded"]["gate"]=="HOLD" and g["B1_loaded"]["support_counts"]==[1000,0,0] and g["A1_empty"]["gate"]=="PASS_DIAGNOSTIC_ONLY" and g["A1_empty"]["support_counts"]==[0,0,0] and g["same_scene_except_payload_and_output"] is True,"I5_PHYSICAL_HOLD")
    for arm in ("A1_empty","B1_loaded"):
        a=g[arm];need(a["rows"]==2000 and a["settled"]==1000 and HEX.fullmatch(a["source_sha"]) and re.fullmatch(r"script_job_[0-9a-f]{32}",a["job"]),"I5_ARM")
        for k in ("trace_sha256","ecm_ticks_sha256","ecm_pairs_sha256","terminal_sha256","scene_sha256","launch_sha256"):need(HASH.fullmatch(a[k]),"I5_HASH")
        need(all(type(a[k]) in (int,float) and math.isfinite(a[k]) and a[k]>0 for k in ("world_cpu_us","solver_cpu_us")) and a["solver_cpu_us"]<=a["world_cpu_us"],"I5_TIME")
    w=g["B1_loaded"]["world_cpu_us"]-g["A1_empty"]["world_cpu_us"];s=g["B1_loaded"]["solver_cpu_us"]-g["A1_empty"]["solver_cpu_us"]
    need(w>0 and s>0 and abs(w-g["world_delta_us"])<1e-6 and abs(s-g["solver_delta_us"])<1e-6 and abs(s/w-g["solver_share_of_world_delta"])<1e-9,"I5_COST")
    need(HASH.fullmatch(g["independent_review_sha256"]) and HASH.fullmatch(e["original"]["archive_sha256"]),"I5_REVIEW_HASH")
    ident=dict(kind="i5_archive_geometry_screen",review_job=job,original_run=e["original"]["run"])
    return dict(event_id=sha(canonical(ident)),**ident,product_commit=commit,receipt_sha256=sha(raw),independent_review_sha256=g["independent_review_sha256"],physical="HOLD",next=NEXT,next_detail=DETAIL,world_cpu_delta_us=w,solver_cpu_delta_us=s,dispatch_authorized=False,product_acceptance=False)
def transition(plan,event,product_ledger):
    need(plan["repository"]==REPO and plan["branch"]==CONTROLLER and plan["activation"] is False,"I5_CONTROLLER")
    new=copy.deepcopy(plan);m=new["mvp_runtime_lightweight"];j=m.setdefault("i5_diagnostic_journal",{});key=event["event_id"]
    need(event["dispatch_authorized"] is False and event["product_acceptance"] is False and event["physical"]=="HOLD","I5_NO_AUTHORITY")
    if key in j:
        need(j[key]==event,"I5_EVENT_CONFLICT")
        return plan,"DUPLICATE_NOOP"
    need(m["activation"] is False and m["dispatch_authorized"] is False and m["repair_authorized"] is False and m["active_local_diagnostic"] is None and m["next"]==NEXT,"I5_STALE_CONTROLLER")
    need(product_ledger["next"]==dict(status=NEXT,claim=None,job=None) and product_ledger["integrated_profile"]["i5"]["dart_phase_attribution"]["raw_review_sha256"]==event["independent_review_sha256"],"I5_STALE_PRODUCT")
    j[key]=event;m["i5_dart_phase_attribution"]=event
    return new,"I5_DIRECT_REVIEW_MIRRORED"
def main():
    p=argparse.ArgumentParser();p.add_argument("--proof",required=True);p.add_argument("--review-job",required=True);a=p.parse_args()
    pin,run,_=context((RECEIVER,),("workflow_dispatch",))
    need(decode(remote_bytes(REG,pin))==dict(scope=SCOPE,product_branch=PRODUCT,product_ledger=LEDGER,evidence=EVIDENCE,controller_ledger_write=True,product_write=False,local_dispatch=False,ai=False,product_acceptance=False),"I5_REGISTRY")
    need(HEX.fullmatch(a.proof),"I5_PROOF")
    product=head(PRODUCT)
    if product!=a.proof:
        comp=read("compare/"+a.proof+"..."+product)
        need(comp["merge_base_commit"]["sha"]==a.proof and comp["behind_by"]==0,"I5_ANCESTRY")
    proof=prove(remote_bytes(EVIDENCE,a.proof),decode(remote_bytes(LEDGER,a.proof)),a.proof,a.review_job)
    old=remote_bytes(PLAN,pin)
    updated,state=transition(decode(old),proof,decode(remote_bytes(LEDGER,product)))
    controller=pin
    if state!="DUPLICATE_NOOP":
        need(head(PRODUCT)==product,"I5_PRODUCT_DRIFT")
        name=BASE+"MVP_LEVEL5_I5_"+proof["event_id"][:16]+"_EDU_KO.md"
        body="# I5 Level 5 진단 증거 JOIN\n\n독립 검수된 범위 한정 진단 원본의 해시와 HOLD를 동기화합니다. 제품·모션·AI 권한은 부여하지 않습니다.\n\n"+json.dumps(proof,ensure_ascii=False,indent=2)+"\n"
        controller=atomic_report(pin,old,updated,name,body)
    save("mvp-i5-diagnostic.json",dict(state=state,event_id=proof["event_id"],controller_commit=controller,product_commit=a.proof,next=NEXT,next_detail=DETAIL,dispatch_authorized=False,product_acceptance=False))
if __name__=="__main__":main()
