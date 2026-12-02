"""E bounded idempotent pause retry and independent starvation QA (no ROS imports)."""
import math,time

def verified_pause(attempt,alive):
    # pause:true is idempotent; never retry lifecycle manager SHUTDOWN.
    # An ACK and observed clock quiescence must coexist in one actual attempt.
    attempts=[]
    for _ in range(2):
        if not alive():break
        start=time.monotonic()
        row=dict(attempt())
        row["started_s"]=start;row["ended_s"]=time.monotonic()
        attempts.append(row)
        if row.get("paused") is True and row.get("clock_quiescent") is True and alive():
            return row|{"attempts":attempts}
    row=attempts[-1] if attempts else {"reason":"already_exited"}
    return row|{"paused":False,"attempts":attempts}

def review_blocked_gate(record,sensor,delays):
    """Accept observed starvation, not merely injected sleep or a reported timeout."""
    def need(ok):
        if not ok:raise RuntimeError("E_STRESS_BLOCK_NOT_OBSERVED")
    d=record["receipt"];begin=d["gate_started_s"];end=d["final"]["steady_s"]
    need(d["outcome"]=="TIMEOUT" and 0<=d["postcheck_dwell_s"]<1 and
         not d["final"]["verified"] and 3<=end-begin<=3.6 and
         abs(d["deadline_s"]-begin-3.)<1e-6)
    need(len(delays)>=3 and all(x["requested_s"]==.45 and begin<=x["start_s"]<=x["end_s"]<=end and x["end_s"]-x["start_s"]>=.45 for x in delays)
         and all(b["start_s"]>=a["end_s"] for a,b in zip(delays,delays[1:])))
    source=[x for x in sensor if x["topic"]=="odom" and begin<=x["steady_ns"]/1e9<=end]
    need(len(source)>=3 and len({x["sim_ns"] for x in source})>=3 and
         all(b["steady_ns"]>=a["steady_ns"] and b["sim_ns"]>=a["sim_ns"] for a,b in zip(source,source[1:])))
    need(sum(any(x["start_s"]<=r["steady_ns"]/1e9<=x["end_s"] for r in source) for x in delays)>=3)
    unique=[x for x in record["callbacks"] if not x["duplicate"]]
    need(all(begin<=x["received_at"]<=end and math.isfinite(x["received_at"]) for x in unique))
    need(all(b["received_at"]>a["received_at"] and b["sim_ns"]>a["sim_ns"] for a,b in zip(unique,unique[1:])))
    # Include the original pre-gate last callback and the observed end boundary.
    # With zero/one callback, a pairwise-only calculation misses starvation.
    anchor=d["initial"]["last_at"]
    need(anchor is not None and anchor<=begin)
    ts=[anchor]+[x["received_at"] for x in unique]+[end]
    gaps=[b-a for a,b in zip(ts,ts[1:])]
    need(max(gaps)>.3 and len(unique)<len(source))
    observed={x["sim_ns"] for x in sensor if x["topic"]=="odom" and anchor-.3<=x["steady_ns"]/1e9<=end}
    need(all(x["sim_ns"] in observed for x in unique))
    last=unique[-1]["received_at"] if unique else anchor
    need(abs(d["final"]["last_at"]-last)<1e-6 and abs(d["final"]["age_s"]-(end-last))<1e-6)
    return dict(product_gaps_s=gaps,product_unique=len(unique),independent_unique=len({x["sim_ns"] for x in source}),final_age_s=d["final"]["age_s"],observed_delay_intervals=sum(any(x["start_s"]<=r["steady_ns"]/1e9<=x["end_s"] for r in source) for x in delays))
