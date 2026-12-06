"""Independent audit of actual product shadow history and received health.

The old A safety and B physical QA remain mandatory. No authority is issued.
The reviewer distinguishes normal sampled candidate comparison from full
live equivalence, negative physics, pre-accept and actual cancel proof.
"""
import argparse,collections,gzip,hashlib,json,tempfile
from pathlib import Path
from smartdish_e_arch_identity_channel import identity,heartbeat_state,HEARTBEAT_MAX_AGE_S
from smartdish_e_arch_fault_latch import FaultLatch
MAX_AGE_NS=round(HEARTBEAT_MAX_AGE_S*1e9)
def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def lines(p):return [json.loads(l) for l in p.open()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def candidate_faults(row):
    v=row["verdict"];r=row["registration_candidate"]
    faults=list(v["faults_or_missing"])
    if r and r["status"]=="RECENT_ORIGINAL_TF_PENDING" and v["checks"]["ACTUAL_MOVING_REGISTRATION"]["status"]=="MISSING":
        need(0<=r["pair_age_s"]<=.5 and 0<=r["pair_sim_lag_ns"]<=250_000_000,"ARCH_LIVE_RECENT_PAIR_BOUNDS")
        faults=[x for x in faults if x!="ACTUAL_MOVING_REGISTRATION"]
    if row.get("identity_channel_fault"):faults.append("ARCH_SAFETY_IDENTITY_CHANNEL")
    if r and r["status"] not in ("EXACT_CURRENT","RECENT_ORIGINAL_TF_PENDING"):faults.append("ARCH_REGISTRATION_CANDIDATE_UNPROVEN")
    return faults
def heartbeat_window(rows,start,stop):
    if not rows:return dict(count=0,pass_=False,reason="ARCH_HEALTH_MISSING")
    a=[x["row"]["steady_ns"] for x in rows];b=[x["received_ns"] for x in rows]
    age=max(y-x for x,y in zip(a,b))
    gaps=[y-x for x,y in zip(b,b[1:])]
    source_gaps=[y-x for x,y in zip(a,a[1:])]
    first=b[0]-start;last=stop-a[-1]
    ok=(0<=first<=MAX_AGE_NS and -MAX_AGE_NS<=last<=MAX_AGE_NS and
        0<=age<=MAX_AGE_NS and all(0<=g<=MAX_AGE_NS for g in gaps+source_gaps))
    return dict(count=len(rows),pass_=ok,first_receive_delay_ns=first,last_sample_to_stop_ns=last,
        max_receive_age_ns=age,max_receive_gap_ns=max(gaps,default=0),max_source_gap_ns=max(source_gaps,default=0))
def audit(root,source,run,bqa,*,owner_mode=None,mvp_diagnostic=False):
    root=Path(root);p=root/"session";a=p/"architecture_shadow";s=a/"safety"
    proc=js(a/"processes.json");cfg=js(a/"safety_config.json")
    e=js(p/"evidence.json")
    if mvp_diagnostic:
        from smartdish_mvp_owner_ecm_diag import SCOPE,VERDICT
        need(mvp_diagnostic is True and owner_mode=="off" and bqa is None and e["source_sha"]==source and e["run_id"]==run and e["scope"]==SCOPE and e["verdict"]==VERDICT and e["ai_enabled"] is False and e["owner_acceptance"]=="HOLD" and e["product_acceptance"] is False and e["first_error"] is None and e["mvp_i3_route_admission"]["mode"]=="B_NATIVE","MVP_OFF_SHADOW_DIAGNOSTIC_SCOPE")
    need(proc["source_sha"]==cfg["source_sha"]==source and proc["run_id"]==cfg["run_id"]==run,"ARCH_SAFETY_SOURCE")
    if owner_mode is not None:
        from smartdish_e_arch_owner_observation import expected_receipt
        need(cfg.get("owner_observation")==js(s/"owner_admission.json")==expected_receipt(source,run,owner_mode),"ARCH_OWNER_ADMISSION_RECEIPT")
    else:need("owner_observation" not in cfg and not (s/"owner_admission.json").exists(),"ARCH_CI_OWNER_SCOPE")
    from smartdish_e_arch_contact_admission import verify_receipt
    projection=verify_receipt(root,source,run,Path(__file__).resolve().parents[1],cfg)
    from smartdish_mvp_off_acceptance_qa import formal as formal_profile
    formal=formal_profile(e)
    if formal:
        from smartdish_e_product_mode import OWNER_OFF_QA
        need(not mvp_diagnostic and owner_mode=="off" and bqa is not None
             and bqa["verdict"]==OWNER_OFF_QA and bqa["source_sha"]==source and bqa["run_id"]==run
             and bqa["formal_2ms"]["expected_step_ns"]==2000000,"MVP_OFF_FORMAL_SHADOW")
    if mvp_diagnostic or formal:
        need(projection is not None and cfg["contact_projection"]["admission_scope"]=="OWNER_RTF80_OFF_ONLY" and cfg["contact_projection"]["registration_retry"]=="DISABLED","MVP_OFF_SHADOW_PROJECTION")
    else:need(owner_mode is None or projection is None,"ARCH_CONTACT_PROJECTION_OWNER_NOT_ADMITTED")
    need(cfg["geometry_sha256"]==sha(p/"static/geometry.json") and cfg["contact_sources_sha256"]==sha(p/"static/contact_sources.json"),"ARCH_SAFETY_STATIC_HASH")
    need(not proc["errors"] and set(proc["children"])=={"recorder","tf"} and all(x["early_exit"] is None and not x["forced"] and x["exit"]==0 for x in proc["children"].values()),"ARCH_SAFETY_CHILD_EXIT")
    writer=js(s/"writer_receipt.json");sent=js(s/"heartbeat_sent.json");received=js(a/"health_receipt.json")
    need(writer["complete"] and writer["received"]==writer["written"] and writer["dropped"]==0 and writer["error"] is None and writer["stopped"],"ARCH_SAFETY_WRITER")
    need(sent["source_sha"]==received["source_sha"]==source and sent["run_id"]==received["run_id"]==run and sent["lost"]==0 and received["stopped"] and received["error"] is None and sent["sent"]==received["count"]>0,"ARCH_SAFETY_HEALTH_TRANSPORT")
    nav=lines(p/"raw_stop/nav_events.jsonl");events=js(a/"identity_sent.json");inbox=js(s/"identity_events.json");progress=js(p/"moving_progress.json")
    need(inbox["source_sha"]==source and inbox["run_id"]==run and inbox["first_fault"] is None and inbox["active"] is None and inbox["terminal"] is None,"ARCH_SAFETY_IDENTITY_INBOX")
    need(len(nav)==len(events)==len(inbox["rows"])==inbox["event_count"]==9,"ARCH_SAFETY_EVENT_COUNT")
    windows={};legby={x["goal_uuid"]:x for x in progress["legs"]}
    for n,event,got in zip(nav,events,inbox["rows"]):
        need(got["status"]=="ACK" and got["event"]==event and got["reason"] is None,"ARCH_SAFETY_EVENT_ACK")
        need({k:v for k,v in n.items() if k!="profile"}=={k:v for k,v in event.items() if k!="loaded_ids"},"ARCH_SAFETY_ORIGINAL_EVENT_JOIN")
        need(0<=got["received_ns"]-event["steady_ns"]<=MAX_AGE_NS,"ARCH_SAFETY_EVENT_AGE")
        ident=identity(event);uid=ident["goal_uuid"]
        if event["kind"]=="accepted":
            need(uid not in windows and event["loaded_ids"]==(legby[uid]["loaded_entity_ids"] or []),"ARCH_SAFETY_LOAD_ID")
            windows[uid]=dict(identity=ident,start=event["steady_ns"],received_start=got["received_ns"],ids=event["loaded_ids"])
        elif event["kind"]=="terminal":
            need(windows[uid]["identity"]==ident and event["terminal_status"]=="SUCCEEDED","ARCH_SAFETY_TERMINAL")
            windows[uid]["terminal"]=event["steady_ns"]
        elif event["kind"]=="stop_verified":
            need(windows[uid]["identity"]==ident and event["terminal_status"]=="SUCCEEDED" and windows[uid]["start"]<windows[uid]["terminal"]<event["steady_ns"],"ARCH_SAFETY_STOP_ORDER")
            windows[uid]["stop"]=event["steady_ns"];windows[uid]["received_stop"]=got["received_ns"]
        else:raise ValueError("ARCH_SAFETY_EVENT_KIND")
    need(len(windows)==3 and all("stop" in w for w in windows.values()),"ARCH_SAFETY_EVENT_COVERAGE")
    hb=lines(a/"health_received.jsonl");need(len(hb)==received["count"],"ARCH_SAFETY_HEALTH_COUNT")
    by_seq={};groups=collections.defaultdict(list);last_seq=0
    for h in hb:
        row=h["row"];uid=row["identity"]["goal_uuid"];w=windows[uid]
        need(row["health_seq"] not in by_seq and heartbeat_state(row,source,run,w["identity"],h["received_ns"],last_seq)==h["status"]=="FRESH_SHADOW","ARCH_SAFETY_HEALTH_ID_AGE")
        need(row["writer_dropped"]==0 and row["writer_error"] is None,"ARCH_SAFETY_HEALTH_WRITER")
        last_seq=row["health_seq"];by_seq[last_seq]=h;groups[uid].append(h)
    metrics={uid:dict(leg=w["identity"]["leg"],goal_uuid=uid,samples=0,registration=collections.Counter(),
        faults=collections.Counter(),first_fault=None,max_scan_age_s=0.,max_odom_age_s=0.,max_pair_age_s=0.,
        max_pair_lag_ns=0,health=heartbeat_window(groups[uid],w["start"],w["stop"])) for uid,w in windows.items()}
    cm=js(s/"cm_lease.json")
    need(bool(cm) and cm[0]["event"]=="request" and cm[0]["seq"]==1,"ARCH_SAFETY_CM_TRACE_START")
    responses={};requests={};pending=None
    for x in cm:
        seq=x["seq"]
        if x["event"]=="request":
            need(pending is None and seq==len(requests)+1,"ARCH_SAFETY_CM_REQUEST_ORDER")
            requests[seq]={k:v for k,v in x.items() if k!="event"};pending=seq
        elif x["event"]=="response":
            need(seq==pending and x["sent_s"]==requests[seq]["sent_s"] and x["received_s"]>=x["sent_s"],"ARCH_SAFETY_CM_RESPONSE_ORDER")
            responses[seq]={k:v for k,v in x.items() if k!="event"};pending=None
        else:raise ValueError("ARCH_SAFETY_CM_EVENT_KIND")
    seen_hb=set();h=hashlib.sha256();last=0.;count=0;logical_bytes=0;latch=FaultLatch();latched_schema=None;new_fault_seqs=set()
    # Historical archives are unchanged. New nominal receipts must be
    # recomputable from the original preceding idle sample and actual IPC ACK.
    nominal_schema=None;prior_row=None;nominal_window=None;nominal_seed=None
    accepted_rows={x["event"]["goal_uuid"]:x for x in inbox["rows"] if x["event"]["kind"]=="accepted"}
    stop_by_seq={x["event"]["seq"]:x for x in inbox["rows"] if x["event"]["kind"]=="stop_verified"}
    with gzip.open(s/"history.jsonl.gz","rb") as f:
        for raw in f:
            h.update(raw);logical_bytes+=len(raw);need(logical_bytes<=400_000_000 and len(raw)<=2_000_000,"ARCH_SAFETY_HISTORY_LIMIT")
            row=json.loads(raw);count+=1;now=row["steady_s"];at=round(now*1e9)
            need(row["health_seq"]==count and now>=last and row["source_sha"]==source and row["run_id"]==run and row["motion_authorization"]=="NONE","ARCH_SAFETY_SAMPLE_ID")
            need(row["pose_tf"]["now_steady_s"]==now,"ARCH_SAFETY_SAMPLE_TIME")
            last=now
            ident=row["identity"]
            nominal_present="nominal_registration_handoff" in row
            if nominal_schema is None:nominal_schema=nominal_present
            need(nominal_schema==nominal_present,"ARCH_NOMINAL_HANDOFF_SCHEMA_DRIFT")
            if nominal_present:
                from smartdish_e_arch_nominal_registration import seed_idle_transition
                from smartdish_e_arch_registration_shadow import RegistrationWindow
                if ident is None:
                    need(row["nominal_registration_handoff"] is None,"ARCH_NOMINAL_INACTIVE_HANDOFF")
                    nominal_window=None;nominal_seed=None
                else:
                    if nominal_window is None:
                        ev=accepted_rows[ident["goal_uuid"]]
                        nominal_window=RegistrationWindow(ident,retry_original_pairs=bool(cfg.get("contact_projection",{}).get("registration_retry")=="BOUNDED_ORIGINAL_V1"))
                        nominal_seed=seed_idle_transition(nominal_window,ev["event"],ev["received_ns"],stop_by_seq.get(ev["event"]["seq"]-1),prior_row)
                    need(row["nominal_registration_handoff"]==nominal_seed,"ARCH_NOMINAL_HANDOFF_ORIGINAL_JOIN")
                    need(nominal_window.observe(ident,row["pose_tf"],now)==row["registration_candidate"],"ARCH_NOMINAL_REGISTRATION_RECOMPUTE")
                prior_row=row
            present="latched_safety_faults" in row
            if latched_schema is None:latched_schema=present
            need(latched_schema==present,"ARCH_SAFETY_LATCH_SCHEMA_DRIFT")
            if ident is None:
                if present:need(all(row.get(k)==v for k,v in latch.fields().items()),"ARCH_SAFETY_INACTIVE_LATCH")
                continue
            uid=ident["goal_uuid"];w=windows[uid];d=metrics[uid]
            need(ident==w["identity"] and w["received_start"]<=at<=w["received_stop"] and row["inputs"]["loaded_ids"]==w["ids"],"ARCH_SAFETY_ACTIVE_SAMPLE_ID")
            faults=candidate_faults(row);need(faults==row["candidate_faults"],"ARCH_SAFETY_CANDIDATE_RECEIPT")
            r=row["registration_candidate"];need(r["identity"]==ident and r["motion_authorization"]=="NONE","ARCH_SAFETY_REGISTRATION_ID")
            if latched_schema:
                if latch.observe(row):new_fault_seqs.add(count)
                need(all(row.get(k)==v for k,v in latch.fields().items()),"ARCH_SAFETY_LATCH_RECOMPUTE")
                effective=latch.heartbeat_faults(faults)
            else:effective=faults
            d["samples"]+=1;d["registration"][r["status"]]+=1;d["faults"].update(effective)
            if effective and d["first_fault"] is None:d["first_fault"]=dict(health_seq=count,steady_s=now,faults=effective,checks=row["verdict"]["checks"],registration=r)
            for k,field in (("scan_at","max_scan_age_s"),("odom_at","max_odom_age_s")):
                if row["inputs"][k] is not None:d[field]=max(d[field],now-row["inputs"][k])
            if r["pair_age_s"] is not None:d["max_pair_age_s"]=max(d["max_pair_age_s"],r["pair_age_s"])
            if r["pair_sim_lag_ns"] is not None:d["max_pair_lag_ns"]=max(d["max_pair_lag_ns"],r["pair_sim_lag_ns"])
            g=row["inputs"]["graph"];lease=g["cm_lease"];resp=lease["cm_response"]
            if resp is not None:need(responses.get(resp["seq"])==resp,"ARCH_SAFETY_CM_ORIGIN")
            if lease["cm_pending"] is not None:need(requests.get(lease["cm_pending"]["seq"])==lease["cm_pending"],"ARCH_SAFETY_CM_PENDING_ORIGIN")
            if g["cm_active"]:
                need(resp is not None and resp["state"]==3 and resp["error"] is None and 0<=lease["cm_age_s"]<=2. and 0<=resp["rtt_s"]<=2.,"ARCH_SAFETY_CM_LEASE")
            if count in by_seq:
                v=by_seq[count]["row"]
                need(v["identity"]==ident and v["steady_ns"]==at and v["candidate_faults"]==effective and v["registration_status"]==r["status"],"ARCH_SAFETY_HEARTBEAT_SAMPLE_JOIN")
                if latched_schema:need(v["instant_candidate_faults"]==faults and all(v.get(k)==x for k,x in latch.fields().items()),"ARCH_SAFETY_LATCH_HEARTBEAT_JOIN")
                seen_hb.add(count)
    need(h.hexdigest()==writer["logical_sha256"] and count==writer["written"] and seen_hb==set(by_seq),"ARCH_SAFETY_HISTORY_HASH_OR_HEARTBEAT_JOIN")
    if latched_schema:
        need(new_fault_seqs<=seen_hb and sent["immediate_fault_beats"]==len(new_fault_seqs) and all(sent.get(k)==v for k,v in latch.fields().items()),"ARCH_SAFETY_IMMEDIATE_FAULT_BEAT")
    from smartdish_e_product_mode import OFF_QA, OWNER_OFF_QA, audit_mode
    e=js(p/"evidence.json");off=e.get("ai_enabled",True) is False
    if not mvp_diagnostic:audit_mode(e,off,owner_off=owner_mode=="off")
    if owner_mode is None:
        expected_b=OFF_QA if off else "E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS"
    else:
        from smartdish_e_product_owner_scope import OWNER_SCOPE,OWNER_VERDICT,FIXTURE_SESSION,FIXTURE_VERDICT
        need(off is (owner_mode=="off"),"ARCH_OWNER_MODE")
        if owner_mode=="fixture":need(e["scope"]==FIXTURE_SESSION and e["verdict"]==FIXTURE_VERDICT,"ARCH_OWNER_FIXTURE_SCOPE")
        if owner_mode=="private":need(e["scope"]==OWNER_SCOPE and e["verdict"]==OWNER_VERDICT,"ARCH_OWNER_PRIVATE_SCOPE")
        expected_b={"off":OWNER_OFF_QA,"fixture":"E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS","private":"E_INDEPENDENT_OWNER_PRODUCT_PHYSICAL_QA_PASS"}[owner_mode]
    b_ok=bool(bqa and bqa.get("verdict")==expected_b and bqa.get("source_sha")==source and str(bqa.get("run_id"))==run)
    history_pass=all(d["samples"]>0 and not d["faults"] and d["health"]["pass_"] for d in metrics.values())
    passed=b_ok and history_pass
    result=dict(scope="ACTUAL_PRODUCT_NOMINAL_ACCEPTED_TO_STOP_SHADOW_COMPARISON",
        source_sha=source,run_id=run,history_sha256=h.hexdigest(),history_rows=count,
        identity_events=9,heartbeat_count=len(hb),cm_requests=len(requests),cm_responses=len(responses),
        legs=metrics,b_independent_qa="PASS" if b_ok else "NOT_PASS",
        result="NOMINAL_SHADOW_COMPARISON_PASS" if passed else "NOMINAL_SHADOW_COMPARISON_FAIL",
        not_proven=["pre_accept_safety","actual_negative_physics","actual_cancel_stop_on_new_fault","live_authority_switch"],
        motion_authorization="NONE",existing_live_guard="UNCHANGED",safety_equivalence="NOT_PROVEN")
    if projection is not None:
        need(all(v<=projection["contact_counts"].get(t,0) for t,v in prior_row["inputs"]["contact"]["counts"].items()),"ARCH_CONTACT_PROJECTION_HISTORY_COUNT")
        result["contact_projection"]=projection
    if mvp_diagnostic:
        result.update(scope="MVP_OFF_NOMINAL_SHADOW_HISTORY_DIAGNOSTIC_ONLY",result="MVP_OFF_SHADOW_HISTORY_PASS_SCOPE_ONLY" if history_pass else "MVP_OFF_SHADOW_HISTORY_HOLD",product_acceptance=False,owner_acceptance="HOLD",b_independent_qa="NOT_RUN")
    return result

def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","b-qa","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d:
            root,id=intake(a.tar,a.sidecar,d)
            r=audit(root,a.source_sha,a.run_id,js(a.b_qa) if a.b_qa.is_file() else None)|id
    except Exception as exc:
        r=dict(result="NOMINAL_SHADOW_COMPARISON_FAIL",error=type(exc).__name__+":"+str(exc),
            source_sha=a.source_sha,run_id=a.run_id,motion_authorization="NONE",safety_equivalence="NOT_PROVEN")
    a.out.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n");print(json.dumps(r))
    need(r["result"]=="NOMINAL_SHADOW_COMPARISON_PASS","ARCH_SAFETY_LIVE_REVIEW_FAIL")
if __name__=="__main__":main()
