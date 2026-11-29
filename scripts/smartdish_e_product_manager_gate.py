"""E product startup-only read-only manager probe. No SHUTDOWN retry."""
import time

def ready(row):
    return row.get("status")=="RESPONSE" and row.get("success") is True and row.get("manage_service_ready") is True

def retry_manager(probe,guard,*,now=time.monotonic):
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
    final=dict(attempts[-1]) if attempts else {"status":"TIMEOUT","manage_service_ready":False}
    final.update(attempts=attempts,attempt_count=len(attempts),total_elapsed_s=now()-start)
    return final
