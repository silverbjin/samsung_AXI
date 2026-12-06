#!/usr/bin/env python3
"""Independent actual Odom cross-receiver review, no DDS participants or motion.

Compare native raw recorder CDR and original STOP Monitor callbacks by full
Odom witness fields, within the same simulation-time windows. No publisher
completeness claim: neither receiver is an independent publication witness.
"""
import argparse,collections,hashlib,json,math,pathlib
from smartdish_e_rtf80_spool import records
from smartdish_mvp_i5_full_owner_review import verify_archive,need,sha
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
def js(p):return json.loads(p.read_text())
def key(stamp,frame,child,linear,angular,position,orientation):
    vals=tuple(linear)+tuple(angular)+tuple(position)+tuple(orientation)
    need(type(stamp) is int and stamp>=0 and len(vals)==13 and all(type(v) in (int,float) and math.isfinite(v) for v in vals),"ODOM_VALUE")
    return (stamp,frame,child,*vals)
def from_row(v):
    return key(v["sim_ns"],v["frame_id"],v["child_frame_id"],v["linear"],v["angular"],v["position"],v["orientation"])
def from_msg(m):
    def xyz(x):return (x.x,x.y,x.z)
    p=m.pose.pose;tw=m.twist.twist;q=p.orientation
    return key(m.header.stamp.sec*1000000000+m.header.stamp.nanosec,m.header.frame_id,m.child_frame_id,xyz(tw.linear),xyz(tw.angular),xyz(p.position),(q.x,q.y,q.z,q.w))
def compare_rows(native,stop):
    a,b=collections.Counter(native),collections.Counter(stop)
    only_native=a-b;only_stop=b-a
    return dict(native_count=sum(a.values()),stop_count=sum(b.values()),common=sum((a&b).values()),
        native_only=sum(only_native.values()),stop_only=sum(only_stop.values()),
        native_only_first_stamp_ns=min((k[0] for k in only_native),default=None),
        stop_only_first_stamp_ns=min((k[0] for k in only_stop),default=None),
        exact=bool(a) and a==b,scope="ODOM_HEADER_TWIST_POSE_FIELDS_NOT_FULL_CDR_OR_PUBLISHER_DENOMINATOR")
class SpoolParts:
    """Read original split bytes in order without rebuilding a large file."""
    def __init__(self,paths):
        self.paths=iter(paths);self.f=None;self.digest=hashlib.sha256();self.total=0
    def __enter__(self):return self
    def __exit__(self,*args):
        if self.f:self.f.close()
    def read(self,n):
        chunks=[];left=n
        while left:
            if self.f is None:
                p=next(self.paths,None)
                if p is None:break
                self.f=p.open("rb")
            b=self.f.read(left)
            if not b:
                self.f.close();self.f=None;continue
            chunks.append(b);left-=len(b)
        out=b"".join(chunks);self.digest.update(out);self.total+=len(out)
        return out
