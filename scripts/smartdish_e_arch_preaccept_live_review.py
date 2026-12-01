"""Independent nominal actual product preaccept audit, no authority transfer."""
import argparse,gzip,hashlib,json,tempfile
from pathlib import Path
from smartdish_e_arch_preaccept import prepared_receipt,request_key,initial_tf_pending
from smartdish_e_arch_identity_channel import identity
from smartdish_e_arch_registration_shadow import RegistrationWindow
from smartdish_e_arch_preaccept_channel import CHANNEL
def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.open()]
def audit(root,source,run,bqa,shadow,safety):
    p=Path(root)/"session";a=p/"architecture_shadow";s=a/"safety"
    e=js(p/"evidence.json");parent=js(a/"preaccept_parent.json");child=js(s/"preaccept_events.json")
    online=js(a/"online_health.json");transport=js(a/"health_receipt.json");writer=js(s/"writer_receipt.json")
    need(e["source_sha"]==source and str(e["run_id"])==run and e["verdict"]=="E_SINGLE_WORLD_CI_SYNTHETIC_L2_PASS" and e["first_error"] is None,"PREACCEPT_LIVE_MISSION")
    for r,expected,field in ((bqa,"E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS","verdict"),(shadow,"OBSERVATION_INTEGRITY_PASS","result"),(safety,"NOMINAL_SHADOW_COMPARISON_PASS","result")):
        need(r[field]==expected and r["source_sha"]==source and str(r["run_id"])==run,"PREACCEPT_LIVE_BASE_QA")
    need(parent["decision"]["phase"]=="IDLE" and parent["decision"]["fault"] is None and not parent["overflow"] and child["phase"]=="IDLE" and child["first_fault"] is None and child["faults"]==[] and child["lost"]==0,"PREACCEPT_LIVE_CLOSED")
    need(online["decision"]["fault"] is None and online["decision"]["evidence_fault"] is None and online["decision"]["identity"] is None and not online["overflow"],"PREACCEPT_LIVE_ONLINE_HEALTH")
    events=parent["events"];got=child["events"];dispatches=parent["dispatches"];handoffs=parent["handoffs"]
    need(len(events)==len(got)==6 and len(dispatches)==len(handoffs)==3 and [x["kind"] for x in events]==["prepare","dispatched"]*3,"PREACCEPT_LIVE_EVENT_COUNT")
    for i,(x,y) in enumerate(zip(events,got),1):
        need(x==y["event"] and y["ok"] and y["reason"] is None and x["seq"]==i and 0<=y["received_ns"]-x["steady_ns"]<=300_000_000,"PREACCEPT_LIVE_EVENT_ORIGIN")
    receipts=lines(a/"prepare_received.jsonl")
    need(len(receipts)==parent["received"]==child["sent"]==transport["prepare_count"]>0,"PREACCEPT_LIVE_RECEIPT_COUNT")
    byseq={};prev=0
    for q in receipts:
        x=q["row"];n=x["health_seq"]
        need(x["channel"]==CHANNEL and n>prev and x["faults"]==[] and x["instant_faults"]==x.get("readiness_pending",[]) and x["first_fault"] is None and x["motion_authorization"]=="NONE" and x["request"]["source_sha"]==source and x["request"]["run_id"]==run,"PREACCEPT_LIVE_RECEIPT_ID")
        need(0<=q["received_ns"]-x["steady_ns"]<=300_000_000,"PREACCEPT_LIVE_RECEIPT_AGE")
        byseq[n]=q;prev=n
    geom=js(p/"static/geometry.json");h=hashlib.sha256();seen=set();count=0;origins={};trackers={};proofs={}
    inbox=js(s/"identity_events.json");accepted_events={x["event"]["goal_uuid"]:x for x in inbox["rows"] if x["event"]["kind"]=="accepted"}
    first_ready=set();pending_count=0
    dispatch_by_leg={d["request"]["leg"]:d for d in dispatches}
    with gzip.open(s/"history.jsonl.gz","rb") as f:
        for b in f:
            h.update(b);count+=1;x=json.loads(b);r=x.get("preaccept_receipt")
            ident=x["identity"]
            if ident is not None:
                uid=ident["goal_uuid"];proof=x["registration_handoff"];ev=accepted_events[uid]
                need(proof["accepted"]==ev["event"] and proof["received_ns"]==ev["received_ns"],"PREACCEPT_HANDOFF_EVENT")
                if uid not in trackers:
                    trackers[uid]=RegistrationWindow(ident);proofs[uid]=proof
                    if proof["seeded"]:
                        origin=origins[proof["seed_health_seq"]]
                        need(trackers[uid].seed_prepared(ev["event"],origin["preaccept_receipt"],origin,ev["received_ns"]),"PREACCEPT_HANDOFF_ORIGINAL")
                    else:need(proof["seed_health_seq"] is None,"PREACCEPT_HANDOFF_EMPTY")
                need(proof==proofs[uid] and trackers[uid].observe(ident,x["pose_tf"],x["steady_s"])==x["registration_candidate"],"PREACCEPT_HANDOFF_RECOMPUTE")
            if r is None:continue
            need(count==x["health_seq"]==r["health_seq"] and count in byseq and byseq[count]["row"]==r,"PREACCEPT_LIVE_ORIGINAL_SAMPLE")
            recompute=prepared_receipt(r["request"]|{"loaded_ids":r["loaded_ids"]},x,geom)
            need(all(r[k]==v for k,v in recompute.items() if k!="faults") and r["instant_faults"]==recompute["faults"],"PREACCEPT_LIVE_RECOMPUTE")
            leg=r["request"]["leg"]
            if r.get("readiness_pending"):
                need(leg not in first_ready and initial_tf_pending(x,recompute)
                     and byseq[count]["received_ns"]<=dispatch_by_leg[leg]["dispatch_ns"],"PREACCEPT_LIVE_INITIAL_PENDING")
                pending_count+=1
            else:
                need(recompute["faults"]==[],"PREACCEPT_LIVE_READY_FAULT")
                first_ready.add(leg)
            seen.add(count);origins[count]=x
    need(seen==set(byseq) and h.hexdigest()==writer["logical_sha256"] and count==writer["written"],"PREACCEPT_LIVE_HISTORY_HASH")
    need(parent["decision"]["initial_pending_count"]==pending_count and len(first_ready)==3,"PREACCEPT_LIVE_PENDING_COUNT")
    need(len(proofs)==3 and list(proofs.values())==child["registration_handoffs"],"PREACCEPT_HANDOFF_COVERAGE")
    nav=lines(p/"raw_stop/nav_events.jsonl");accepted=[x for x in nav if x["kind"]=="accepted"];progress=js(p/"moving_progress.json")
    arows=lines(p/"product_receipts/a_runtime_events.jsonl");metrics=[]
    need(len(accepted)==len(progress["legs"])==3,"PREACCEPT_LIVE_NAV_COUNT")
    for i,(d,hf,n,leg) in enumerate(zip(dispatches,handoffs,accepted,progress["legs"])):
        prep,send=events[i*2:i*2+2];k=request_key(n);selected=d["selected"];prior=hf["selected_at_accept"]
        need(k==prep["request"]==send["request"]==d["request"]==selected["request"]==prior["row"]["request"] and prep["loaded_ids"]==send["loaded_ids"]==selected["loaded_ids"]==prior["row"]["loaded_ids"]==(leg["loaded_entity_ids"] or []),"PREACCEPT_LIVE_REQUEST_JOIN")
        need(hf["ok"] and identity(hf["event"])==identity(n) and hf["event"]["steady_ns"]==n["steady_ns"],"PREACCEPT_LIVE_UUID")
        need(byseq[selected["health_seq"]]==dict(row=selected,received_ns=d["selected_received_ns"]) and send["receipt_health_seq"]==selected["health_seq"] and byseq[prior["row"]["health_seq"]]==prior,"PREACCEPT_LIVE_SELECTED_RECEIPT")
        pending=[x for x in arows if x["event"]=="GOAL_PENDING_READY" and x["body"]["request_id"]==k["request_id"] and x["body"]["leg"]==k["leg"]]
        dispatched=[x for x in arows if x["event"]=="GOAL_DISPATCHED_AFTER_READY" and x["body"]["request_id"]==k["request_id"] and x["body"]["leg"]==k["leg"]]
        need(len(pending)==len(dispatched)==1,"PREACCEPT_LIVE_A_EVENTS")
        need(round(pending[0]["steady_s"]*1e9)<=prep["steady_ns"]<=selected["steady_ns"]<=d["selected_received_ns"]<=d["dispatch_ns"]==send["steady_ns"]<=d["send_return_ns"]<=selected["valid_until_ns"],"PREACCEPT_LIVE_SEND_BOUND")
        need(d["send_return_ns"]<=round(dispatched[0]["steady_s"]*1e9)<=n["steady_ns"] and prior["row"]["steady_ns"]<=prior["received_ns"]<=n["steady_ns"]<=prior["row"]["valid_until_ns"] and hf["processed_ns"]>=n["steady_ns"],"PREACCEPT_LIVE_ACCEPT_BOUND")
        proof=proofs[n["goal_uuid"]]
        need(not proof["seeded"] or proof["seed_health_seq"]==selected["health_seq"],"PREACCEPT_HANDOFF_SELECTED_ORIGIN")
        metrics.append(dict(registration_seed_seq=proof["seed_health_seq"],leg=k["leg"],goal_uuid=n["goal_uuid"],loaded_ids=prep["loaded_ids"],selected_seq=selected["health_seq"],
            prepare_to_dispatch_ms=(d["dispatch_ns"]-prep["steady_ns"])/1e6,send_margin_ms=(selected["valid_until_ns"]-d["send_return_ns"])/1e6,
            acceptance_margin_ms=(prior["row"]["valid_until_ns"]-n["steady_ns"])/1e6))
    return dict(result="ACTUAL_GAZEBO_PREACCEPT_NOMINAL_ADDITIVE_PASS",source_sha=source,run_id=run,legs=metrics,
        prepared_receipts=len(receipts),initial_pending_receipts=pending_count,history_rows=count,raw_receipt_recompute="PASS",existing_live_guard="UNCHANGED",
        scope="ACTUAL_NOMINAL_PREACCEPT_ADDITIVE_ONLY",motion_authorization="NONE",safety_equivalence="NOT_PROVEN",release_status="HOLD")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","b-qa","shadow","safety","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d:
            root,meta=intake(a.tar,a.sidecar,d);r=audit(root,a.source_sha,a.run_id,js(a.b_qa),js(a.shadow),js(a.safety))|meta
    except Exception as e:r=dict(result="ACTUAL_GAZEBO_PREACCEPT_NOMINAL_ADDITIVE_FAIL",error=type(e).__name__+":"+str(e),source_sha=a.source_sha,run_id=a.run_id,release_status="HOLD")
    a.out.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n");print(json.dumps(r))
    need(r["result"]=="ACTUAL_GAZEBO_PREACCEPT_NOMINAL_ADDITIVE_PASS","PREACCEPT_LIVE_REVIEW_FAIL")
if __name__=="__main__":main()
