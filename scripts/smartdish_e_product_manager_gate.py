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


def wait_postcheck_stop(stop,guard,receipt,raw,*,now=time.monotonic):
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
            # Clip the monitor's actual continuous zero tail to a real
            # nonduplicate callback at/after the gate, never to a virtual time.
            first=None
            if stop.start is not None and stop.last_at is not None:
                lower=max(stop.start,start)
                first=next((v["received_at"] for v in raw if not v["duplicate"]
                            and lower<=v["received_at"]<=stop.last_at),None)
            fresh_dwell=0. if first is None else stop.last_at-first
            receipt["postcheck_first_sample_s"]=first
            receipt["postcheck_dwell_s"]=fresh_dwell
            if t<=deadline and row["verified"] and first is not None and fresh_dwell+1e-9>=stop.dwell:
                receipt["outcome"]="VERIFIED";return True
            if stop.invalid:
                receipt["outcome"]="INVALID";return False
        receipt["outcome"]="TIMEOUT";return False
    except BaseException:
        receipt["outcome"]="GUARD_FAILED";raise
    finally:
        receipt["elapsed_s"]=now()-start
        receipt["final"]=stop_snapshot(stop,now())


def explicit_navigation_start(discovery,probe_inactive,startup,guard,receipt,*,deadline,now=time.monotonic):
    """Exactly one manager-owned STARTUP after stable graph/base observations.
    Discovery is evidence of graph visibility, not of remote client matching.
    Never retry an ambiguous state-changing call.
    """
    stable=None;previous=None;receipt["discovery_changes"]=[];receipt["startup_calls"]=0
    receipt["budget_deadline_s"]=deadline
    receipt["outcome"]="DISCOVERY_PENDING"
    while now()<deadline:
        guard()
        flags=dict(discovery());t=now()
        row=dict(steady_s=t,flags=flags)
        receipt["discovery_last"]=row
        if flags!=previous:
            receipt["discovery_changes"].append(row);previous=flags
        if flags and all(v is True for v in flags.values()):
            if stable is None:stable=t
            if t<=deadline and t-stable>=1.:
                receipt["discovery_dwell_s"]=t-stable;break
        else:stable=None
    else:
        receipt["outcome"]="DISCOVERY_TIMEOUT"
        raise RuntimeError("E_NAV_STARTUP_DISCOVERY_TIMEOUT")
    receipt["outcome"]="INACTIVE_PROBE"
    remaining=deadline-now()
    if remaining<=0:raise RuntimeError("E_NAV_STARTUP_BUDGET")
    row=dict(probe_inactive(min(8.,remaining)));receipt["before_start"]=row
    guard()
    if row.get("status")!="RESPONSE" or row.get("success") is not False:
        receipt["outcome"]="INACTIVE_UNPROVEN"
        raise RuntimeError("E_NAV_STARTUP_INACTIVE_UNPROVEN")
    remaining=deadline-now()
    if remaining<=0:raise RuntimeError("E_NAV_STARTUP_BUDGET")
    receipt["outcome"]="STARTUP_PENDING";receipt["startup_calls"]=1
    row=dict(startup(min(90.,remaining)));receipt["startup_response"]=row
    guard()
    if row.get("status")!="RESPONSE" or row.get("success") is not True or now()>deadline:
        receipt["outcome"]="STARTUP_UNPROVEN"
        raise RuntimeError("E_NAV_STARTUP_RESPONSE_UNPROVEN")
    receipt["outcome"]="STARTUP_ACK"
    return True


def explicit_localization_start(discovery,probe_inactive,startup,guard,receipt,*,deadline,now=time.monotonic):
    """P3-only: one manager-owned STARTUP; no retry of uncertain mutations.
    Uses the same stable discovery and response gates as navigation and shares
    its original aggregate startup deadline. No safety thresholds change.
    """
    receipt["policy"]="P3_EXPLICIT_LOCALIZATION_STARTUP_ONCE"
    return explicit_navigation_start(discovery,probe_inactive,startup,guard,receipt,deadline=deadline,now=now)
