"""Independent negative-only actual Gazebo observer-loss cancellation audit.
Never turns a failed product mission into nominal B or release PASS.
"""
import argparse,gzip,hashlib,json,math,tempfile
from pathlib import Path
from smartdish_e_arch_identity_channel import identity,heartbeat_state
from smartdish_e_arch_failure_review import zero_dwell
REASON="ARCH_ADDITIVE_REQUIRED_SAFETY_OBSERVER_FAULT"
def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.open()]
def good_old(row,at=None):
    age=(at-row["observed_ns"])/1e9 if at is not None else 0.
    return (0<=age<=.3 and row["existing_motion_gate_and_witness_returned"] is True and row["graph_ok"] is True
        and row["graph"]["cm_active"] is True and [x["name"] for x in row["graph"]["cmd_vel"]]==["collision_monitor"]
        and [x["name"] for x in row["graph"]["cmd_vel_smoothed"]]==["velocity_smoother"]
        and len(row["graph"]["clock"])==1 and 0<=row["scan_age_s"] and row["scan_age_s"]+age<=.8 and 0<=row["odom_age_s"] and row["odom_age_s"]+age<=.3)
def one(rows,code):
    need(len(rows)==1,code);return rows[0]
def audit(root,source,run):
    p=Path(root)/"session";a=p/"architecture_shadow";s=a/"safety"
    e=js(p/"evidence.json");f=js(p/"first-fault.json");m=js(p/"moving_progress.json");ctx=f["context"];online=js(a/"online_health.json")
    need(e["source_sha"]==source and str(e["run_id"])==run and e["verdict"]=="FAIL" and f["reason"]==REASON and REASON in e["first_error"] and ctx["source_sha"]==source and str(ctx["run_id"])==run,"ADDITIVE_FIRST_FAULT")
    need(e["navigate_to_pose_goals_sent"]==1 and e["velocity_commands_published"]==0 and m["cancel_drained"] and m["nav_quiescent"] and m["d_failure_terminal"]==["ABORTED",REASON],"ADDITIVE_FAIL_CLOSED")
    inj=online["injection"];fault=online["decision"]["fault"]
    need(inj==ctx["injection"] and fault==ctx["online_decision"]["fault"] and inj["kind"]=="SIGTERM_SAFETY_CHILD_ONLY" and fault["reason"]=="ARCH_HEALTH_HEARTBEAT_EXPIRED" and inj["displacement_m"]>.25 and good_old(inj["old_guard"],inj["steady_ns"]) and good_old(ctx["old_guard"],fault["steady_ns"]),"ADDITIVE_INJECTION_OR_OLD_GUARD")
    need(inj["pre_fault_health"]["status"]=="FRESH_SHADOW_ONLY" and inj["pre_fault_health"]["fault"] is None and online["overflow"] is False,"ADDITIVE_PRE_FAULT_HEALTH")
    nav=lines(p/"raw_stop/nav_events.jsonl")
    need(len(nav)==3 and [x["kind"] for x in nav]==["accepted","terminal","stop_verified"],"ADDITIVE_NAV_EVENTS")
    ac,tr,st=nav;ident=identity(ac)
    need(ident==inj["identity"]==fault["identity"]==inj["pre_fault_health"]["identity"] and ident["leg"]=="TO_TABLE" and ident["source_sha"]==source and ident["run_id"]==run and all(identity(x)==ident for x in nav) and tr["terminal_status"]==st["terminal_status"]=="CANCELED","ADDITIVE_EXACT_UUID")
    need(ac["steady_ns"]<inj["steady_ns"]<=fault["steady_ns"]<=f["steady_ns"]<tr["steady_ns"]<st["steady_ns"],"ADDITIVE_TIMELINE")
    need(online["decision"]["identity"] is None and len(online["events"])==3 and all(x["accepted"] for x in online["events"]),"ADDITIVE_GATE_CLOSED")
    parent=js(a/"identity_sent.json")
    need(len(parent)==3 and [x["event"] for x in online["events"]]==parent,"ADDITIVE_PARENT_ID")
    for n,v in zip(nav,parent):need({k:x for k,x in n.items() if k!="profile"}=={k:x for k,x in v.items() if k!="loaded_ids"},"ADDITIVE_ORIGINAL_ID")
    dds=lines(p/"collection_dds.jsonl")
    for topic in ("nav_cancel_request","nav_cancel_result"):
        q=one([x["body"] for x in dds if x["topic"]==topic],"ADDITIVE_DDS_"+topic)
        need(all(q[k]==ident[k] for k in ("request_id","leg","goal_uuid")),"ADDITIVE_DDS_ID")
        if topic=="nav_cancel_request":need(q["reason"]==REASON,"ADDITIVE_DDS_REASON")
        else:need(q["status"]=="ACK" and q["terminal_status"]=="CANCELED" and q["stop_verified"] is True,"ADDITIVE_DDS_ACK")
    need(not any(x["topic"] in ("dish_transfer_request","capture_request","ai_check_request") for x in dds),"ADDITIVE_POST_FAULT_SIDE_EFFECT")
    raw=[x for x in lines(p/"raw_stop/odom_full.jsonl") if not x["duplicate"]]
    need(all(x["source_sha"]==source and x["run_id"]==run for x in raw),"ADDITIVE_RAW_ID")
    before=[x for x in raw if x["steady_ns"]<=ac["steady_ns"]]
    moving=[x for x in raw if ac["steady_ns"]<=x["steady_ns"]<=inj["steady_ns"]]
    need(bool(before) and len(moving)>=3 and ac["steady_ns"]-before[-1]["steady_ns"]<=300_000_000,"ADDITIVE_MOTION_WINDOW")
    displacement=max(math.dist(x["position"][:2],before[-1]["position"][:2]) for x in moving)
    need(displacement>.25 and any(math.hypot(*x["linear"])>.01 for x in moving),"ADDITIVE_ACTUAL_MOVEMENT")
    stop=zero_dwell(raw,tr["steady_ns"],st["steady_ns"])
    hbs=lines(a/"health_received.jsonl");hr=js(a/"health_receipt.json");hs=js(s/"heartbeat_sent.json")
    need(len(hbs)==hr["count"]==hs["sent"]>0 and hs["lost"]==0 and hr["error"] is None and not hs["latched_safety_faults"],"ADDITIVE_HEARTBEAT_RECEIPT")
    prev=0
    for h in hbs:
        row=h["row"]
        need(heartbeat_state(row,source,run,ident,h["received_ns"],prev)==h["status"]=="FRESH_SHADOW" and not row["candidate_faults"],"ADDITIVE_HEALTH_ORIGIN")
        prev=row["health_seq"]
    last=online["last_consumed"];need(last==hbs[-1],"ADDITIVE_LAST_HEARTBEAT")
    expiry=fault["steady_ns"]-last["row"]["steady_ns"]
    need(expiry>300_000_000 and last["row"]["steady_ns"]<=fault["steady_ns"],"ADDITIVE_EXPIRY_BOUND")
    proc=js(a/"processes.json");tf=proc["children"]["tf"];rec=proc["children"]["recorder"];inbox=js(s/"identity_events.json");w=js(s/"writer_receipt.json");rr=js(a/"raw/receipt.json")
    need(tf["pid"]==inj["pid"] and tf["early_exit"]==tf["exit"]==1 and not tf["forced"] and rec["early_exit"] is None and rec["exit"]==0 and not rec["forced"],"ADDITIVE_EXPECTED_CHILD_EXIT")
    need(inbox["event_count"]==1 and inbox["active"]==ident and inbox["first_fault"] is None and w["complete"] and w["dropped"]==0 and rr["recorder_integrity"]=="COMPLETE" and rr["dropped"]==0,"ADDITIVE_EXPECTED_UNCLOSED_CHILD")
    h=hashlib.sha256();count=0;seen=set();by_seq={x["row"]["health_seq"]:x["row"] for x in hbs}
    with gzip.open(s/"history.jsonl.gz","rb") as fp:
        for b in fp:
            h.update(b);count+=1;x=json.loads(b)
            need(x["health_seq"]==count and x["source_sha"]==source and x["run_id"]==run,"ADDITIVE_HISTORY_ID")
            if count in by_seq:
                q=by_seq[count]
                need(x["identity"]==ident and q["steady_ns"]==round(x["steady_s"]*1e9) and q["candidate_faults"]==x["candidate_faults"]==[],"ADDITIVE_HISTORY_HEARTBEAT_JOIN");seen.add(count)
    need(h.hexdigest()==w["logical_sha256"] and count==w["written"] and seen==set(by_seq),"ADDITIVE_HISTORY_SHA")
    need(e["lifecycle_shutdown"]=={"a04_clearance_lifecycle":"ACK","lifecycle_manager_localization":"ACK","lifecycle_manager_navigation":"ACK"} and e["launch_writer_shutdown"]["all_writers_exited"] and js(Path(root)/"archive_cleanup.json")["clean"],"ADDITIVE_CLEAN_SHUTDOWN")
    motion=lines(p/"motion_pose.jsonl")
    need(len(motion)>=5 and all(x["clearance_m"]>.05 and x["robot_tilt_rad"]<=.05 and x["registration_error_m"]<=.10 and x["odom_linear_mps"]<=.25 and x["odom_angular_radps"]<=.70 for x in motion),"ADDITIVE_EXISTING_WITNESS")
    return dict(scope="ACTUAL_GAZEBO_OBSERVER_LOSS_ADDITIVE_CANCEL_ONLY",source_sha=source,run_id=run,
        nominal_mission="FAIL_EXPECTED",b_nominal_qa="NOT_APPLICABLE_NEGATIVE_CASE_NOT_WAIVED",release_status="HOLD",
        result="ACTUAL_GAZEBO_ADDITIVE_OBSERVER_LOSS_CANCEL_PASS",goal_uuid=ident["goal_uuid"],actual_terminal="CANCELED",
        displacement_m=displacement,expiry_age_ms=expiry/1e6,injection_to_fault_ms=(fault["steady_ns"]-inj["steady_ns"])/1e6,
        fault_to_terminal_ms=(tr["steady_ns"]-f["steady_ns"])/1e6,raw_stop=stop,old_guard_at_injection=inj["old_guard"],old_guard_at_fault=ctx["old_guard"],
        actual_child_exit=tf["exit"],heartbeat_count=len(hbs),history_rows=count,raw_recorder_rows=rr["written"],motion_samples=len(motion),
        existing_live_guard="UNCHANGED",motion_authorization="NONE",safety_equivalence="NOT_PROVEN")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d:
            root,receipt=intake(a.tar,a.sidecar,d);result=audit(root,a.source_sha,a.run_id)|receipt
    except Exception as exc:
        result=dict(result="ACTUAL_GAZEBO_ADDITIVE_OBSERVER_LOSS_CANCEL_FAIL",error=type(exc).__name__+":"+str(exc),source_sha=a.source_sha,run_id=a.run_id,release_status="HOLD")
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n");print(json.dumps(result))
    need(result["result"]=="ACTUAL_GAZEBO_ADDITIVE_OBSERVER_LOSS_CANCEL_PASS","ADDITIVE_INDEPENDENT_REVIEW_FAIL")
if __name__=="__main__":main()