def inspect(root,archive,sidecar,review,source,run,*,formal_bqa=None):
    from rclpy.serialization import deserialize_message
    from nav_msgs.msg import Odometry
    root=pathlib.Path(root);s=root/"session";raw=s/"architecture_shadow/raw";stop=s/"raw_stop";safe=s/"architecture_shadow/safety";n=safe/"native_ingress"
    e=js(s/"evidence.json");m=e["moving"];q=js(s/"mvp_stop_odom_ingress_receipt.json")
    if formal_bqa is None:
        route_ok=review["review"]=="PASS_DIAGNOSTIC_PHASE_JOIN"
    else:
        from smartdish_e_product_mode import OWNER_OFF_QA,OWNER_OFF_SCOPE,OWNER_OFF_VERDICT
        from smartdish_mvp_off_acceptance_qa import formal
        need(formal(e) and e["scope"]==OWNER_OFF_SCOPE and e["verdict"]==OWNER_OFF_VERDICT
             and e["first_error"] is None and e["ai_enabled"] is False
             and formal_bqa["verdict"]==OWNER_OFF_QA
             and formal_bqa["source_sha"]==source and formal_bqa["run_id"]==run
             and formal_bqa["formal_2ms"]["expected_step_ns"]==2000000
             and formal_bqa["archive"]["tar_sha256"]==review["archive_sha256"]
             and formal_bqa["raw_stop"]==review["raw_stop_review"],"FORMAL_B_ID")
        route_ok=True
    rec=js(raw/"native_receipt.json");native=js(n/"native.json");term=js(safe/"native_terminal.json");pump=js(n/"pump_receipt.json");g=js(s/"i5_dds_boundary.json");cons=js(s/"mvp_odom_consumption_receipt.json");manifest=js(stop/"odom_manifest.json")
    need(all(x["source_sha"]==source and str(x["run_id"])==run for x in (e,rec,term,g,manifest,review)),"ACTUAL_ID")
    paths=[s/"evidence.json",s/"mvp_stop_odom_ingress_receipt.json",s/"mvp_odom_consumption_receipt.json",s/"i5_dds_boundary.json",raw/"native_receipt.json",stop/"odom_manifest.json",stop/"odom_full.jsonl",stop/"nav_events.jsonl",n/"native.json",n/"pump_receipt.json",safe/"native_terminal.json"]
    if (raw/"raw.spool").is_file():
        parts=[raw/"raw.spool"];part_manifest=None
    else:
        pm=raw/"spool_parts/manifest.json";part_manifest=js(pm)
        need(part_manifest["scope"]=="LOSSLESS_NATIVE_SPOOL_PARTS" and part_manifest["spool_sha256"]==rec["spool_sha256"],"PARTS_ID")
        pieces=part_manifest["pieces"]
        need(bool(pieces) and all(x["file"]==f"part-{i:04d}.bin" for i,x in enumerate(pieces)),"PARTS_ORDER")
        parts=[pm.parent/x["file"] for x in pieces]
        need(all(p.stat().st_size==x["size"] for p,x in zip(parts,pieces)) and sum(x["size"] for x in pieces)==part_manifest["total_bytes"],"PARTS_SIZE")
        paths.append(pm)
    h,hashes=verify_archive(root,archive,sidecar,paths+parts)
    need(h==review["archive_sha256"] and manifest["odom_sha256"]==hashes["session/raw_stop/odom_full.jsonl"] and manifest["nav_sha256"]==hashes["session/raw_stop/nav_events.jsonl"],"ARCHIVE_JOIN")
    if part_manifest is not None:
        need(all(hashes[p.relative_to(root).as_posix()]==x["sha256"] for p,x in zip(parts,pieces)),"PARTS_HASH")
    else:need(hashes[parts[0].relative_to(root).as_posix()]==rec["spool_sha256"],"SPOOL_HASH")
    rows=[json.loads(l) for l in (stop/"odom_full.jsonl").read_text().splitlines()]
    events=[json.loads(l) for l in (stop/"nav_events.jsonl").read_text().splitlines()]
    need(len(rows)==manifest["odom_callbacks"] and len(events)==manifest["nav_events"] and all(x["source_sha"]==source and str(x["run_id"])==run for x in rows+events),"STOP_ID")
    need(all(x["seq"]==i for i,x in enumerate(rows,1)) and all(x["seq"]==i for i,x in enumerate(events,1)),"STOP_SEQUENCE")
    phase=review.get("phases",{});windows={k:(v["lo"],v["hi"]) for k,v in phase.items() if k in LEGS and "lo" in v and "hi" in v}
    a={k:[] for k in windows};b={k:[] for k in windows};topic_count=collections.Counter()
    for v in rows:
        for k,(lo,hi) in windows.items():
            if lo<=v["sim_ns"]<=hi:b[k].append(from_row(v))
    with SpoolParts(parts) as f:
        for _,t,typ,payload,at in records(f,rec["written"]):
            topic_count[t]+=1
            if t!="/odom":continue
            need(typ=="nav_msgs/msg/Odometry","ODOM_CDR_TYPE")
            v=from_msg(deserialize_message(payload,Odometry))
            for k,(lo,hi) in windows.items():
                if lo<=v[0]<=hi:a[k].append(v)
        need(f.digest.hexdigest()==rec["spool_sha256"],"REASSEMBLED_SPOOL_HASH")
        if part_manifest is not None:need(f.total==part_manifest["total_bytes"],"REASSEMBLED_SPOOL_SIZE")
    cross={k:compare_rows(a[k],b[k]) for k in windows}
    graph_ok=False
    for z in g["snapshots"]:
        if z.get("stage")!="PRE_ARM_AFTER_STARTUP_READY":continue
        t=z["topics"]["/odom"];p=t["publishers"];sub=[x for x in t["subscribers"] if x["node"]=="smartdish_mvp_stop_odom_ingress"]
        graph_ok=len(p)==1 and p[0]["qos"]["reliability"]=="RELIABLE" and len(sub)==1 and sub[0]["qos"]["reliability"]=="RELIABLE" and z["stop_odom_matched_count"]==1
    trace=q.get("dds_boundary",{})
    checks=dict(reliable_graph=graph_ok,stop_zero_loss=q["reported_lost"]==0 and q["error"] is None and q["overflow_rejected"]==0 and q["discarded_after_fault"]==0 and q["callback_accounting_exact"] and q["thread_joined"],stop_take_callback=trace.get("takes")==trace.get("callbacks")==q["received"] and trace.get("unmatched")==0,native_zero_events=native["status"]=="COMPLETE" and native["qos_events"]==0 and native["received"]==native["committed"]==term["accepted"] and term["error"] is None and term["fault"] is None and pump["error"] is None,raw_spool_lossless=rec["complete"] and rec["writer_stopped"] and rec["received"]==rec["written"] and rec["dropped"]==0,critical_topics_present=all(topic_count[t]>0 for t in ("/clock","/odom","/scan")),route_complete=route_ok and len(events)==9 and e["navigate_to_pose_goals_sent"]==3 and e["velocity_commands_published"]==0 and m["nav_quiescent"] is True and len(m["legs"])==3 and all(x["status"]=="SUCCEEDED" for x in m["legs"]),stop_audit=bool(review.get("raw_stop_review")) and review["raw_stop_review"].get("verdict")=="RAW_STOP_DWELL_REPLAY_PASS",cross_receiver_exact=set(cross)==set(LEGS) and all(x["exact"] for x in cross.values()))
    return dict(scope="D03_ACTUAL_DDS_CROSS_RECEIVER_REVIEW" if formal_bqa is None else "FORMAL_OFF_ACTUAL_DDS_CROSS_RECEIVER_REVIEW",source_sha=source,run_id=run,archive_sha256=h,raw_hashes=hashes,checks=checks,cross=cross,topic_counts=dict(topic_count),stop_odom={k:q.get(k) for k in ("requested_reliability","received","drained","pending","reported_lost","max_depth","overflow_rejected","discarded_after_fault","error")},native=native,consumption=cons,first_error=e.get("first_error"),publisher_denominator="NOT_MEASURED",root_cause="UNPROVEN",decision=("ONE_RUN_DDS_SCOPE_PASS_PENDING_REPEAT" if formal_bqa is None else "FORMAL_OFF_DDS_SCOPE_PASS") if all(checks.values()) else "HOLD_DDS_CROSS_REVIEW",product_acceptance=False)
