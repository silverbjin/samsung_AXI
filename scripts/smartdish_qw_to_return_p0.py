#!/usr/bin/env python3
"""Read-only R08 archive transition diagnostic; never authorizes motion."""
import argparse
import bisect
import hashlib
import json
import os
import statistics
import tarfile
from pathlib import Path

NS = 10**9
PREFIX = "a04_live/session/"
WANTED = {"architecture_shadow/perf_native.json",
          "architecture_shadow/resource_samples.jsonl",
          "raw_stop/nav_events.jsonl", "product_receipts/a_runtime_events.jsonl",
          "ecm_ticks.tsv", "ecm_pairs.tsv"}


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_ticks(f):
    header = next(f).decode().rstrip("\r\n").split("\t")
    rows, invalid = [], []
    for lineno, raw in enumerate(f, 2):
        fields = raw.decode().rstrip("\r\n").split("\t")
        if len(fields) != len(header):
            invalid.append({"line": lineno, "fields": len(fields),
                            "expected_fields": len(header),
                            "sim_ns": int(fields[0]) if fields[0].isdigit() else None})
            continue
        rows.append((int(fields[0]), int(fields[3]), int(fields[4]), fields[5],
                     float(fields[7]), float(fields[8])))
    if not rows or any(a[0] >= b[0] for a,b in zip(rows, rows[1:])):
        raise ValueError("ECM_CLOCK_NOT_STRICT")
    return rows, invalid


def read_archive(path, expected):
    actual = sha256(path)
    if actual != expected:
        raise ValueError("ARCHIVE_SHA_MISMATCH")
    parts = {}
    with tarfile.open(path, "r|gz") as tar:
        for member in tar:
            if not member.name.startswith(PREFIX):
                continue
            name = member.name[len(PREFIX):]
            if name not in WANTED:
                continue
            if not member.isfile() or name in parts:
                raise ValueError("DUPLICATE_OR_NONFILE")
            f = tar.extractfile(member)
            if name == "ecm_ticks.tsv":
                parts[name] = parse_ticks(f)
            elif name.endswith(".jsonl"):
                parts[name] = [json.loads(line) for line in f]
            elif name.endswith(".json"):
                parts[name] = json.load(f)
            else:
                parts[name] = f.read().decode()
    if parts.keys() != WANTED:
        raise ValueError("REQUIRED_ARCHIVE_MEMBERS_MISSING")
    return parts


def cpu_interval(resources, start, end, sim_s, hz):
    # Only complete sampling intervals inside the requested native window.
    r = [x for x in resources if start <= x["steady_ns"] and x["end_ns"] <= end]
    if len(r) < 2 or sim_s <= 0:
        return {"status": "UNKNOWN_INSUFFICIENT_SAMPLES", "samples": len(r)}
    totals = {}
    unmatched = 0
    for a,b in zip(r,r[1:]):
        prev = {(p["pid"],p["start_ticks"]):p for p in a["processes"]}
        for p in b["processes"]:
            old = prev.get((p["pid"],p["start_ticks"]))
            if old is None:
                unmatched += 1
                continue
            delta = p["user_ticks"]+p["system_ticks"]-old["user_ticks"]-old["system_ticks"]
            if delta < 0:
                raise ValueError("CPU_COUNTER_REGRESSION")
            totals[p["comm"]] = totals.get(p["comm"],0)+delta/hz
    span = (r[-1]["steady_ns"]-r[0]["steady_ns"])/NS
    return {"status":"DIAGNOSTIC_OBSERVED_PROCESS_TREE", "samples":len(r),
            "covered_wall_s":span, "coverage_fraction":span/((end-start)/NS),
            "cpu_s":sum(totals.values()), "cpu_s_per_wall_s":sum(totals.values())/span,
            "cpu_s_per_sim_s_window":sum(totals.values())/sim_s,
            "ruby_cpu_s":totals.get("ruby",0), "unmatched_process_intervals":unmatched,
            "by_comm_cpu_s":dict(sorted(totals.items()))}


