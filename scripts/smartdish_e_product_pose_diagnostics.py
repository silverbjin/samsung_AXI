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
    def __init__(self,out,identity):
        self.out=Path(out);self.identity=dict(identity);self.seq=0
        self.raw=(self.out/"pose_dds_received.jsonl").open("x",buffering=65536)
        self.samples=(self.out/"pose_sample_decisions.jsonl").open("x",buffering=65536)
        self.last={};self.counts={};self.closed=False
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
        (self.out/"pose_diagnostics_summary.json").write_text(json.dumps(dict(identity=self.identity,receive_counts=self.counts,events=self.seq,scope="DDS_CALLBACK_NOT_GAZEBO_TRANSPORT"),indent=2)+"\n")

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
