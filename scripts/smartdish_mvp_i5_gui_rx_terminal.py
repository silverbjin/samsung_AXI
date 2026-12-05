"""Level5 terminal close of the bounded GUI receive-only job, no new motion or AI dispatch."""
import argparse,copy,json,math,re
from smartdish_mvp_ci_relay import CONTROLLER,PRODUCT,RECEIVER,PLAN,REPO,HEX,HASH,need,sha,head,decode
from smartdish_mvp_level5 import BASE,atomic_report,context,save
from smartdish_qw_copilot_reconcile import remote_bytes
from smartdish_qw_terminal import canonical
from smartdish_mvp_i5_terminal import LEDGER,NEXT
EVIDENCE="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_gui_rx_stationary.json"
WAIT="WAIT_MVP_I5_GUI_RX_DIAGNOSTIC_TERMINAL_JOIN"
DETAIL="FULL_OWNER_ACTUAL_PHASE_SERVER_PROBE_AND_SCHEDULER_ADMISSION"
SCOPE="I5_GUI_RENDER_RX_BRIDGE_STATIONARY_NOT_FULL_OWNER"
def verify(raw,ledger,pin,job):
    e=decode(raw);r=e["review"];a,b=[r["arms"][k] for k in ("A_empty","B_loaded")]
    need(HEX.fullmatch(pin) and e["job_b"]==job and re.fullmatch(r"job_[0-9a-f]{12}",job),"GUI_JOB")
    need(ledger["next"]==dict(status=NEXT,claim=None,job=None) and ledger["owner_acceptance"]=="HOLD" and ledger["goal_pass"] is False and ledger["product_acceptance"] is False,"GUI_PRODUCT")
    need(e["scope"]==r["scope"]==SCOPE and e["physical"]==e["raw_trace_tail"]=="HOLD" and e["formal_baab"]=="HOLD_INCOMPLETE" and e["product_acceptance"] is False and e["full_owner_runtime"] is False and e["next_detail"]==DETAIL,"GUI_SCOPE")
    need(r["independent_review"]=="PASS_COMPLETE_PREFIX_DIAGNOSTIC_ONLY" and r["motion_authorized"] is False and r["full_owner_runtime"] is False and HASH.fullmatch(e["review_sha256"]),"GUI_REVIEW")
    need(ledger["integrated_profile"]["i5"]["gui_rx_stationary"]["review_sha256"]==e["review_sha256"],"GUI_LEDGER_BIND")
    need(e["closed_b_claim"]==r["claim_b"]==e["b_receipt"]["claim"] and e["closed_b_job"]["id"]==job and e["closed_b_job"]["release_sha"]==e["b_receipt"]["release_sha"],"GUI_CLAIM")
    need(r["probe_sha256"]==e["a_review"]["probe_sha256"]==e["b_receipt"]["probe_sha256"] and r["normalized_scene_sha256"]==e["b_receipt"]["normalized_scene_sha256"],"GUI_FINGERPRINT")
    for x in (a,b):
        need(x["full_ecm_rows"]==10000 and x["prefix_rows"]==9800 and x["cpu_raw_intervals"]==4899 and x["receive_counts"]["/scan"]>=90 and x["receive_counts"]["/odom"]>=450 and x["receive_counts"]["/smartdish/tray/image_raw"]==0,"GUI_TRACE")
        need(math.isclose(x["main_cpu_us"],x["physics_cpu_us"]+x["outside_physics_cpu_us"],abs_tol=1e-6) and math.isclose(x["native_raw_rtf"],1000/x["main_raw_interval_us"],abs_tol=1e-9),"GUI_ARITHMETIC")
    need(b["terminal"]==-11 and b["physical"]=="HOLD_DIRECT_SUPPORT" and a["physical"]=="PASS_DIAGNOSTIC_ONLY","GUI_HOLD")
    ident=dict(kind="i5_gui_rx_terminal",job=job,claim_id=r["claim_b"]["id"],original_run=r["original_run"])
    p=e["original_cpu_pressure"]["legs"]
    nxt=dict(scope="READ_ONLY_NEXT_ADMISSION_NOT_DISPATCH",next_detail=DETAIL,original_full_main_cpu_us=2168.2953311617803,gui_loaded_main_cpu_us=b["main_cpu_us"],cross_scope_cpu_gap_us=2168.2953311617803-b["main_cpu_us"],gui_loaded_rtf=b["native_raw_rtf"],original_pressure_pct={k:v["cpu_pressure_some_pct"] for k,v in p.items()},classification="FULL_OWNER_SERVER_CPU_AND_SCHEDULER_PROBE_REQUIRED_NO_BLANKET_CPU_SHORTAGE_CLAIM",physical="HOLD",local_dispatch=False,product_acceptance=False,ai_calls=0)
    return dict(event_id=sha(canonical(ident)),**ident,product_commit=pin,evidence_sha256=sha(raw),review_sha256=e["review_sha256"],source_sha=r["source_b"],release_sha=e["b_receipt"]["release_sha"],physical="HOLD",next=NEXT,dispatch_authorized=False,product_acceptance=False,next_preparation=nxt)
def transition(plan,event):
    need(plan["repository"]==REPO and plan["branch"]==CONTROLLER and plan["activation"] is False,"GUI_CONTROLLER")
    p=copy.deepcopy(plan);m=p["mvp_runtime_lightweight"];j=m.setdefault("i5_gui_rx_journal",{});key=event["event_id"]
    if key in j:
        need(j[key]==event,"GUI_CONFLICT");return plan,"DUPLICATE_NOOP"
    active=m["i5_gui_rx_direct_job"]
    need(m["next"]==WAIT and m["active_local_diagnostic"] is None and m["activation"] is False and m["dispatch_authorized"] is False and m["repair_authorized"] is False and active["status"]=="WAIT_TERMINAL_JOIN" and active["job_id"]==event["job"] and active["claim_id"]==event["claim_id"] and active["source_sha"]==event["source_sha"] and active["release_sha"]==event["release_sha"],"GUI_ACTIVE")
    j[key]=event;m["i5_gui_rx_direct_job"]=dict(active,status="CLOSED_RAW_PREFIX_PHYSICAL_HOLD",closed=True,review_sha256=event["review_sha256"],product_commit=event["product_commit"]);m["next"]=NEXT;m["i5_next_detail"]=DETAIL;m["i5_full_owner_phase_preparation"]=event["next_preparation"]
    return p,"I5_GUI_RX_TERMINAL_CLOSED_NEXT_PREPARED"
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--proof",required=True);ap.add_argument("--job",required=True);a=ap.parse_args()
    pin,run,_=context((RECEIVER,),("workflow_dispatch",))
    need(head(PRODUCT)==a.proof,"GUI_PROOF_PIN")
    event=verify(remote_bytes(EVIDENCE,a.proof),decode(remote_bytes(LEDGER,a.proof)),a.proof,a.job)
    old=remote_bytes(PLAN,pin);p,state=transition(decode(old),event);parent=pin
    if state!="DUPLICATE_NOOP":
        parent=atomic_report(pin,old,p,BASE+"MVP_LEVEL5_I5_GUI_RX_"+event["event_id"][:16]+"_EDU_KO.md","# I5 GUI RX terminal + next admission preparation\n\n"+json.dumps(event,ensure_ascii=False,indent=2)+"\n")
    save("mvp-i5-gui-rx-ack.json",dict(state=state,event=event,controller_commit=parent,run=run))
if __name__=="__main__":main()
