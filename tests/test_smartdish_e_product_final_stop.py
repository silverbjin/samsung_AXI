"""Deterministic unit fixtures only, no product authorization or fake ROS."""
import os,sys,textwrap,json,math
from pathlib import Path
from types import SimpleNamespace as NS
from copy import deepcopy
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_robot")]
from smartdish_robot.product_contract import StopMonitor
from smartdish_e_product_final_stop import capture_final_stop,review_final_stop_record

class Rig:
    def __init__(self):
        self.t=10.
        self.phys=NS(stop=StopMonitor(),last_odom_stamp=None,odom_witness=None,callback_error=None)
        for i in range(12):self.phys.stop.observe(i+1,8.0+i*.1,0.,0.)
        self.phys.last_odom_stamp=12
        self.n=12
    def now(self):return self.t
    def sample(self,dt=.1,*,linear=0.,angular=0.,duplicate=False,reverse=False):
        self.t+=dt
        stamp=self.n if duplicate else self.n-1 if reverse else self.n+1
        m=NS(header=NS(stamp=NS(sec=0,nanosec=stamp)),
             twist=NS(twist=NS(linear=NS(x=linear,y=0.,z=0.),angular=NS(x=0.,y=0.,z=angular))))
        if self.phys.odom_witness:self.phys.odom_witness(m,self.t)
        if duplicate:return
        self.phys.last_odom_stamp=stamp
        self.phys.stop.observe(stamp,self.t,abs(linear),abs(angular))
        self.n=stamp

def test_post_plan_boundary_recovers_stale(tmp_path):
    # Execute the actual source boundary block with a deterministic pure monitor.
    # The historical PIN's exact block fails FINAL_STOP_NOT_PROVEN; the new
    # block must spin real-sample-shaped fixtures and record its proof.
    path=Path(os.environ.get("SMARTDISH_E_STOP_BOUNDARY_SOURCE",ROOT/"scripts/smartdish_a04_no_goal.py"))
    src=path.read_text()
    marker="        # E final no-goal boundary:"
    begin=src.index(marker) if marker in src else src.index('        evidence["stationary"]={"odom_count":')
    end=src.index('        evidence["verdict"]="ACTUAL_NO_GOAL_DIAGNOSTIC_COMPLETE"',begin)
    rig=Rig()
    assert not rig.phys.stop.verified(rig.now())
    evidence=dict(source_sha="pin",run_id="run")
    def require(ok,code):
        if not ok:raise RuntimeError(code)
    ns=dict(phys=rig.phys,spin=rig.sample,time=NS(monotonic=rig.now),product_session=lambda:None,
            evidence=evidence,state=dict(odom=12,scan=3,odom_max=0.,cmd_nonzero=0),
            out=tmp_path,save=lambda p,d:p.write_text(json.dumps(d)),require=require)
    exec(compile(textwrap.dedent(src[begin:end]),str(path),"exec"),ns)
    assert evidence["stationary"]["stop_verified"]
    rec=json.loads((tmp_path/"final_post_plan_odom.json").read_text())
    assert "STALE_ODOM" in rec["receipt"]["initial_reasons"]
    assert review_final_stop_record(rec,evidence["final_post_plan_stop"],"pin","run")["dwell_s"]>=1.-1e-9

@pytest.mark.parametrize("mode,expected",[
    ("normal",True),("recover_gap",True),("none",False),("gaps",False),
    ("moving",False),("duplicate",False),("old_only",False),("short",False),("deadline",False)])
def test_bounded_final_gate(mode,expected):
    rig=Rig();receipt={};raw=[];calls=[0]
    def guard():
        calls[0]+=1
        if mode in ("none","old_only"):rig.t+=.1;return
        if mode=="recover_gap" and calls[0]==1:rig.t+=.5;return
        if mode=="short" and calls[0]>10:rig.t+=.1;return
        if mode=="deadline":rig.t+=3.1;return
        rig.sample(.4 if mode=="gaps" else .111 if mode=="short" else .1,
                   linear=.02 if mode=="moving" else 0.,duplicate=mode=="duplicate")
    assert capture_final_stop(rig.phys,guard,receipt,raw,now=rig.now) is expected
    assert rig.phys.odom_witness is None
    assert receipt["outcome"]==("VERIFIED" if expected else "TIMEOUT")
    assert receipt["deadline_s"]-receipt["gate_started_s"]==3.
    if expected:assert receipt["postcheck_dwell_s"]>=1.-1e-9

