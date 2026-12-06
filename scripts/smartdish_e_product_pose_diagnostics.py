"""Read-only E pose observations. No interpolation, restamping or safety overrides."""
import json, os, time
from pathlib import Path

def stamp(message):
    if message is None:return None
    h=message.header.stamp
    return h.sec*10**9+h.nanosec

def first_fault(out,reason,context):
    """First failure wins; an atomic hard link never overwrites existing evidence."""
    out=Path(out);dest=out/"first-fault.json";tmp=out/(".first-fault-"+str(os.getpid())+".tmp")
    if dest.exists():return False
    try:
        with tmp.open("x") as f:
            json.dump(dict(reason=str(reason),steady_ns=time.monotonic_ns(),wall_ns=time.time_ns(),context=context),f,allow_nan=False)
            f.write("\n");f.flush()
        try:os.link(tmp,dest)
        except FileExistsError:return False
        return True
    finally:tmp.unlink(missing_ok=True)

class PoseDiagnostics:
    def __init__(self,out,identity,*,compact_waits=False):
        self.out=Path(out);self.identity=dict(identity);self.seq=0
        self.raw=(self.out/"pose_dds_received.jsonl").open("x",buffering=65536)
        self.samples=(self.out/"pose_sample_decisions.jsonl").open("x",buffering=65536)
        self.last={};self.counts={};self.closed=False
        self.wait_key=None;self.wait_at_ns=0;self.coalesced_waits=0
        if type(compact_waits) is not bool:raise ValueError("MVP_POSE_COMPACT_TYPE")
        self.compact_waits=compact_waits;self.compact_wait_counts={}
    def write(self,f,row):
        self.seq+=1
        f.write(json.dumps(dict(seq=self.seq,steady_ns=time.monotonic_ns(),**row),allow_nan=False,separators=(",",":"))+"\n")
    def receive(self,pose,phase,active):
        key=pose["name"];prior=self.last.get(key);delta=None if prior is None else pose["sim_ns"]-prior
        status="FIRST" if delta is None else "NEW" if delta>0 else "DUPLICATE" if delta==0 else "REORDER"
        self.counts[status]=self.counts.get(status,0)+1
        self.write(self.raw,dict(phase=phase,active=active,pose=pose,previous_stamp_ns=prior,source_delta_ns=delta,disposition=status))
        if prior is None or pose["sim_ns"]>prior:self.last[key]=pose["sim_ns"]
    def decision(self,reason,context):
        # Preserve every raw callback, adopted sample and fault. Only repeated
        # polling of the same unresolved original is coalesced, never a new pose.
        if self.compact_waits and reason in ("DISH_QUEUE_WAIT","DISH_SKEW_WAIT","DISH_WAIT","TF_WAIT"):
            self.compact_wait_counts[reason]=self.compact_wait_counts.get(reason,0)+1
            return
        if reason.endswith("_WAIT"):
            robot=context.get("robot") or {}
            latest=context.get("latest_raw") or {}
            key=(reason,context.get("phase"),robot.get("sim_ns"),latest.get("sim_ns"))
            now=time.monotonic_ns()
            if key==self.wait_key and now-self.wait_at_ns<20_000_000:
                self.coalesced_waits+=1
                return
            self.wait_key=key;self.wait_at_ns=now
        else:self.wait_key=None
        self.write(self.samples,dict(decision=reason,context=context))
    def fault(self,reason,context):
        # Save the exact fault sample before any cleanup. Buffered observations
        # flush after failure, without adding an fsync on every live sample.
        first_fault(self.out,reason,self.identity|context)
        self.decision("FAULT",context|{"reason":reason})
        self.raw.flush();self.samples.flush()
    def close(self):
        if self.closed:return
        self.raw.close();self.samples.close();self.closed=True
        summary=dict(identity=self.identity,receive_counts=self.counts,events=self.seq,coalesced_duplicate_wait_polls=self.coalesced_waits,scope="DDS_CALLBACK_NOT_GAZEBO_TRANSPORT")
        if self.compact_waits:summary.update(compact_wait_counts=self.compact_wait_counts,compact_scope="WAIT_DETAIL_OMITTED_ORIGINAL_ADOPTED_FAULT_RETAINED")
        (self.out/"pose_diagnostics_summary.json").write_text(json.dumps(summary,indent=2)+"\n")

