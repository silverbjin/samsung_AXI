"""Actual CI negative review: CM lifecycle inactive while no action dispatched."""
import argparse,gzip,hashlib,json,math,tempfile
from pathlib import Path
from smartdish_e_arch_preaccept import prepared_receipt
from smartdish_e_arch_failure_review import zero_dwell
def need(v,code):
    if not v:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.open()]
def audit(root,source,run):
    p=Path(root)/"session";a=p/"architecture_shadow";s=a/"safety"
    e=js(p/"evidence.json");m=js(p/"moving_progress.json");f=js(p/"first-fault.json")
    inj=js(p/"presend_cm_negative.json");parent=js(a/"preaccept_parent.json");child=js(s/"preaccept_events.json")
    need(e["source_sha"]==source and str(e["run_id"])==run and e["verdict"]=="FAIL" and f["reason"]=="ARCH_PREACCEPT_ADDITIVE_OBSERVATION_FAULT" and f["reason"] in e["first_error"],"CM_NEGATIVE_FIRST_FAULT")
    need(inj["scope"]=="CI_ACTUAL_CM_DEACTIVATE_BEFORE_FIRST_SEND" and inj["facts"]==dict(nav_active=False,goal_count=0,stationary=True) and inj["old_graph"]["cm_active"] is True and inj["response"]["success"] is True,"CM_NEGATIVE_ACTUAL_TRANSITION")
    need(e["navigate_to_pose_goals_sent"]==0 and e["velocity_commands_published"]==0 and m["accepted"]==m["legs"]==m["transfers"]==[] and m["nav_quiescent"] is True and m["preaccept_failure_withdraw_sent"] is True,"CM_NEGATIVE_NO_GOAL")
    events=parent["events"];got=child["events"]
    need(len(events)==len(got)==2 and [x["kind"] for x in events]==["prepare","withdraw"] and all(x==y["event"] and y["ok"] for x,y in zip(events,got)),"CM_NEGATIVE_REQUEST_EVENTS")
    prep,wd=events;proof=wd["failure_closure"];fault=child["first_fault"]
    need(prep["request"]==wd["request"]==inj["request"]==fault["request"] and prep["request"]["leg"]=="TO_TABLE" and prep["loaded_ids"]==wd["loaded_ids"]==[],"CM_NEGATIVE_REQUEST_JOIN")
    need(proof["scope"]=="ABORTED_UNDISPATCHED_REQUEST_NOT_STOP_ACK" and proof["goal_count"]==0 and proof["nav_quiescent"] is True and proof["first_parent_fault"]==parent["decision"]["fault"]==f["context"]["preaccept"]["fault"],"CM_NEGATIVE_FAILURE_CLOSURE")
    need(parent["decision"]["phase"]==child["phase"]=="IDLE" and parent["dispatches"]==parent["handoffs"]==[] and len(parent["withdrawals"])==len(child["withdrawals"])==1 and parent["withdrawals"][0]["transport_sent"] and child["withdrawals"][0]["event"]==wd and child["withdrawals"][0]["first_child_fault"]==fault,"CM_NEGATIVE_WITHDRAW_ORIGIN")
    need(fault["code"]=="E_MOVING_SENSOR_OR_GRAPH" and prep["steady_ns"]<inj["requested_ns"]<=fault["steady_ns"]<=f["steady_ns"]<=wd["steady_ns"] and inj["requested_ns"]<=inj["response"]["received_ns"]<=wd["steady_ns"],"CM_NEGATIVE_CAUSALITY")
    nav=p/"raw_stop/nav_events.jsonl";inbox=js(s/"identity_events.json")
    need((not nav.exists() or not lines(nav)) and js(a/"identity_sent.json")==[] and inbox["event_count"]==0 and inbox["active"] is None,"CM_NEGATIVE_NO_UUID")
    dds=lines(p/"collection_dds.jsonl")
    need(not any(x["topic"] in ("nav_result","nav_cancel_request","nav_cancel_result","dish_transfer_request","capture_request","ai_check_request") for x in dds),"CM_NEGATIVE_NO_SIDE_EFFECT")
    raw=[x for x in lines(p/"raw_stop/odom_full.jsonl") if not x["duplicate"]]
    need(all(x["source_sha"]==source and x["run_id"]==run for x in raw),"CM_NEGATIVE_ODOM_ID")
    moving=[x for x in raw if prep["steady_ns"]<=x["steady_ns"]<=wd["steady_ns"]]
    need(bool(moving) and all(math.hypot(*x["linear"])<=.01 and math.hypot(*x["angular"])<=.02 for x in moving),"CM_NEGATIVE_STATIONARY")
    stop=zero_dwell(raw,max(0,prep["steady_ns"]-1_300_000_000),wd["steady_ns"])
    w=js(s/"writer_receipt.json");rr=js(a/"raw/receipt.json");hr=js(a/"health_receipt.json");proc=js(a/"processes.json")
    need(w["complete"] and w["dropped"]==0 and rr["dropped"]==0 and rr["recorder_integrity"]=="COMPLETE" and hr["error"] is None and not proc["errors"] and all(x["exit"]==0 and not x["forced"] and x["early_exit"] is None for x in proc["children"].values()),"CM_NEGATIVE_WRITERS")
    receipts=lines(a/"prepare_received.jsonl");byseq={q["row"]["health_seq"]:q for q in receipts}
    need(len(receipts)==len(byseq)==hr["prepare_count"]==parent["received"]==child["sent"] and child["lost"]==0,"CM_NEGATIVE_RECEIPTS")
    geom=js(p/"static/geometry.json");h=hashlib.sha256();count=0;seen=set();original=None
    with gzip.open(s/"history.jsonl.gz","rb") as fp:
        for b in fp:
            h.update(b);count+=1;x=json.loads(b)
            need(x["source_sha"]==source and x["run_id"]==run and x["health_seq"]==count and x["identity"] is None,"CM_NEGATIVE_HISTORY_ID")
            v=x.get("preaccept_receipt")
            if v is None:continue
            need(byseq[count]["row"]==v,"CM_NEGATIVE_RAW_JOIN");seen.add(count)
            if count==fault["health_seq"]:
                recompute=prepared_receipt(v["request"]|{"loaded_ids":v["loaded_ids"]},x,geom)
                cm=x["inputs"]["graph"]["cm_lease"]["cm_response"]
                need(x["inputs"]["graph"]["cm_active"] is False and cm["state"]==2 and cm["error"] is None and inj["requested_ns"]<=round(cm["received_s"]*1e9)<=fault["steady_ns"],"CM_NEGATIVE_REAL_INACTIVE_STATE")
                need("E_MOVING_SENSOR_OR_GRAPH" in recompute["faults"] and recompute["faults"]==v["instant_faults"] and v["first_fault"]==fault,"CM_NEGATIVE_RECOMPUTE")
                original=cm
    need(original is not None and seen==set(byseq) and h.hexdigest()==w["logical_sha256"] and count==w["written"],"CM_NEGATIVE_HISTORY_SHA")
    old=[x for x in lines(p/"cm_lifecycle_trace.jsonl") if x["event"]=="response" and x["state"]==2 and x["error"] is None and round(x["received_s"]*1e9)>=inj["requested_ns"]]
    need(e["lifecycle_shutdown"]=={"a04_clearance_lifecycle":"ACK","lifecycle_manager_localization":"ACK","lifecycle_manager_navigation":"ACK"} and e["launch_writer_shutdown"]["all_writers_exited"] and js(Path(root)/"archive_cleanup.json")["clean"],"CM_NEGATIVE_CLEANUP")
    return dict(result="ACTUAL_GAZEBO_CM_INACTIVE_PRESEND_WITHDRAW_PASS",scope="ACTUAL_STATIONARY_CM_LIFECYCLE_NEGATIVE_NOT_MOVING_HAZARD_EQUIVALENCE",source_sha=source,run_id=run,nominal_mission="FAIL_EXPECTED",actual_goals_sent=0,
        actual_cm_state=original,old_cm_inactive_observed=bool(old),raw_stationary=stop,withdrawal_closed=True,first_fault=fault,prepared_receipts=len(receipts),history_rows=count,
        motion_authorization="NONE",existing_live_guard="UNCHANGED",safety_equivalence="NOT_PROVEN",release_status="HOLD")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d:
            root,meta=intake(a.tar,a.sidecar,d);result=audit(root,a.source_sha,a.run_id)|meta
    except Exception as exc:result=dict(result="ACTUAL_GAZEBO_CM_INACTIVE_PRESEND_WITHDRAW_FAIL",error=type(exc).__name__+":"+str(exc),source_sha=a.source_sha,run_id=a.run_id)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n");print(json.dumps(result))
    need(result["result"]=="ACTUAL_GAZEBO_CM_INACTIVE_PRESEND_WITHDRAW_PASS","CM_NEGATIVE_REVIEW_FAIL")
if __name__=="__main__":main()
