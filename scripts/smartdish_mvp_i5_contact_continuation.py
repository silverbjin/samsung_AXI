"""Level5 I5 contact + assembly terminal reconciliation and bounded next preparation.
Recovery test exits only after durable controller commit, before ACK. No local/product/AI authority."""
import argparse,copy,json,math,os,re
from pathlib import Path
from smartdish_mvp_ci_relay import CONTROLLER,PRODUCT,RECEIVER,PLAN,REPO,HEX,HASH,need,sha,read,head,decode,identity,number
from smartdish_mvp_level5 import BASE,atomic_report,context,scope,save
from smartdish_qw_copilot_reconcile import remote_bytes
from smartdish_qw_terminal import canonical
from smartdish_mvp_i5_terminal import LEDGER,NEXT
PREFIX="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/"
CONTACT=PREFIX+"i5_contact_subscriber.json"
ASSEMBLY=PREFIX+"i5_lcp_assembly.json"
ARCH=PREFIX+"i5_i2_i3_archive_bottleneck.json"
SYSTEM=PREFIX+"i5_gz_system_boundary.json"
DETAIL="GUI_STATIONARY_FULL_SERVER_RESIDUAL_AND_SAFE_OPTIMIZATION_ADMISSION"
REG=".github/smartdish/qw_copilot/mvp_i5_contact_registry.json"
FILES=("scripts/smartdish_mvp_i3_live_no_goal.py","scripts/smartdish_qw_to_return_p3_runtime.py","scripts/smartdish_e_product_owner_once.sh","src/restaurant_bringup/launch/world.launch.py","scripts/smartdish_mvp_i5_gz_system_boundary.py")
def validate(cr,ar,ledger,commit,job):
    c,a=decode(cr),decode(ar);i=ledger["integrated_profile"]["i5"]
    need(HEX.fullmatch(commit) and a["review_job"]==job and re.fullmatch(r"script_job_[0-9a-f]{32}",job),"CONTACT_ID")
    need(ledger["branch"]==PRODUCT and ledger["next"]==dict(status=NEXT,claim=None,job=None) and ledger["goal_pass"] is False and ledger["owner_acceptance"]=="HOLD" and ledger["product_acceptance"] is False,"CONTACT_LEDGER")
    for z,k in ((c,"contact_subscriber_attribution"),(a,"lcp_assembly_attribution")):
        v=z["review"];need(z["physical"]=="HOLD" and z["formal_baab"]=="HOLD_INCOMPLETE" and z["product_acceptance"] is False and z["owner_acceptance"]=="HOLD" and z["goal_pass"] is False and z["next_detail"]==DETAIL,"CONTACT_SCOPE")
        need(HASH.fullmatch(z["review_sha256"]) and HASH.fullmatch(v["receipt_sha256"]) and i[k]["review_sha256"]==z["review_sha256"] and i[k]["source_sha"]==z["source_sha"]==v["source_sha"],"CONTACT_BINDING")
    cv,av=c["review"],a["review"]
    need(cv["original_archive"]==av["original_archive"] and cv["original_run"]==av["original_run"],"CONTACT_ARCHIVE")
    need(cv["independent_review"]=="PASS_MATCHED_CONTACT_TRACE_AND_SUBSCRIBER_HASHES" and av["independent_review"]=="PASS_EXACT_CPU_RAW_PARTITION_AND_HASHES","CONTACT_REVIEW")
    need(set(cv["arms"])=={"A_no_bridge","B_bridge","B2_bridge","A2_no_bridge"} and set(av["arms"])=={"A_empty","B_loaded"},"CONTACT_ARMS")
    for name,x in cv["arms"].items():
        need(x["physical"]=="HOLD_DIRECT_SUPPORT" and x["cpu_gt_raw_rows"]==0 and x["bridge_enabled"]==name.startswith("B"),"CONTACT_HOLD")
        if x["bridge_enabled"]:
            need(sorted(y["received"] for y in x["subscriber"].values())==[3989,4000],"CONTACT_RECEIVE")
    for x in av["arms"].values():
        z=x["means_us"];need(x["cpu_gt_raw_rows"]==0 and math.isclose(z["pre_cpu_ns"]+z["dantzig_cpu_ns"]+z["post_cpu_ns"],z["group_cpu_ns"],abs_tol=1e-6),"ASSEMBLY_CPU")
        need(math.isclose(z["pre_raw_ns"]+z["lcp_raw_ns"]+z["post_raw_ns"],z["group_raw_ns"],abs_tol=1e-6),"ASSEMBLY_RAW")
    need(av["arms"]["B_loaded"]["physical"]=="HOLD_DIRECT_SUPPORT","ASSEMBLY_HOLD")
    ident=dict(kind="i5_contact_assembly_screen",contact_review_job=c["review_job"],assembly_review_job=job,original_run=av["original_run"])
    return dict(event_id=sha(canonical(ident)),**ident,product_commit=commit,contact_sha256=sha(cr),assembly_sha256=sha(ar),contact_review_sha256=c["review_sha256"],assembly_review_sha256=a["review_sha256"],physical="HOLD",next=NEXT,next_detail=DETAIL,contact_delta_us=cv["delta_us"],assembly_delta_us=av["delta_us"],pre_share=av["pre_share_of_group_cpu_delta"],dispatch_authorized=False,product_acceptance=False)
