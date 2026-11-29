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