@pytest.mark.parametrize("mode",["reverse","nan","inf","launch","motion"])
def test_invalid_or_guard_fault(mode):
    rig=Rig();receipt={};raw=[]
    def guard():
        if mode=="launch":raise RuntimeError("LAUNCH_EARLY_EXIT")
        if mode=="motion":raise RuntimeError("NO_GOAL_MOTION_DETECTED")
        rig.sample(reverse=mode=="reverse",linear=float(mode) if mode in ("nan","inf") else 0.)
    with pytest.raises(Exception):capture_final_stop(rig.phys,guard,receipt,raw,now=rig.now)
    assert receipt["outcome"]=="GUARD_FAILED"
    assert rig.phys.odom_witness is None and "guard_error" in receipt

@pytest.mark.parametrize("change",["first","dwell","gap","stamp","twist","identity","duplicate"])
def test_independent_rejects_tampered_raw(change):
    rig=Rig();receipt={};raw=[]
    assert capture_final_stop(rig.phys,rig.sample,receipt,raw,now=rig.now)
    record=dict(source_sha="pin",run_id="run",receipt=deepcopy(receipt),callbacks=deepcopy(raw))
    assert review_final_stop_record(record,receipt,"pin","run")["dwell_s"]>=1.-1e-9
    if change=="first":record["receipt"]["postcheck_first_sample_s"]+=.001
    if change=="dwell":record["receipt"]["postcheck_dwell_s"]+=.001
    if change=="gap":record["callbacks"][5]["received_at"]+=.31
    if change=="stamp":record["callbacks"][5]["sim_ns"]=-1
    if change=="twist":record["callbacks"][5]["twist"][0]=.03
    if change=="identity":record["source_sha"]="wrong"
    if change=="duplicate":record["callbacks"][5]["duplicate"]=True
    with pytest.raises(ValueError):review_final_stop_record(record,record["receipt"],"pin","run")

def queued_fixture():
    rig=Rig();receipt={};raw=[]
    assert capture_final_stop(rig.phys,rig.sample,receipt,raw,now=rig.now)
    p=dict(sim_ns=12,received_at=9.95,duplicate=True,twist=[0.]*6)
    raw.insert(0,p);receipt["odom_trace_count"]=len(raw)
    return dict(source_sha="pin",run_id="run",receipt=receipt,callbacks=raw)
def test_queue_prefix_excluded_from_dwell():
    rec=queued_fixture()
    with pytest.raises(ValueError,match="E_FINAL_STOP_SAMPLE"):
        review_final_stop_record(rec,rec["receipt"],"pin","run")
    v=review_final_stop_record(rec,rec["receipt"],"pin","run",queued_originals=True)
    assert v["pre_gate_callbacks_excluded"]==1 and v["post_gate_callbacks"]==len(rec["callbacks"])-1
    assert v["dwell_s"]>=1.-1e-9
@pytest.mark.parametrize("change",["stale","reverse","nonfinite","post_gate_motion","short"])
def test_queue_prefix_does_not_weaken_stop(change):
    rec=queued_fixture();rows=rec["callbacks"];r=rec["receipt"]
    if change=="stale":rows[0]["received_at"]=9.
    if change=="reverse":rows[0]["sim_ns"]=13
    if change=="nonfinite":rows[0]["twist"][0]=float("nan")
    if change=="post_gate_motion":rows[2]["twist"][0]=.03
    if change=="short":rows.pop(1);r["odom_trace_count"]=len(rows)
    with pytest.raises(ValueError):review_final_stop_record(rec,r,"pin","run",queued_originals=True)
