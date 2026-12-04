"""Replay P2 source/state identity, raw hashes, physics and scheduler coverage."""
import argparse
import json
import math
from pathlib import Path
import re
import statistics

from smartdish_qw_to_return_p1_review import digest, need, review
from smartdish_qw_to_return_p2_schedstat import delta, IDENTITY

EXPECT=(
    ("PROBE_OVERHEAD",("METERED_LOADED","CONTROL_LOADED","CONTROL_LOADED","METERED_LOADED")),
    ("POSE_TRANSPORT_EFFECT",("NO_POSE_TRANSPORT_LOADED","METERED_LOADED","METERED_LOADED","NO_POSE_TRANSPORT_LOADED")),
)

def sched_series(rows,lo,hi):
    need(5<=len(rows)<=128 and all(x["end_steady_ns"]>=x["start_steady_ns"]
         for x in rows) and all(a["end_steady_ns"]<b["start_steady_ns"]
         for a,b in zip(rows,rows[1:])),"P2_SERIES_COVERAGE")
    selected=[x for x in rows if lo<=x["start_steady_ns"]<=x["end_steady_ns"]<=hi]
    need(len(selected)>=4,"P2_SERIES_WINDOW")
    runtime=wait=rt_count=wait_count=0
    for a,b in zip(selected,selected[1:]):
        old={tuple(r[k] for k in IDENTITY):r for r in a["rows"]}
        need(len(old)==len(a["rows"]),"P2_THREAD_DUPLICATE")
        for row in b["rows"]:
            key=tuple(row[k] for k in IDENTITY)
            change=delta(old[key],row) if key in old else None
            if change is None:continue
            rt_count+=1
            runtime+=change["runtime_ns"]
            if change["runqueue_wait_ns"] is not None:
                wait_count+=1
                wait+=change["runqueue_wait_ns"]
    return dict(scope="STABLE_PID_TID_ONLY_NOT_SOLVER_TIME",
                status="SAMPLED" if rt_count else "UNKNOWN",
                available_deltas=rt_count,runqueue_deltas=wait_count,
                runtime_ns_same_identity_lower_bound=runtime if rt_count else None,
                runqueue_wait_ns_same_identity_lower_bound=wait if wait_count else None,
                collector_wall_max_ns=max(x["end_steady_ns"]-x["start_steady_ns"] for x in rows),
                samples_in_window=len(selected),
                partial_procfs=any(x["truncated"] or x["unavailable"] for x in rows))

def main():
    cli=argparse.ArgumentParser();cli.add_argument("root",type=Path)
    cli.add_argument("--source",required=True);a=cli.parse_args()
    p=a.root/"state.json";s=json.loads(p.read_text())
    need(re.fullmatch("[0-9a-f]{40}",a.source) and s["source_sha"]==a.source
         and s["status"]=="TERMINAL_DIAGNOSTIC" and s["scope"]=="P2_GUI_STATIONARY_DIAGNOSTIC"
         and s["motion_authorization"]=="NONE" and s["product_acceptance"] is False,"P2_SCOPE")
    need(tuple(b["name"] for b in s["blocks"])==tuple(x[0] for x in EXPECT),"P2_BLOCKS")
    result=[]
    for block,(label,order) in zip(s["blocks"],EXPECT):
        need(tuple(x["arm"] for x in block["history"])==order,"P2_ORDER")
        reviews=[]
        for idx,(arm,r) in enumerate(zip(order,block["history"]),1):
            d=a.root/f"{label}_{idx}";metered=arm!="CONTROL_LOADED";pose=arm!="NO_POSE_TRANSPORT_LOADED"
            need(r["loaded"] and r["metric_valid"] and r["pose_transport_diagnostics"] is pose,"P2_ARM_SCOPE")
            z=review(d,r,source=a.source,pose_transport=pose)
            need(("thread_samples.jsonl" in r["files"])==metered,"P2_PROBE_POLICY")
            if metered:
                rows=[json.loads(x) for x in (d/"thread_samples.jsonl").read_text().splitlines()]
                need(r["thread_probe"]["samples"]==len(rows),"P2_PROBE_RECEIPT")
                z["scheduler"]=sched_series(rows,r["rtf"]["start_ns"],r["rtf"]["end_ns"])
            reviews.append(z)
        u,v,w,x=[r["native_rtf"] for r in reviews]
        drift=100*max(abs(u-x),abs(v-w))
        effect=100*(statistics.fmean((u,x))-statistics.fmean((v,w)))
        decision="HOLD_REPEAT_DRIFT" if drift>3 else "DIRECTIONAL_EFFECT" if abs(effect)>=3 else "SUBTHRESHOLD"
        receipt=block["comparison"]
        need(receipt["decision"]==decision and math.isclose(receipt["repeat_drift_pp"],drift)
             and math.isclose(receipt["outer_minus_inner_pp"],effect),"P2_REPLAY")
        result.append(dict(block=label,decision=decision,signed_effect_pp=effect,drift_pp=drift,arms=reviews))
    need(len({r["normalized_world_sha256"] for b in result for r in b["arms"]})==1,"P2_WORLD_DRIFT")
    print(json.dumps(dict(source_sha=a.source,state_sha256=digest(p),blocks=result,
         scope="INDEPENDENT_DIAGNOSTIC_ONLY",product_acceptance=False),allow_nan=False))

if __name__=="__main__":
    main()