CHECKS={"reliable_graph","stop_zero_loss","stop_take_callback","native_zero_events","raw_spool_lossless","critical_topics_present","route_complete","stop_audit","cross_receiver_exact"}
def repeat_decision(first,first_terminal,second,second_terminal):
    """Bounded mitigation only: two independently sealed full actual runs."""
    def good(x,t):
        contact=t.get("bullet_comparison",{}).get("contact",{}).get("TO_RETURN",{})
        physical=t.get("bullet_comparison",{}).get("strict_physics",{}).get("strict_result",{})
        return (x.get("scope")=="D03_ACTUAL_DDS_CROSS_RECEIVER_REVIEW" and x.get("decision")=="ONE_RUN_DDS_SCOPE_PASS_PENDING_REPEAT"
            and set(x.get("checks",{}))==CHECKS and all(v is True for v in x["checks"].values())
            and all(x.get(k)==t.get(k) for k in ("source_sha","run_id","archive_sha256"))
            and x.get("first_error") is None and t.get("first_error") is None
            and t.get("review")=="PASS_DIAGNOSTIC_PHASE_JOIN" and t.get("terminal",{}).get("exit_code")==0
            and x.get("stop_odom",{}).get("requested_reliability")=="RELIABLE"
            and 0<=x.get("consumption",{}).get("max_guard_age_s",1)<=.3
            and x.get("consumption",{}).get("guard_checks",0)>0
            and physical.get("pass") is True and contact.get("samples",0)>0 and contact.get("samples")==contact.get("support_connected_samples")
            and x.get("publisher_denominator")=="NOT_MEASURED")
    ok=good(first,first_terminal) and good(second,second_terminal) and first["run_id"]!=second["run_id"] and first["archive_sha256"]!=second["archive_sha256"]
    return dict(scope="D04_TWO_ACTUAL_OWNER_GUI_BULLET_RELIABLE_STOP_LOCALHOST_ONLY",
        decision="MITIGATION_VALIDATED" if ok else "HOLD",root_cause="UNPROVEN",
        first_run=first.get("run_id"),repeat_run=second.get("run_id"),
        first_archive_sha256=first.get("archive_sha256"),repeat_archive_sha256=second.get("archive_sha256"),
        publisher_denominator="NOT_MEASURED",product_acceptance=False,physical_acceptance="HOLD_FORMAL")
def main():
    p=argparse.ArgumentParser()
    for k in ("root","archive","sidecar","review","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--source",required=True);p.add_argument("--run",required=True);a=p.parse_args()
    result=inspect(a.root,a.archive,a.sidecar,js(a.review),a.source,a.run)
    with a.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(result,allow_nan=False))
if __name__=="__main__":main()
