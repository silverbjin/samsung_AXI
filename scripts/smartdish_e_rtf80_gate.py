"""RTF80 measurement gate; not motion authorization or final Owner acceptance."""
import hashlib,json,math
from pathlib import Path
TARGET=.8
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
MAX_EDGE_NS=500_000_000
MAX_SAMPLE_GAP_NS=1_000_000_000
def need(ok,code):
    if not ok:raise ValueError(code)
def window(rows,start,end):
    need(type(start) is int and type(end) is int and end>start,"RTF_WINDOW")
    selected=[x for x in rows if start<=x["steady_ns"]<=end]
    need(len(selected)>=2,"RTF_COVERAGE")
    a,b=selected[0],selected[-1]
    need(a["steady_ns"]-start<=MAX_EDGE_NS and end-b["steady_ns"]<=MAX_EDGE_NS,"RTF_EDGE_COVERAGE")
    need(all(x["paused"] is False for x in selected),"RTF_PAUSED")
    for x,y in zip(selected,selected[1:]):
        need(0<y["steady_ns"]-x["steady_ns"]<=MAX_SAMPLE_GAP_NS,"RTF_SAMPLE_GAP")
        need(y["sim_ns"]>=x["sim_ns"] and y["real_ns"]>x["real_ns"] and y["iterations"]>=x["iterations"],"RTF_RESET")
    ds=b["sim_ns"]-a["sim_ns"];dr=b["real_ns"]-a["real_ns"];dw=b["steady_ns"]-a["steady_ns"]
    need(ds>0 and dr>0 and dw>0,"RTF_DELTA")
    return dict(native_rtf=ds/dr,steady_rtf=ds/dw,native_real_to_steady=dr/dw,sim_ns=ds,real_ns=dr,wall_ns=dw,samples=len(selected),start_ns=start,end_ns=end,covered_start_ns=a["steady_ns"],covered_end_ns=b["steady_ns"])
def measure(probe,spans,source,run):
    need(probe["scope"]=="PERF_DIAGNOSTIC_ONLY" and probe["motion_authorization"]=="NONE" and probe["acceptance"] is False,"RTF_SCOPE")
    need(probe["source_sha"]==source and probe["run_id"]==run and probe["world"]=="restaurant" and probe["partition"]=="smartdish_a04_owner_"+run,"RTF_ID")
    need(probe["status"]=="MEASURED_REVIEW_REQUIRED" and not probe["native_stats_truncated"] and probe["callback_errors"]==0,"RTF_PROBE_HOLD")
    rows=probe["native_stats"]
    need(0<len(rows)==probe["native_stats_received"]<=24000,"RTF_COUNT")
    for r in rows:
        need(all(type(r[k]) is int and r[k]>=0 for k in ("steady_ns","sim_ns","real_ns","iterations")) and type(r["paused"]) is bool and math.isfinite(r["native_rtf"]),"RTF_ROW")
    need(all(b["steady_ns"]>a["steady_ns"] and b["sim_ns"]>=a["sim_ns"] and b["real_ns"]>=a["real_ns"] and b["iterations"]>=a["iterations"] for a,b in zip(rows,rows[1:])),"RTF_GLOBAL_RESET")
    need(tuple(spans)==LEGS,"RTF_LEGS")
    need(all(spans[a][1]<spans[b][0] for a,b in zip(LEGS,LEGS[1:])),"RTF_LEG_OVERLAP")
    # ALL_ACTIVE includes transfer intervals, excluding pre-mission and shutdown.
    windows={k:window(rows,*v) for k,v in spans.items()}
    windows["ALL_ACTIVE"]=window(rows,spans[LEGS[0]][0],spans[LEGS[-1]][1])
    # Both clocks must be credible; no native time jump can fake target achievement.
    need(all(.95<=v["native_real_to_steady"]<=1.05 for v in windows.values()),"RTF_CLOCK_DISAGREEMENT")
    return dict(result="RTF80_METRIC_PASS" if all(v["native_rtf"]>=TARGET for v in windows.values()) else "RTF80_TARGET_NOT_MET",target=TARGET,source_sha=source,run_id=run,windows=windows,scope="OWNER_NATIVE_RTF_METRIC_ONLY",motion_authorization="NONE",owner_acceptance="REVIEW_REQUIRED")
def review_archive(root,source,run):
    root=Path(root);p=root/"session";a=p/"architecture_shadow"
    e=json.loads((p/"evidence.json").read_text())
    from smartdish_e_product_mode import OWNER_OFF_SCOPE,OWNER_OFF_VERDICT
    need(e["source_sha"]==source and e["run_id"]==run and e["verdict"]==OWNER_OFF_VERDICT and e["first_error"] is None and e["ai_enabled"] is False and e["scope"]==OWNER_OFF_SCOPE,"RTF_OFF_EVIDENCE")
    need(e["perf_runtime_manifest"]["profile_contract"]["profile"]=="ACCEPT","RTF_PROFILE")
    b=(a/"perf_native.json").read_bytes();r=json.loads((a/"perf_native_receipt.json").read_text())
    need(r["source_sha"]==source and r["run_id"]==run and r["measurement_sha256"]==hashlib.sha256(b).hexdigest() and r["child_exit"]==0 and r["forced"] is False and r["error"] is None and r["status"]=="MEASURED_REVIEW_REQUIRED","RTF_RECEIPT")
    events=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").read_text().splitlines()]
    need(len(events)==9,"RTF_NAV_COUNT");spans={}
    for i,leg in enumerate(LEGS):
        x,y,z=events[i*3:i*3+3]
        need([v["kind"] for v in (x,y,z)]==["accepted","terminal","stop_verified"],"RTF_NAV_ORDER")
        need(all(v["source_sha"]==source and v["run_id"]==run and v["leg"]==leg and v["goal_uuid"]==x["goal_uuid"] and v["request_id"]==x["request_id"] for v in (x,y,z)),"RTF_NAV_ID")
        need(y["terminal_status"]==z["terminal_status"]=="SUCCEEDED" and x["steady_ns"]<y["steady_ns"]<z["steady_ns"],"RTF_NAV_TERMINAL")
        spans[leg]=(x["steady_ns"],y["steady_ns"])
    return measure(json.loads(b),spans,source,run)
