"""E product startup-only read-only manager probe. No SHUTDOWN retry."""
import time

def ready(row):
    return row.get("status")=="RESPONSE" and row.get("success") is True and row.get("manage_service_ready") is True

def retry_manager(probe,guard,*,now=time.monotonic,between=None):
    """At most 3 read-only probes, each <=8 s and total <=24 s of probe budget.
    The guard is invoked even after a successful response and must raise on unsafe motion.
    No inference from node states alone, no mutation of Nav2.
    """
    start=now();deadline=start+24.;attempts=[]
    for _ in range(3):
        guard()
        remaining=deadline-now()
        if remaining<=0:break
        row=dict(probe(min(8.,remaining)))
        attempts.append(row)
        guard()
        if ready(row):break
        # Explicit remote failure/exception is not a readiness proof. Retry
        # only read-only transient discovery, pending response or inactive state.
        if row.get("status") not in ("TIMEOUT","SERVICE_NOT_READY","RESPONSE"):break
        if between is not None and len(attempts)<3:
            remaining=deadline-now()
            if remaining>0:between(min(1.,remaining))
    final=dict(attempts[-1]) if attempts else {"status":"TIMEOUT","manage_service_ready":False}
    final.update(attempts=attempts,attempt_count=len(attempts),total_elapsed_s=now()-start)
    return final

def manager_then_nodes(managers,probe_managers,probe_node,names,guard):
    """Avoid external GetState flooding during manager-owned startup transitions."""
    probe_managers()
    guard()
    if not managers or not all(ready(v) for v in managers.values()):
        raise RuntimeError("MANAGER_STARTUP_RESPONSE_NOT_READY")
    result={}
    for name in names:
        guard()
        result[name]=probe_node(name)
    guard()
    if not all(v=="active" for v in result.values()):
        raise RuntimeError("E_MANAGER_POSTCHECK_INACTIVE")
    return result


def stop_snapshot(stop,now):
    """Report the actual StopMonitor state; no reconstruction of missing callbacks."""
    age=None if stop.last_at is None else now-stop.last_at
    dwell=None if stop.start is None or stop.last_at is None else stop.last_at-stop.start
    return dict(steady_s=now,last_stamp=stop.last_stamp,last_at=stop.last_at,
                start=stop.start,age_s=age,continuous_s=dwell,invalid=stop.invalid,
                max_gap_s=stop.max_gap,required_dwell_s=stop.dwell,
                verified=stop.verified(now))


def wait_postcheck_stop(stop,guard,receipt,*,now=time.monotonic):
    """E startup only: prove a new post-manager zero tail before any planning.
    No reset, synthetic sample, re-stamp, changed freshness, or motion authorization.
    Guard must spin the real executor and enforce the existing no-goal invariants.
    """
    start=now();deadline=start+3.
    receipt.update(gate_started_s=start,deadline_s=deadline,
                   initial=stop_snapshot(stop,start),outcome="PENDING")
    try:
        while now()<deadline:
            guard()
            t=now();row=stop_snapshot(stop,t)
            receipt["last"]=row
            fresh_dwell=0. if stop.start is None or stop.last_at is None else max(
                0.,stop.last_at-max(stop.start,start))
            receipt["postcheck_dwell_s"]=fresh_dwell
            if t<=deadline and row["verified"] and fresh_dwell+1e-9>=stop.dwell:
                receipt["outcome"]="VERIFIED";return True
            if stop.invalid:
                receipt["outcome"]="INVALID";return False
        receipt["outcome"]="TIMEOUT";return False
    except BaseException:
        receipt["outcome"]="GUARD_FAILED";raise
    finally:
        receipt["elapsed_s"]=now()-start
        receipt["final"]=stop_snapshot(stop,now())