def transition(plan,event,current_product,immutable):
    need(plan["repository"]==REPO and plan["branch"]==CONTROLLER and plan["activation"] is False,"CONTACT_CONTROLLER")
    p=copy.deepcopy(plan);m=p["mvp_runtime_lightweight"];j=m.setdefault("i5_contact_assembly_journal",{})
    key=event["event_id"]
    if key in j:
        need(j[key]==event and immutable,"CONTACT_CONFLICT")
        return plan,"DUPLICATE_NOOP"
    need(current_product==event["product_commit"] and immutable and m["next"]==NEXT and m["activation"] is False and m["repair_authorized"] is False and m["dispatch_authorized"] is False and m["active_local_diagnostic"] is None and event["physical"]=="HOLD","CONTACT_ACTIVE")
    j[key]=event;m["i5_contact_assembly_attribution"]=event
    return p,"I5_CONTACT_ASSEMBLY_MIRRORED"
def prepare(event,arc,system,sources):
    candidate=arc["candidate"];ret=candidate["legs"]["TO_RETURN"];need(candidate["run_id"]==event["original_run"],"NEXT_ORIGINAL")
    arms={x["arm"]:x for x in system["receipt"]["arms"]}
    need(system["physical"]=="HOLD" and arms["B_loaded"]["physical"]=="HOLD_DIRECT_SUPPORT","NEXT_HOLD")
    isolated=arms["B_loaded"]["physics"]["cpu_us"]/1000
    main=ret["server_main_cpu_ms_per_step"]
    need(main>isolated and ret["wall_ms_per_step"]>1.25,"NEXT_BUDGET")
    need(b"motion_authorized" in sources[FILES[0]] and b"NO_GOAL" in sources[FILES[1]] and b"NO_GOAL" in sources[FILES[2]] and b"gz_sim.launch.py" in sources[FILES[3]],"NEXT_SOURCE_BOUNDARIES")
    return dict(scope="READ_ONLY_GUI_ADMISSION_PREPARATION_NOT_DISPATCH",event_id=event["event_id"],original_run=event["original_run"],source_hashes={k:sha(v) for k,v in sources.items()},return_wall_ms_per_step=ret["wall_ms_per_step"],return_server_main_cpu_ms_per_step=main,isolated_physics_cpu_ms_per_step=isolated,cross_scope_difference_ms=main-isolated,wall_target_ms_per_step=1.25,contact_increment_cpu_us=event["contact_delta_us"]["cpu_ns"],lcp_pre_increment_cpu_us=event["assembly_delta_us"]["pre_cpu_ns"],classification="STOP_ISOLATED_MICROBENCH_PRIORITIZE_GUI_FULL_STACK_RESIDUAL",admission_requirements=["immutable source and component CI","owner WSL2 D3D12 NVIDIA GUI","original product sensors/bridge/STOP/physics","separate no-goal loaded diagnostic claim and zero motion","join phase RAW and CPU plus per-process evidence","preserve physical HOLD unless actual independent support pass"],next_detail=DETAIL,local_dispatch=False,product_acceptance=False,physical="HOLD",ai_calls=0)