def analyze(path, expected, hz):
    p = read_archive(path, expected)
    stats = p["architecture_shadow/perf_native.json"]["native_stats"]
    stamps = [x["steady_ns"] for x in stats]
    if any(a >= b for a,b in zip(stamps,stamps[1:])):
        raise ValueError("NATIVE_STEADY_NOT_STRICT")
    ticks, invalid = p["ecm_ticks.tsv"]
    times = [x[0] for x in ticks]
    pairs = set()
    for row in p["ecm_pairs.tsv"].splitlines()[1:]:
        a,b,n1,n2 = row.split("\t")
        if ("smartdish_product_tray" in n1 and "smartdish_product_dish" in n2 or
            "smartdish_product_tray" in n2 and "smartdish_product_dish" in n1):
            pairs.add(a+":"+b)
            pairs.add(b+":"+a)
    if not pairs:
        raise ValueError("TRAY_PAIR_DICTIONARY_EMPTY")
    resources = p["architecture_shadow/resource_samples.jsonl"]
    nav = p["raw_stop/nav_events.jsonl"]
    runtime = p["product_receipts/a_runtime_events.jsonl"]

    def window(label, start, end):
        r = stats[bisect.bisect_left(stamps,start):bisect.bisect_right(stamps,end)]
        if len(r)<2:
            return {"label":label,"status":"UNKNOWN_INSUFFICIENT_NATIVE_SAMPLES","samples":len(r)}
        a,b = r[0],r[-1]
        ds,dr = b["sim_ns"]-a["sim_ns"],b["real_ns"]-a["real_ns"]
        if ds<=0 or dr<=0:
            raise ValueError("NATIVE_CLOCK_REGRESSION")
        if any(x["paused"] for x in r):
            raise ValueError("PAUSED_NATIVE_WINDOW")
        sub = ticks[bisect.bisect_left(times,a["sim_ns"]):bisect.bisect_right(times,b["sim_ns"])]
        if not sub:
            raise ValueError("NO_ECM_COVERAGE")
        if any(x["sim_ns"] is None or a["sim_ns"] <= x["sim_ns"] <= b["sim_ns"] for x in invalid):
            raise ValueError("MALFORMED_ECM_IN_OR_UNKNOWN_WINDOW")
        steps = len(sub)
        support = sum(bool(pairs.intersection(x[3].split(";"))) for x in sub)
        distance = sum(((v[4]-u[4])**2+(v[5]-u[5])**2)**0.5 for u,v in zip(sub,sub[1:]))
        return {"label":label,"requested_start_ns":start,"requested_end_ns":end,
                "covered_start_ns":a["steady_ns"],"covered_end_ns":b["steady_ns"],
                "sim_start_ns":a["sim_ns"],"sim_end_ns":b["sim_ns"],
                "samples":len(r),"sim_s":ds/NS,"native_real_s":dr/NS,"rtf":ds/dr,
                "ecm_steps":steps,"ecm_first_ns":sub[0][0],"ecm_last_ns":sub[-1][0],
                "mean_pairs":statistics.fmean(x[2] for x in sub),
                "mean_contact_components":statistics.fmean(x[1] for x in sub),
                "tray_support_steps":support,"tray_support_fraction":support/steps,
                "ecm_path_m":distance,"path_m_per_sim_s":distance/(ds/NS),
                "cpu":cpu_interval(resources,a["steady_ns"],b["steady_ns"],ds/NS,hz)}

    windows = []
    for leg in ("TO_TABLE","TO_RETURN","TO_HOME"):
        start = next(x["steady_ns"] for x in nav if x["leg"]==leg and x["kind"]=="accepted")
        end = next(x["steady_ns"] for x in nav if x["leg"]==leg and x["kind"]=="terminal")
        windows.append(window(leg,start,end))
    events = []
    for e in runtime:
        b = e.get("body",{})
        op = b.get("operation")
        if e["event"] != "dish_transfer_result" or b.get("status")!="ACK" or op not in ("LOAD","UNLOAD"):
            continue
        t = round(e["steady_s"]*NS)
        leg = "TO_TABLE" if op=="LOAD" else "TO_RETURN"
        stop = next(x["steady_ns"] for x in nav if x["leg"]==leg and x["kind"]=="stop_verified")
        events.append({"operation":op,"ack_sim_ns":b["event_sim_ns"],"ack_steady_ns":t,
                       "stop_to_ack_wall_s":(t-stop)/NS,"tray_count":b["tray_count"]})
        for width in (5,10):
            windows.append(window(f"{op}_PRE_{width}S",t-width*NS,t))
            windows.append(window(f"{op}_POST_{width}S",t,t+width*NS))
    if len(events)!=2:
        raise ValueError("TRANSFER_ACK_MISSING")
    return {"run_id":path.parent.name,"archive_sha256":expected,
            "scope":"OFFLINE_DIAGNOSTIC_NOT_PRODUCT_ACCEPTANCE",
            "ecm_total_complete":len(ticks),"ecm_invalid_rows":invalid,
            "cpu_tick_hz":hz,"events":events,"windows":windows,
            "thread_cpu":"UNKNOWN_NO_THREAD_COUNTERS",
            "service_exact_duration":"UNKNOWN_STOP_TO_ACK_IS_NOT_SERVICE_DURATION",
            "product_acceptance":False}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,required=True)
    ap.add_argument("--state",type=Path,required=True)
    args=ap.parse_args()
    state=json.loads(args.state.read_text())
    if state["status"]!="TERMINAL_DIAGNOSTIC" or len(state["arms"])!=4:
        raise ValueError("R08_NOT_TERMINAL")
    hz=os.sysconf("SC_CLK_TCK")
    out=[analyze(args.root/a["run_id"]/"a04-live.tar.gz",a["tar_sha256"],hz)
         for a in state["arms"]]
    print(json.dumps({"source_sha":state["source_sha"],"scope":"P0_READ_ONLY",
                      "runs":out,"product_acceptance":False},ensure_ascii=False))
if __name__=="__main__":
    main()
