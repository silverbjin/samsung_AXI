"""E-only final no-goal boundary. Actual Odom, same monitor, bounded wait."""
import math
import time
from smartdish_e_product_manager_gate import stop_snapshot, wait_postcheck_stop

MAX_TRACE=4096
POLICY="E_FINAL_POST_PLAN_ACTUAL_STOP_V1"

def reasons(snapshot):
    out=[]
    if snapshot["invalid"]:out.append("INVALID_EPOCH")
    if snapshot["last_at"] is None:out.append("NO_ODOM")
    elif not 0<=snapshot["age_s"]<=.3:out.append("STALE_ODOM")
    if snapshot["start"] is None:out.append("NO_CONTINUOUS_ZERO_TAIL")
    elif snapshot["continuous_s"] is None or snapshot["continuous_s"]+1e-9<1.:out.append("SHORT_DWELL")
    return out

def capture_final_stop(phys,guard,receipt,raw,*,now=time.monotonic):
    """Record original callback arguments before the real PhysicalOperations monitor.
    The existing guard must spin the executor and enforce NO_GOAL invariants.
    Never reset the monitor or turn a stale receipt into an authorization.
    """
    receipt["policy"]=POLICY
    previous=phys.odom_witness
    def witness(m,received):
        if len(raw)>=MAX_TRACE:raise ValueError("E_FINAL_STOP_TRACE_OVERFLOW")
        stamp=m.header.stamp.sec*10**9+m.header.stamp.nanosec
        v=m.twist.twist.linear;w=m.twist.twist.angular
        values=[v.x,v.y,v.z,w.x,w.y,w.z]
        raw.append(dict(sim_ns=stamp,received_at=received,duplicate=stamp==phys.last_odom_stamp,
                        twist=[x if math.isfinite(x) else repr(x) for x in values]))
        if not math.isfinite(received) or not all(math.isfinite(x) for x in values):
            raise ValueError("E_FINAL_STOP_NONFINITE_ODOM")
        if previous is not None:previous(m,received)
    phys.odom_witness=witness
    try:
        return wait_postcheck_stop(phys.stop,guard,receipt,raw,now=now)
    except BaseException as exc:
        receipt["guard_error"]=repr(exc)
        raise
    finally:
        phys.odom_witness=previous
        receipt["odom_trace_count"]=len(raw)
        if "initial" in receipt:receipt["initial_reasons"]=reasons(receipt["initial"])
        if "final" in receipt:receipt["final_reasons"]=reasons(receipt["final"])
        receipt["callback_error"]=getattr(phys,"callback_error",None)

def review_final_stop_record(record,expected,source,run,*,queued_originals=False):
    """Independent raw arithmetic, deliberately never calls StopMonitor or wait helper."""
    def need(ok,code):
        if not ok:raise ValueError(code)
    r=record["receipt"];rows=record["callbacks"]
    need(record["source_sha"]==source and record["run_id"]==run and r==expected
         and r["policy"]==POLICY and r["outcome"]=="VERIFIED" and r["callback_error"] is None
         and r["odom_trace_count"]==len(rows) and 0<len(rows)<=MAX_TRACE,"E_FINAL_STOP_ID")
    gate=r["gate_started_s"];deadline=r["deadline_s"];checked=r["last"]["steady_s"]
    need(all(math.isfinite(v) for v in (gate,deadline,checked)) and abs(deadline-gate-3.)<=1e-9
         and gate<=checked<=deadline,"E_FINAL_STOP_BUDGET")
    # Only the admitted original-callback queue can contain a pre-gate
    # receive timestamp consumed after witness installation. Keep all rows
    # and validate their order; never count the prefix toward post-gate dwell.
    need(type(queued_originals) is bool,"E_FINAL_STOP_QUEUE_SCOPE")
    first=last=last_stamp=None
    prior_t=prior_stamp=None
    prefix=0
    if queued_originals:
        init=r["initial"]
        need(init["steady_s"]==gate and init["invalid"] is False,"E_FINAL_STOP_QUEUE_INITIAL")
    for row in rows:
        t=row["received_at"];stamp=row["sim_ns"];v=row["twist"]
        need(type(stamp) is int and stamp>=0 and math.isfinite(t) and t<=checked
             and len(v)==6 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in v),"E_FINAL_STOP_SAMPLE")
        if queued_originals:
            need(prior_t is None or (t>=prior_t and (stamp==prior_stamp if row["duplicate"] else t>prior_t and stamp>prior_stamp)),"E_FINAL_STOP_QUEUE_ORDER")
            prior_t,prior_stamp=t,stamp
            if t<gate:
                need(last is None and gate-t<=.3 and
                     (init["last_at"] is None or t>=init["last_at"]) and
                     (init["last_stamp"] is None or (stamp==init["last_stamp"] if row["duplicate"] else stamp>init["last_stamp"])),"E_FINAL_STOP_QUEUE_PREFIX")
                prefix+=1
                continue
        else:need(gate<=t,"E_FINAL_STOP_SAMPLE")
        if row["duplicate"]:
            need(last_stamp is None or stamp==last_stamp,"E_FINAL_STOP_DUPLICATE")
            continue
        need(last is None or (t>last and stamp>last_stamp),"E_FINAL_STOP_ORDER")
        if last is not None and t-last>.3:first=None
        if math.hypot(*v[:3])<=.01 and math.hypot(*v[3:])<=.02:
            if first is None:first=t
        else:first=None
        last=t;last_stamp=stamp
    need(first is not None and last is not None,"E_FINAL_STOP_MISSING")
    dwell=last-first
    need(dwell+1e-9>=1. and 0<=checked-last<=.3 and r["postcheck_first_sample_s"]==first
         and abs(dwell-r["postcheck_dwell_s"])<=1e-6 and r["last"]["last_at"]==last
         and r["last"]["last_stamp"]==last_stamp and r["last"]["verified"] is True
         and r["last"]["invalid"] is False and r["last"]["max_gap_s"]==.3
         and r["last"]["required_dwell_s"]==1.,"E_FINAL_STOP_RAW_UNPROVEN")
    result=dict(policy=POLICY,dwell_s=dwell,odom_callbacks=len(rows),last_stamp=last_stamp)
    if queued_originals:result.update(queued_originals=True,pre_gate_callbacks_excluded=prefix,post_gate_callbacks=len(rows)-prefix)
    return result