def transport_summary(path):
    """Passive Gazebo transport subscriber, not publisher-send receipt."""
    import csv
    counts={};errors=[];previous={};max_gaps={}
    with Path(path).open() as f:
        rows=csv.DictReader(f,delimiter="\t")
        if rows.fieldnames!=["topic_model","pose_name","pose_stamp_ns","vector_stamp_ns","receive_steady_ns","x","y","z","qx","qy","qz","qw"]:
            raise ValueError("TRANSPORT_HEADER")
        for row in rows:
            if None in row or None in row.values():
                errors.append(str(row.get("topic_model")));continue
            name=row["topic_model"]
            if row["pose_name"].split("::")[-1].split("/")[-1]!=name:continue
            stamp=int(row["pose_stamp_ns"])
            counts[name]=counts.get(name,0)+1
            if stamp<=0:errors.append("INVALID_POSE_STAMP");continue
            if name in previous:
                delta=stamp-previous[name]
                if delta<0:errors.append("TRANSPORT_REORDER:"+name)
                max_gaps[name]=max(max_gaps.get(name,0),delta)
            previous[name]=stamp
    return dict(scope="PASSIVE_GAZEBO_TRANSPORT_RECEIVE_NOT_SOURCE_SEND",counts=counts,robot_rows=counts.get("waffle_pi",0),max_pose_header_gaps_ns=max_gaps,errors=errors[:100])

def review_pose_path(session):
    """Join exact received headers and numeric coordinates offline, never interpolate."""
    import csv,math
    from collections import defaultdict
    root=Path(session);tap={};dds={};active=defaultdict(set);adopted=defaultdict(list)
    def key(v):return v["name"],v["sim_ns"]
    def values(v):return tuple(v["xyz"]+v["q"])
    def add(rows,k,v):
        if not all(math.isfinite(x) for x in v):raise ValueError("E_POSE_JOIN_NONFINITE")
        if k in rows and rows[k]!=v:raise ValueError("E_POSE_JOIN_CONFLICT")
        rows[k]=v
    with (root/"ecm_pose_transport.tsv").open() as f:
        for row in csv.DictReader(f,delimiter="\t"):
            if None in row or None in row.values():raise ValueError("E_POSE_TAP_TRUNCATED")
            name=row["topic_model"]
            if row["pose_name"].split("::")[-1].split("/")[-1]!=name:continue
            add(tap,(name,int(row["pose_stamp_ns"])),tuple(float(row[k]) for k in ("x","y","z","qx","qy","qz","qw")))
    with (root/"pose_dds_received.jsonl").open() as f:
        for line in f:
            row=json.loads(line);v=row["pose"];k=key(v)
            add(dds,k,values(v))
            if row["active"]:active[(row["phase"],v["name"])].add(k[1])
    with (root/"motion_pose.jsonl").open() as f:
        for line in f:
            row=json.loads(line)
            for v in [row["robot_world"],*row["dish_world"]]:
                k=key(v);actual=values(v)
                if k not in dds or dds[k]!=actual or k not in tap or tap[k]!=actual:
                    raise ValueError("E_ADOPTED_POSE_ORIGIN_MISMATCH:"+str(k))
                adopted[(row["phase"],v["name"])].append(k[1])
    if not adopted:raise ValueError("E_NO_ADOPTED_POSES")
    def gap(stamps):return max((b-a for a,b in zip(stamps,stamps[1:])),default=0)
    phases={}
    for (phase,name),stamps in adopted.items():
        if any(b<=a for a,b in zip(stamps,stamps[1:])) or gap(stamps)>250_000_000:raise ValueError("E_ADOPTED_POSE_GAP")
        received=active[(phase,name)]
        visible={stamp for model,stamp in tap if model==name and min(stamps)<=stamp<=max(stamps)}
        interval_dds={stamp for model,stamp in dds if model==name and min(stamps)<=stamp<=max(stamps)}
        phases.setdefault(phase,{})[name]=dict(adopted=len(stamps),active_dds=len(received),max_adopted_gap_ns=gap(stamps),
            max_dds_gap_ns=gap(sorted(interval_dds)),tap_only=len(visible-interval_dds),dds_only=len(interval_dds-visible),
            dds_not_adopted=len(interval_dds-set(stamps)),exact_adopted_join=len(stamps))
    return dict(scope="EXACT_HEADER_COORDINATE_JOIN_PASSIVE_TAP_DDS_ADOPTED",unique_tap=len(tap),unique_dds=len(dds),phases=phases)

