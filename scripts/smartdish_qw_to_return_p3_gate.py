#!/usr/bin/env python3
"""P3 route matching and independent metric gate; not a motion runner."""
import argparse
import bisect
import json
import math
from pathlib import Path
import re
import statistics
from smartdish_qw_to_return_p0 import read_archive

ORDER=("LOADED","EMPTY","EMPTY","LOADED")
N=101
# Diagnostic matching only; do not change product safety or timing gates.
ENDPOINT_MAX_M=.10
PATH_MAX_M=.25
LENGTH_REL_MAX=.05
FINGERPRINT_KEYS=("host","renderer","packages","robot","world","bridge","params",
                  "map","localization","observer","rviz_fps","perf_profile","route_contract")
def need(ok,code):
    if not ok:raise ValueError("P3_"+code)

def route_geometry(points):
    p=[tuple(map(float,x)) for x in points]
    need(len(p)>=2 and all(len(x)==2 and all(math.isfinite(v) for v in x) for x in p),"POINTS")
    lengths=[0.]
    for a,b in zip(p,p[1:]):lengths.append(lengths[-1]+math.dist(a,b))
    total=lengths[-1];need(total>.25,"NO_ROUTE")
    result=[]
    for i in range(N):
        t=total*i/(N-1)
        j=bisect.bisect_right(lengths,t)
        if j>=len(p):result.append(list(p[-1]));continue
        k=j-1;fraction=(t-lengths[k])/(lengths[j]-lengths[k])
        result.append([p[k][m]+fraction*(p[j][m]-p[k][m]) for m in range(2)])
    return dict(length_m=total,start=list(p[0]),end=list(p[-1]),resampled=result)

def geometry_match(a,b):
    start=math.dist(a["start"],b["start"]);end=math.dist(a["end"],b["end"])
    need(len(a["resampled"])==len(b["resampled"])==N,"RESAMPLED_COUNT")
    deviation=max(math.dist(x,y) for x,y in zip(a["resampled"],b["resampled"]))
    rel=abs(a["length_m"]-b["length_m"])/max(a["length_m"],b["length_m"])
    return dict(start_m=start,end_m=end,max_resampled_m=deviation,length_relative=rel,
                matched=start<=ENDPOINT_MAX_M and end<=ENDPOINT_MAX_M and deviation<=PATH_MAX_M and rel<=LENGTH_REL_MAX)