def seal(plan,event,result):
    p=copy.deepcopy(plan);m=p["mvp_runtime_lightweight"];key=event["event_id"];need(m["i5_contact_assembly_journal"][key]==event and result["event_id"]==key,"NEXT_JOIN")
    j=m.setdefault("i5_contact_assembly_next_journal",{})
    if key in j:
        need(j[key]==result,"NEXT_CONFLICT");return plan,"DUPLICATE_NOOP"
    j[key]=result;m["i5_fullserver_preparation"]=result
    return p,"I5_GUI_ADMISSION_PREPARATION_AUTO_EXECUTED"
def current_immutable(proof,current):
    if current==proof:return True
    comp=read("compare/"+proof+"..."+current)
    return comp["merge_base_commit"]["sha"]==proof and comp["behind_by"]==0 and all(remote_bytes(f,proof)==remote_bytes(f,current) for f in (CONTACT,ASSEMBLY))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["receive","next"]);p.add_argument("--proof");p.add_argument("--review-job");p.add_argument("--kind");a=p.parse_args()
    if a.mode=="receive":
        pin,run,_=context((RECEIVER,),("workflow_dispatch",))
        need(decode(remote_bytes(REG,pin))==dict(events=["i5_contact_assembly_screen"],controller_write=True,product_write=False,local_dispatch=False,ai=False,recovery_test="POST_COMMIT_PRE_ACK_EXIT_75"),"CONTACT_REGISTRY")
        need(HEX.fullmatch(a.proof or ""),"CONTACT_PROOF")
        now=head(PRODUCT);immutable=current_immutable(a.proof,now)
        event=validate(remote_bytes(CONTACT,a.proof),remote_bytes(ASSEMBLY,a.proof),decode(remote_bytes(LEDGER,a.proof)),a.proof,a.review_job)
        old=remote_bytes(PLAN,pin);updated,state=transition(decode(old),event,now,immutable);parent=pin
        if state!="DUPLICATE_NOOP":
            parent=atomic_report(pin,old,updated,BASE+"MVP_LEVEL5_I5_CONTACT_"+event["event_id"][:16]+"_EDU_KO.md","# I5 contact/assembly JOIN\n\n"+json.dumps(event,ensure_ascii=False,indent=2)+"\n")
            if a.kind=="mvp_i5_contact_assembly_recovery_test":
                print("I5_INTENTIONAL_POST_COMMIT_PRE_ACK_EXIT_75",parent,flush=True);raise SystemExit(75)
        save("mvp-i5-contact-ack.json",dict(state=state,event=event,controller_commit=parent,run=run))
    else:
        pin=os.environ["GITHUB_SHA"];run=number(os.environ["GITHUB_RUN_ID"])
        need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF_NAME"]==CONTROLLER and os.environ["GITHUB_RUN_ATTEMPT"]=="1","NEXT_CONTEXT")
        identity(read(f"actions/runs/{run}"),run,pin,CONTROLLER,RECEIVER,"workflow_dispatch");scope(pin)
        ack=decode(Path("mvp-i5-contact-ack.json").read_bytes());e=ack["event"];parent=ack["controller_commit"];proof=e["product_commit"]
        need(ack["run"]==run and head(CONTROLLER)==parent and current_immutable(proof,head(PRODUCT)),"NEXT_HEAD")
        old=remote_bytes(PLAN,parent)
        result=prepare(e,decode(remote_bytes(ARCH,proof)),decode(remote_bytes(SYSTEM,proof)),{k:remote_bytes(k,proof) for k in FILES})
        updated,state=seal(decode(old),e,result);final=parent
        if state!="DUPLICATE_NOOP":
            need(head(PRODUCT)==proof,"NEXT_NEW_PRODUCT_DRIFT")
            final=atomic_report(parent,old,updated,BASE+"MVP_LEVEL5_I5_GUI_PREP_"+e["event_id"][:16]+"_EDU_KO.md","# I5 자동 후속 GUI admission 준비\n\n"+json.dumps(result,ensure_ascii=False,indent=2)+"\n")
        save("mvp-i5-contact-next.json",dict(state=state,result=result,controller_commit=final,run=run))
if __name__=="__main__":main()
