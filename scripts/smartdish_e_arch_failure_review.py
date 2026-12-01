"""Strict RED-only actual Odom failure agreement and exact cancellation audit.
Never emits a nominal product PASS or replaces strict B QA.
"""
import argparse,collections,gzip,hashlib,json,math,tempfile
from pathlib import Path
from smartdish_e_arch_identity_channel import identity,heartbeat_state

def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.open()]
def zero_dwell(rows,terminal,stop):
    selected=[];previous=None
    for r in rows:
        t=r["steady_ns"]
        if t<terminal:continue
        if t>stop:break
        if previous is not None and (t<=previous["steady_ns"] or r["sim_ns"]<=previous["sim_ns"]):
            raise ValueError("RED_ODOM_ORDER")
        if previous is not None and t-previous["steady_ns"]>300_000_000:selected=[]
        previous=r
        if math.hypot(*r["linear"])<=.01 and math.hypot(*r["angular"])<=.02:selected.append(r)
        else:selected=[]
    need(len(selected)>=2 and selected[-1]["steady_ns"]-selected[0]["steady_ns"]>=1_000_000_000 and 0<=stop-selected[-1]["steady_ns"]<=300_000_000,"RED_STOP_DWELL")
    return dict(dwell_s=(selected[-1]["steady_ns"]-selected[0]["steady_ns"])/1e9,samples=len(selected))