def review_rejoins(session,windows):
    """Prove each omitted unmatched robot is bracket-impossible at decision time.
    Check actual raw origins, ordered receipts, and subsequent real adoption.
    """
    from collections import defaultdict
    root=Path(session)
    def rows(n):return [json.loads(x) for x in (root/n).open()]
    raw=rows("pose_dds_received.jsonl");decisions=rows("pose_sample_decisions.jsonl");motion=rows("motion_pose.jsonl")
    def need(ok):
        if not ok:raise ValueError("E_POSE_REJOIN_RAW")
    by_phase=defaultdict(list)
    for x in motion:by_phase[x["phase"]].append(x)
    counts=defaultdict(int);seen=set()
    for x in decisions:
        if x["decision"]!="ORIGINAL_BRACKET_REJOIN":continue
        c=x["context"];phase=c["phase"];p=c["rejoin"];t=p["decision_steady_s"]
        need(phase=="e-product_TO_RETURN" and p["skew_limit_ns"]==50_000_000 and p["gap_limit_ns"]==250_000_000)
        available=defaultdict(list)
        for a in raw:
            if a["seq"]<x["seq"]:available[a["pose"]["name"]].append(a["pose"])
        rr=by_phase[phase];anchor=next((a for a in rr if a["robot_world"]["sim_ns"]==p["anchor_ns"]),None)
        nxt=p["next_robot"];following=next((a for a in rr if a["robot_world"]["sim_ns"]>p["anchor_ns"]),None)
        need(anchor is not None and following is not None and following["robot_world"]==nxt)
        need(0<nxt["sim_ns"]-p["anchor_ns"]<=250_000_000 and 0<=t-nxt["steady_s"]<=.5)
        previous={a["name"]:a["sim_ns"] for a in anchor["dish_world"]}
        need(len(following["dish_world"])==3 and all(abs(a["sim_ns"]-nxt["sim_ns"])<=50_000_000 and 0<a["sim_ns"]-previous[a["name"]]<=250_000_000 for a in following["dish_world"]))
        for a in p["next_dishes"]:
            need(a in available[a["name"]] and 0<=t-a["steady_s"]<=.5 and abs(a["sim_ns"]-nxt["sim_ns"])<=50_000_000 and 0<a["sim_ns"]-previous[a["name"]]<=250_000_000)
        need(nxt in available[nxt["name"]] and len(p["next_dishes"])==3 and p["discarded"])
        discarded=[a["robot"]["sim_ns"] for a in p["discarded"]]
        need(discarded==sorted(set(discarded)) and all(p["anchor_ns"]<v<nxt["sim_ns"] for v in discarded))
        for a in p["discarded"]:
            r=a["robot"];key=(phase,r["sim_ns"])
            need(key not in seen and r in available[r["name"]] and 0<=t-r["steady_s"]<=.5 and a["missing_frontiers"])
            for frontier in a["missing_frontiers"]:
                n=frontier["name"];need(n in previous and frontier in available[n] and frontier["sim_ns"]>r["sim_ns"]+50_000_000)
                need(not any(y["sim_ns"]>previous[n] and abs(y["sim_ns"]-r["sim_ns"])<=50_000_000 for y in available[n]))
            seen.add(key);counts[phase]+=1
    need(all(v.get("rejoined_robot",0)==counts[k] for k,v in windows.items()))
    return dict(scope="RAW_ORIGINAL_BRACKET_REJOIN",counts=dict(counts),skew_limit_ns=50000000,gap_limit_ns=250000000)
