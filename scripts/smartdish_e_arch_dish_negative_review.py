"""Strict negative-only physical dish perturbation and exact stop proof."""
import argparse,gzip,hashlib,json,math,tempfile
from pathlib import Path
from smartdish_e_arch_identity_channel import identity
from smartdish_e_arch_contact_first_review import load_ids_match
from smartdish_e_arch_failure_review import zero_dwell
from smartdish_e_arch_safety_shadow import evaluate
from smartdish_a04_motion import dish_measure
from smartdish_e_arch_dish_negative_probe import NAME,command
REASON="DISH_RELATIVE_POSE_LIMIT"
CANDIDATE="DISH_RELATIVE_POSE_"+NAME
def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.open()]
def bad(v):return v["center_m"]>.015 or v["z_error_m"]>.02 or v["tilt_rad"]>.035 or v["edge_bound_m"]>.27
def audit(root,source,run):
    p=Path(root)/"session";a=p/"architecture_shadow";s=a/"safety"
    e=js(p/"evidence.json");m=js(p/"moving_progress.json");f=js(p/"first-fault.json");inj=js(p/"dish_negative.json")
    need(e["source_sha"]==source and str(e["run_id"])==run and e["verdict"]=="FAIL" and f["reason"]==REASON and REASON in e["first_error"],"DISH_NEGATIVE_FIRST_FAULT")
    need(inj["scope"]=="ACTUAL_CI_GAZEBO_DISH_POSE_PERTURBATION" and inj["command"]==command(inj["loaded_ids"],inj["original_pose"]) and inj["response"]["exit"]==0 and any(x.strip()=="data: true" for x in inj["response"]["stdout"].splitlines()),"DISH_NEGATIVE_SERVICE")
    need(e["navigate_to_pose_goals_sent"]==2 and e["velocity_commands_published"]==0 and m["cancel_drained"] and m["nav_quiescent"] and m["d_failure_terminal"]==["ABORTED",REASON],"DISH_NEGATIVE_CLOSURE")
    nav=lines(p/"raw_stop/nav_events.jsonl");need(len(nav)==6,"DISH_NEGATIVE_NAV_COUNT")
    ac,tr,st=nav[3:];ident=identity(ac)
    need(ident==inj["identity"] and ident["leg"]=="TO_RETURN" and [x["kind"] for x in nav[3:]]==["accepted","terminal","stop_verified"] and all(identity(x)==ident for x in nav[3:]) and tr["terminal_status"]==st["terminal_status"]=="CANCELED","DISH_NEGATIVE_UUID")
    need(ac["steady_ns"]<inj["requested_ns"]<=f["steady_ns"]<tr["steady_ns"]<st["steady_ns"] and inj["displacement_m"]>.35,"DISH_NEGATIVE_TIMELINE")
    dds=lines(p/"collection_dds.jsonl")
    load=[x["body"] for x in dds if x["topic"]=="dish_transfer_result"]
    need(len(load)==1 and load[0]["status"]=="ACK" and load_ids_match(load[0]["entity_ids"],inj["loaded_ids"]),"DISH_NEGATIVE_LOAD_ID")
    for topic in ("nav_cancel_request","nav_cancel_result"):
        q=[x["body"] for x in dds if x["topic"]==topic]
        need(len(q)==1 and all(q[0][k]==ident[k] for k in ("request_id","leg","goal_uuid")),"DISH_NEGATIVE_DDS_CANCEL")
        if topic.endswith("result"):need(q[0]["status"]=="ACK" and q[0]["terminal_status"]=="CANCELED" and q[0]["stop_verified"] is True,"DISH_NEGATIVE_CANCEL_ACK")
    raw=[x for x in lines(p/"raw_stop/odom_full.jsonl") if not x["duplicate"]]
    need(all(x["source_sha"]==source and x["run_id"]==run for x in raw),"DISH_NEGATIVE_RAW_ID")
    before=[x for x in raw if x["steady_ns"]<=ac["steady_ns"]];moving=[x for x in raw if ac["steady_ns"]<=x["steady_ns"]<=inj["requested_ns"]]
    need(bool(before) and len(moving)>=3 and max(math.dist(x["position"][:2],before[-1]["position"][:2]) for x in moving)>.25,"DISH_NEGATIVE_ACTUAL_MOTION")
    stop=zero_dwell(raw,tr["steady_ns"],st["steady_ns"])
    old=[]
    for x in lines(p/"motion_pose.jsonl"):
        if x["phase"]!="e-product_TO_RETURN" or x["entity_ids"]!=inj["loaded_ids"]:continue
        if x["robot_world"]["steady_s"]*1e9<inj["requested_ns"]:continue
        v=dish_measure(x["robot_world"],x["dish_world"][2],2)
        if bad(v):old.append(dict(robot=x["robot_world"],dish=x["dish_world"][2],metric=v))
    need(bool(old),"DISH_NEGATIVE_OLD_RAW_METRIC")
    w=js(s/"writer_receipt.json");proc=js(a/"processes.json");rr=js(a/"raw/receipt.json");inbox=js(s/"identity_events.json")
    need(w["complete"] and w["dropped"]==0 and rr["dropped"]==0 and rr["recorder_integrity"]=="COMPLETE" and not proc["errors"] and all(x["exit"]==0 and not x["forced"] and x["early_exit"] is None for x in proc["children"].values()) and inbox["active"] is None,"DISH_NEGATIVE_INTEGRITY")
    geom=js(p/"static/geometry.json");h=hashlib.sha256();count=0;observed=[];same_origin=[]
    with gzip.open(s/"history.jsonl.gz","rb") as fp:
        for b in fp:
            h.update(b);count+=1;x=json.loads(b)
            need(x["source_sha"]==source and x["run_id"]==run and x["health_seq"]==count,"DISH_NEGATIVE_HISTORY_ID")
            if x["identity"]!=ident:continue
            now=round(x["steady_s"]*1e9)
            if not inj["requested_ns"]<=now<=tr["steady_ns"]:continue
            v=evaluate(x["inputs"],geom,x["steady_s"])["checks"][CANDIDATE]
            need(v==x["verdict"]["checks"][CANDIDATE],"DISH_NEGATIVE_RECOMPUTE")
            if v["status"]=="FAIL":
                need(CANDIDATE in x["candidate_faults"],"DISH_NEGATIVE_CANDIDATE")
                observed.append(dict(health_seq=count,steady_ns=now,metric=v["metric"]))
                for o in old:
                    if o["dish"]["sim_ns"]==x["inputs"]["dishes"][NAME]["sim_ns"] and o["robot"]["sim_ns"]==x["inputs"]["robot"]["sim_ns"]:same_origin.append(count)
    need(bool(observed) and h.hexdigest()==w["logical_sha256"] and count==w["written"],"DISH_NEGATIVE_SHADOW_ACTUAL_METRIC")
    need(e["lifecycle_shutdown"]=={"a04_clearance_lifecycle":"ACK","lifecycle_manager_localization":"ACK","lifecycle_manager_navigation":"ACK"} and e["launch_writer_shutdown"]["all_writers_exited"] and js(Path(root)/"archive_cleanup.json")["clean"],"DISH_NEGATIVE_SHUTDOWN")
    return dict(result="ACTUAL_GAZEBO_DISH_OFFSET_OLD_AND_SHADOW_CANCEL_PASS",scope="ACTUAL_LOADED_DISH_NEGATIVE_ONLY",source_sha=source,run_id=run,nominal_mission="FAIL_EXPECTED",goal_uuid=ident["goal_uuid"],old_metric=old[0]["metric"],shadow_metric=observed[0],same_original_pair_sequences=same_origin,raw_stop=stop,history_rows=count,motion_authorization="NONE",safety_equivalence="PARTIAL_DISH_ONLY",release_status="HOLD")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d:
            root,meta=intake(a.tar,a.sidecar,d);result=audit(root,a.source_sha,a.run_id)|meta
    except Exception as exc:result=dict(result="ACTUAL_GAZEBO_DISH_OFFSET_NEGATIVE_FAIL",error=type(exc).__name__+":"+str(exc),source_sha=a.source_sha,run_id=a.run_id)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n");print(json.dumps(result))
    need(result["result"]=="ACTUAL_GAZEBO_DISH_OFFSET_OLD_AND_SHADOW_CANCEL_PASS","DISH_NEGATIVE_REVIEW_FAIL")
if __name__=="__main__":main()