def audit(root,source,run):
    p=Path(root)/"session";a=p/"architecture_shadow";s=a/"safety"
    e=js(p/"evidence.json");f=js(p/"first-fault.json");m=js(p/"moving_progress.json")
    t=f["steady_ns"];ctx=f["context"]
    need(e["source_sha"]==source and str(e["run_id"])==run and e["verdict"]=="FAIL","RED_SOURCE")
    need(f["reason"]=="E_MOVING_SENSOR_OR_GRAPH" and ctx["source_sha"]==source and str(ctx["run_id"])==run and ctx["graph_ok"] and ctx["scan_age_s"]<=.8 and ctx["odom_age_s"]>.3,"RED_FIRST_ODOM_PREDICATE")
    need(e["navigate_to_pose_goals_sent"]==2 and m["cancel_drained"] and m["nav_quiescent"] and m["d_failure_terminal"]==["ABORTED","E_MOVING_SENSOR_OR_GRAPH"],"RED_CANCEL_DRAIN")
    nav=lines(p/"raw_stop/nav_events.jsonl");sent=js(a/"identity_sent.json");inbox=js(s/"identity_events.json")
    need(len(nav)==len(sent)==len(inbox["rows"])==inbox["event_count"]==6 and inbox["first_fault"] is None and inbox["active"] is None,"RED_EVENTS")
    for i,(n,v,h) in enumerate(zip(nav,sent,inbox["rows"]),1):
        need(n["seq"]==v["seq"]==i and n["source_sha"]==source and n["run_id"]==run and h["event"]==v and h["status"]=="ACK" and 0<=h["received_ns"]-v["steady_ns"]<=300_000_000,"RED_ID_ACK")
        need({k:x for k,x in n.items() if k!="profile"}=={k:x for k,x in v.items() if k!="loaded_ids"},"RED_ID_ORIGINAL")
    for i,leg,status in [(0,"TO_TABLE","SUCCEEDED"),(3,"TO_RETURN","CANCELED")]:
        q=nav[i:i+3];need([x["kind"] for x in q]==["accepted","terminal","stop_verified"] and all(x["leg"]==leg and identity(x)==identity(q[0]) for x in q) and q[1]["terminal_status"]==q[2]["terminal_status"]==status and q[0]["steady_ns"]<q[1]["steady_ns"]<q[2]["steady_ns"],"RED_LIFECYCLE")
    ac,tr,st=nav[3:];ident=identity(ac);need(ac["steady_ns"]<=t<tr["steady_ns"],"RED_FAULT_WINDOW")
    rr=lines(p/"collection_dds.jsonl")
    for topic in ("nav_cancel_request","nav_cancel_result"):
        q=[x["body"] for x in rr if x["topic"]==topic];need(len(q)==1 and all(q[0][k]==ident[k] for k in ("request_id","leg","goal_uuid")),"RED_CANCEL_DDS_ID")
        if topic.endswith("result"):need(q[0]["status"]=="ACK" and q[0]["terminal_status"]=="CANCELED" and q[0]["stop_verified"] is True,"RED_CANCEL_ACK")
    dwell=zero_dwell(lines(p/"raw_stop/odom_full.jsonl"),tr["steady_ns"],st["steady_ns"])
    writer=js(s/"writer_receipt.json");proc=js(a/"processes.json");raw=js(a/"raw/receipt.json")
    need(writer["complete"] and writer["dropped"]==0 and raw["recorder_integrity"]=="COMPLETE" and raw["dropped"]==0 and not proc["errors"] and all(v["exit"]==0 and v["early_exit"] is None and not v["forced"] for v in proc["children"].values()),"RED_PROCESS_INTEGRITY")
    h=hashlib.sha256();count=0;match=[];faults=collections.Counter()
    with gzip.open(s/"history.jsonl.gz","rb") as f:
        for b in f:
            h.update(b);row=json.loads(b);count+=1
            need(row["source_sha"]==source and row["run_id"]==run and row["health_seq"]==count and row["motion_authorization"]=="NONE","RED_SAMPLE_ID")
            if row["identity"] is None:continue
            faults.update(row["candidate_faults"])
            if row["identity"]==ident and "ODOM_FRESHNESS" in row["candidate_faults"]:
                match.append(row)
    need(h.hexdigest()==writer["logical_sha256"] and count==writer["written"] and len(match)==1,"RED_HISTORY")
    v=match[0];ts=round(v["steady_s"]*1e9);od=v["verdict"]["checks"]["ODOM_FRESHNESS"];need(0<=t-ts<=300_000_000 and od["status"]=="FAIL" and od["metric"]>.3,"RED_SHADOW_AGREEMENT")
    need(v["verdict"]["checks"]["ACTUAL_VELOCITY_LIMIT"]["status"]=="MISSING","RED_NO_SPEED_FALSE_CLAIM")
    need(e["lifecycle_shutdown"]=={"a04_clearance_lifecycle":"ACK","lifecycle_manager_localization":"ACK","lifecycle_manager_navigation":"ACK"} and e["launch_writer_shutdown"]["all_writers_exited"],"RED_SHUTDOWN")
    hb=lines(a/"health_received.jsonl");hr=js(a/"health_receipt.json");hs=js(s/"heartbeat_sent.json");prev=0
    need(len(hb)==hr["count"]==hs["sent"] and hs["lost"]==0 and not hr["error"],"RED_HEARTBEAT")
    for q in hb:
        row=q["row"];need(row["identity"] in [identity(nav[0]),ident] and heartbeat_state(row,source,run,row["identity"],q["received_ns"],prev)==q["status"]=="FRESH_SHADOW","RED_HEARTBEAT_ID")
        prev=row["health_seq"]
    return dict(scope="ACTUAL_FAILED_MISSION_ODOM_AGREEMENT_ONLY",source_sha=source,run_id=run,
        existing_first_odom_age_s=ctx["odom_age_s"],shadow_odom_age_s=od["metric"],shadow_lead_ns=t-ts,
        goal_uuid=ident["goal_uuid"],actual_terminal="CANCELED",fault_to_terminal_s=(tr["steady_ns"]-t)/1e9,
        fault_to_stop_s=(st["steady_ns"]-t)/1e9,raw_stop=dwell,shadow_faults=dict(faults),
        history_rows=count,heartbeat_count=len(hb),raw_received=raw["received"],nominal_mission="FAIL",
        result="ACTUAL_ODOM_FAULT_AGREEMENT_AND_EXISTING_CANCEL_PROVEN",safety_equivalence="NOT_PROVEN",
        motion_authorization="NONE",release_status="HOLD")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,receipt=intake(a.tar,a.sidecar,d);result=audit(root,a.source_sha,a.run_id)|receipt
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
