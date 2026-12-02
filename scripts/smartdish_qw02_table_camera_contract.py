"""R08 phase trace contract; 640x480 qualification, historical 320x280 review."""
import re
from dataclasses import dataclass
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
def need(ok,code):
    if not ok:raise ValueError("QW02_R08_"+code)
def stamp(v):
    need(type(v) is int and v>0,"STAMP")
    return v
def digest(v):
    return isinstance(v,str) and re.fullmatch("[0-9a-f]{64}",v) is not None
@dataclass(frozen=True)
class LoadWindow:
    request_id:str
    transfer_id:str
    stack_id:str
    arrival_uuid:str
    arrival_stop_ns:int
    load_start_ns:int
    load_event_ns:int
    return_start_ns:int
    def verify(self):
        need(all(isinstance(v,str) and v for v in (self.request_id,self.transfer_id,self.stack_id,self.arrival_uuid)),"IDENTITY")
        a,b,c,d=map(stamp,(self.arrival_stop_ns,self.load_start_ns,self.load_event_ns,self.return_start_ns))
        need(a<=b<=c<d,"LOAD_ORDER")
        return self
def trigger_allowed(*,phase,destination,at_table,stop_verified,nav_active,transfer_verified):
    return (phase in ("LOADING","CAPTURING") and destination=="T03" and at_table is True
            and stop_verified is True and nav_active is False and transfer_verified is True)
def review(window,legs,triggers,frames,monitor,*,resolution=(640,480)):
    """Inputs must be independently recorded originals, not reconstructed phase labels.
    monitor certifies continuous image observation, including no-frame intervals;
    integration must provide real observer receipt and verify its source hash.
    """
    need(resolution in ((640,480),(320,280)),"RESOLUTION_POLICY")
    width,height=resolution
    window.verify()
    need([x["leg"] for x in legs]==list(LEGS),"LEGS")
    prev=0
    for x in legs:
        a,b=stamp(x["start_sim_ns"]),stamp(x["end_sim_ns"])
        need(prev<a<b and x["status"]=="SUCCEEDED" and x["stop_verified"] is True and x["request_id"]==window.request_id,"NAV")
        prev=b
    need(legs[0]["goal_uuid"]==window.arrival_uuid and legs[0]["end_sim_ns"]<=window.arrival_stop_ns and legs[1]["start_sim_ns"]==window.return_start_ns,"NAV_BINDING")
    need(monitor["complete"] is True and monitor["drops"]==0 and digest(monitor["raw_trace_sha256"]),"MONITOR")
    need(stamp(monitor["start_sim_ns"])<=legs[0]["start_sim_ns"] and stamp(monitor["end_sim_ns"])>=legs[-1]["end_sim_ns"],"COVERAGE")
    need(monitor["trigger_count"]==len(triggers) and monitor["frame_count"]==len(frames) and len(triggers)==len(frames)>0,"COUNTS")
    by={}
    last=0
    for t in triggers:
        ts=stamp(t["sim_ns"])
        need(window.load_start_ns<=ts<window.return_start_ns and ts>last,"TRIGGER_WINDOW")
        need(trigger_allowed(phase=t["phase"],destination=t["destination"],at_table=t["at_table"],stop_verified=t["stop_verified"],nav_active=t["nav_active"],transfer_verified=t["transfer_verified"]),"TRIGGER_ADMISSION")
        need(all(t[k]==getattr(window,k) for k in ("request_id","transfer_id","stack_id","arrival_uuid")),"TRIGGER_ID")
        need(isinstance(t["trigger_id"],str) and t["trigger_id"] and t["trigger_id"] not in by,"TRIGGER_DUPLICATE")
        by[t["trigger_id"]]=ts;last=ts
    seen=set();last=0;fresh=0
    for f in frames:
        ts=stamp(f["sim_ns"]);tid=f["trigger_id"]
        need(tid in by and tid not in seen and by[tid]<ts<window.return_start_ns and ts>last,"FRAME_WINDOW_OR_DUPLICATE")
        need(f["frame_id"]=="smartdish_tray_optical" and (f["width"],f["height"],f["bytes"])==(width,height,width*height*3) and digest(f["rgb_sha256"]),"FRAME")
        need(not any(x["start_sim_ns"]<=ts<=x["end_sim_ns"] for x in legs),"FRAME_DURING_NAV")
        seen.add(tid);last=ts;fresh+=int(ts>window.load_event_ns)
    need(fresh>=1,"NO_FRESH_POST_LOAD")
    return dict(scope="PHASE_TRACE_CONTRACT_ONLY",triggers=len(triggers),frames=len(frames),post_load_frames=fresh,nav_frames=0,width=width,height=height,product_acceptance=False)