def compare(arms):
    """Accept only future independently replayed P3 diagnostic receipts.
    The old R08 loaded reference is never a P3 arm.
    """
    need(len(arms)==4 and tuple(x["mode"] for x in arms)==ORDER,"BAAB_ORDER")
    need(len({x["run_id"] for x in arms})==4 and len({x["goal_uuid"] for x in arms})==4,"DUPLICATE_RUN_OR_GOAL")
    first=arms[0]
    need(all(re.fullmatch("[0-9a-f]{40}",x["source_sha"]) and x["source_sha"]==first["source_sha"] for x in arms),"PIN")
    need(set(first["fingerprint"])==set(FINGERPRINT_KEYS),"FINGERPRINT_KEYS")
    for x in arms:
        need(x["scope"]=="P3_INDEPENDENT_ROUTE_DIAGNOSTIC" and x["product_acceptance"] is False and x["ai_enabled"] is False,"SCOPE")
        need(x["fingerprint"]==first["fingerprint"] and x["fingerprint"]["rviz_fps"]==10 and x["fingerprint"]["perf_profile"]=="ACCEPT","CONFIG_DRIFT")
        need(x["leg"]=="TO_RETURN" and x["destination_id"]=="DISH_RETURN" and x["start_station"]=="T03","LEG")
        need(re.fullmatch("[0-9a-f]{32}",x["goal_uuid"]) and x["goal_uuid"]!="0"*32,"UUID")
        need(re.fullmatch("[0-9a-f]{64}",x["archive_sha256"]),"ARCHIVE_SHA")
        need(x["stop_review"]=="RAW_STOP_DWELL_REPLAY_PASS" and x["physical_review"]=="P3_ECM_ROUTE_PASS"
             and x["safety_review"]=="P3_SAFETY_CHAIN_PASS" and x["direct_velocity_commands"]==0,"SAFETY")
        ids=x["loaded_entity_ids"]
        need(len(ids)==3 and len(set(ids))==3 and all(type(i) is int and i>0 for i in ids) if x["mode"]=="LOADED" else ids==[],"ENTITY_SET")
        m=x["rtf"]
        need(m["samples"]>=80 and .95<=m["native_real_to_steady"]<=1.05 and math.isfinite(m["native_rtf"]) and m["native_rtf"]>0,"RTF")
    matches=[geometry_match(a["route"],b["route"]) for i,a in enumerate(arms) for b in arms[i+1:]]
    loaded=[x["rtf"]["native_rtf"] for x in arms if x["mode"]=="LOADED"]
    empty=[x["rtf"]["native_rtf"] for x in arms if x["mode"]=="EMPTY"]
    drift=max(abs(loaded[0]-loaded[1]),abs(empty[0]-empty[1]))*100
    effect=(statistics.fmean(empty)-statistics.fmean(loaded))*100
    verdict="HOLD_ROUTE_MISMATCH" if not all(m["matched"] for m in matches) else "HOLD_REPEAT_DRIFT" if drift>3 else "PAYLOAD_ROUTE_COST_REPRODUCED" if effect>=3 else "SUBTHRESHOLD"
    return dict(decision=verdict,empty_minus_loaded_pp=effect,drift_pp=drift,route_matches=matches,
                empty=empty,loaded=loaded,product_acceptance=False,goal_pass=False)

def reference(archive,digest):
    """Use immutable R08 A1 raw archive for geometry calibration only."""
    data=read_archive(archive,digest)
    nav=data["raw_stop/nav_events.jsonl"]
    events=[x for x in nav if x["leg"]=="TO_RETURN"]
    need([x["kind"] for x in events]==["accepted","terminal","stop_verified"] and
         len({x["goal_uuid"] for x in events})==1,"REFERENCE_UUID")
    stats=data["architecture_shadow/perf_native.json"]["native_stats"]
    r=[x for x in stats if events[0]["steady_ns"]<=x["steady_ns"]<=events[1]["steady_ns"]]
    need(len(r)>=80,"REFERENCE_STATS")
    a,b=r[0],r[-1];lo,hi=a["sim_ns"],b["sim_ns"]
    ticks,bad=data["ecm_ticks.tsv"]
    need(not any(x["sim_ns"] is None or lo<=x["sim_ns"]<=hi for x in bad),"REFERENCE_MALFORMED")
    rows=[x for x in ticks if lo<=x[0]<=hi]
    need(len(rows)==(hi-lo)//1_000_000+1 and rows[0][0]==lo and rows[-1][0]==hi,"REFERENCE_COVERAGE")
    route=route_geometry([(x[4],x[5]) for x in rows])
    return dict(scope="R08_LOADED_REFERENCE_ONLY_NOT_P3_ARM",archive_sha256=digest,run_id=archive.parent.name,
                goal_uuid=events[0]["goal_uuid"],native_rtf=(hi-lo)/(b["real_ns"]-a["real_ns"]),
                native_samples=len(r),ecm_steps=len(rows),route=route,product_acceptance=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--reference",type=Path);p.add_argument("--sha256")
    p.add_argument("--receipts",type=Path);a=p.parse_args()
    if a.reference is not None and a.receipts is None:result=reference(a.reference,a.sha256)
    elif a.receipts is not None and a.reference is None:result=compare(json.loads(a.receipts.read_text()))
    else:p.error("one mode required")
    print(json.dumps(result,allow_nan=False))
if __name__=="__main__":main()
