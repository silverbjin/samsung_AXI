#!/usr/bin/env python3
"""Join real delegated product runs, never authorize motion. Strictly diagnostic if RED."""
import hashlib,json,sys
from pathlib import Path
from smartdish_e_rtf80_gate import measure,LEGS
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def need(ok,code):
    if not ok:raise ValueError(code)
def review(pin,run):
    root=Path.home()/".local/state/smartdish-e-product"/pin/"runs"/run
    live=root/"a04_live";p=live/"session";a=p/"architecture_shadow"
    tar=root/"a04-live.tar.gz";side=root/"a04-live.tar.gz.sha256"
    need(sha(tar)==side.read_text().split()[0],"ARCHIVE_HASH")
    count=0
    for line in (live/"SHA256SUMS").read_text().splitlines():
        h,name=line.split("  ",1);f=(live/name).resolve()
        need(f.is_relative_to(live.resolve()) and f.is_file() and sha(f)==h,"INDEX_HASH")
        count+=1
    need(count>0,"INDEX_EMPTY")
    e=json.loads((p/"evidence.json").read_text())
    need(e["source_sha"]==pin and e["run_id"]==run and e["ai_enabled"] is False,"EVIDENCE_ID")
    probe=a/"perf_native.json";r=json.loads((a/"perf_native_receipt.json").read_text())
    need(r["source_sha"]==pin and r["run_id"]==run and r["measurement_sha256"]==sha(probe) and r["child_exit"]==0 and r["forced"] is False and r["error"] is None,"PROBE_RECEIPT")
    ev=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").read_text().splitlines()]
    need(len(ev)==9,"NAV_COUNT");spans={}
    for i,leg in enumerate(LEGS):
        x,y,z=ev[i*3:i*3+3]
        need([v["kind"] for v in (x,y,z)]==["accepted","terminal","stop_verified"],"NAV_ORDER")
        need(all(v["source_sha"]==pin and v["run_id"]==run and v["leg"]==leg and v["goal_uuid"]==x["goal_uuid"] and v["request_id"]==x["request_id"] for v in (x,y,z)),"NAV_ID")
        need(y["terminal_status"]==z["terminal_status"]=="SUCCEEDED" and x["steady_ns"]<y["steady_ns"]<z["steady_ns"],"NAV_TERMINAL")
        spans[leg]=(x["steady_ns"],y["steady_ns"])
    m=measure(json.loads(probe.read_text()),spans,pin,run)
    ui=json.loads((p/"ui_result.json").read_text());need(ui["completed"] is True and ui["ai_enabled"] is False,"UI")
    from xml.etree import ElementTree as ET
    sensors=[dict(name=s.get("name"),type=s.get("type"),rate=s.findtext("update_rate"),width=s.findtext("camera/image/width"),height=s.findtext("camera/image/height")) for s in ET.parse(p/"static/transfer_robot.sdf").getroot().iter("sensor")]
    need(not any(s["name"]=="camera" for s in sensors),"FRONT_NOT_REMOVED")
    metrics=p/"ui_loop_metrics.json";journal=p/"ui_events.jsonl"
    if metrics.exists():
        need(journal.exists(),"UI_JOURNAL_MISSING")
        need([json.loads(x) for x in journal.read_text().splitlines()]==json.loads((p/"ui_events.json").read_text()),"UI_JOURNAL_PARITY")
    return dict(source_sha=pin,run_id=run,archive_sha256=sha(tar),indexed_files=count,verdict=e["verdict"],first_error=e["first_error"],rtf=m["windows"],ui_metrics=json.loads(metrics.read_text()) if metrics.exists() else None,sensors=sensors,scope="REAL_OWNER_GUI_OFF_METRIC_DIAGNOSTIC_ONLY",goal_pass=False,product_acceptance=False)
if __name__=="__main__":
    print(json.dumps(review(*sys.argv[1:]),indent=2))
