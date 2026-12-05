"""Decompose an existing I3-C/I4 route on its native time axis."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import gzip
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
from statistics import mean, median, quantiles
import tarfile

from smartdish_mvp_ecm_route_reversal_review import (
    ARCH, NS, RAW, lerp, metric, odom_by_state, read_json, read_rows, verified_file,
)
from smartdish_e_rtf80_gate import LEGS, need, window

FILES = (
    ARCH+"perf_native.json", ARCH+"perf_native_receipt.json", ARCH+"resource_samples.jsonl",
    ARCH+"processes.json", RAW+"nav_events.jsonl", RAW+"odom_full.jsonl",
    "session/launch.log", "session/evidence.json", "session/ecm_ticks.tsv", "session/ecm_pairs.tsv",
    "session/contacts.jsonl", "session/ui_loop_metrics.json",
    ARCH+"raw/receipt.json", ARCH+"raw/raw_dds.jsonl.gz",
)


def inputs(directory, receipt):
    archive = directory / "a04-live.tar.gz"
    with archive.open("rb") as source:
        need(file_digest(source, "sha256").hexdigest() == receipt["archive_sha256"], "ARCHIVE_SHA")
    with tarfile.open(archive, "r|gz") as archive_read:
        for member in archive_read:
            if member.name == "a04_live/SHA256SUMS" and member.isfile():
                sealed_index = archive_read.extractfile(member).read()
                break
        else:
            raise ValueError("ARCHIVE_INDEX_MISSING")
    idx = dict((f.removeprefix("./"), h) for h,f in
               (line.split("  ",1) for line in sealed_index.decode().splitlines()))
    need(len(idx) == receipt["archive_files"], "ARCHIVE_INDEX_COUNT")
    return ({rel:verified_file(directory/"a04_live",idx,rel) for rel in FILES},
            {rel:idx[rel] for rel in FILES}, sha256(sealed_index).hexdigest())


def typed_roles(resources, log, processes):
    roots = {}
    for role, component in (("Gazebo Server","gazebo-3"), ("Gazebo GUI","gazebo-4")):
        parents = re.findall(rf"\[{component}\]: process started with pid \[(\d+)\]",log)
        need(len(parents)==1, "GAZEBO_PARENT")
        found={(p["pid"],p["start_ticks"]) for row in resources for p in row["processes"]
               if p["ppid"]==int(parents[0]) and p["comm"]=="ruby"}
        need(len(found)==1,"GAZEBO_CHILD")
        roots[found.pop()[0]]=role
    roots[resources[0]["root_pid"]]="Owner Runtime"
    roots[processes["children"]["tf"]["pid"]]="Safety Shadow"
    roots[processes["children"]["recorder"]["pid"]]="Native Recorder"
    return roots


def cpu(resources, a, b, roots, sim_s):
    rows = [x for x in resources if a<=x["steady_ns"]<=x["end_ns"]<=b]
    if len(rows)<2:
        return {"status":"NOT_MEASURED"}
    process_names = {"controller_serv":"Nav2 Controller","parameter_bridg":"ROS-Gazebo Bridge","rviz2":"RViz"}
    values = defaultdict(float)
    for p,q in zip(rows,rows[1:]):
        tick = q["clock_ticks_per_s"]
        need(tick == p["clock_ticks_per_s"], "CPU_CLOCK")
        prev = {(t["pid"],t["start_ticks"]): t for t in p["processes"]}
        need(len(prev)==len(p["processes"]), "CPU_DUP_PID")
        for t in q["processes"]:
            last = prev.get((t["pid"],t["start_ticks"]))
            if last:
                cost = sum(t[name]-last[name] for name in ("user_ticks","system_ticks"))
                need(cost>=0, "CPU_REGRESSION")
                values[roots.get(t["pid"],process_names.get(t["comm"],"Other"))]+=cost/tick
    wall = (rows[-1]["steady_ns"]-rows[0]["steady_ns"])/NS
    return dict(covered_wall_s=wall, by_role={k:dict(cpu_s=v, per_wall_s=v/wall, per_sim_s=v/sim_s)
                                              for k,v in sorted(values.items())})


def ecm_ticks(paths, sim_limit):
    tray_ids=set()
    for row in paths["session/ecm_pairs.tsv"].read_text().splitlines()[1:]:
        i,j,a,b = row.split("\t")
        tray = lambda s: "::smartdish_product_tray::platform_collision" in s
        dish = lambda s: s.startswith("smartdish_product_dish_")
        if (tray(a) and dish(b)) or (tray(b) and dish(a)):
            tray_ids.add(i+":"+j)
    need(len(tray_ids)==3, "TRAY_PAIR_IDS")
    ticks = {}
    with paths["session/ecm_ticks.tsv"].open() as stream:
        next(stream)
        for line in stream:
            fields = line.split("\t",6)
            if int(fields[0])>sim_limit:
                break  # Preserve the archived post-route truncated-row fault.
            need(len(fields)==7 and fields[2]=="1000000","ECM_TICK")
            t = int(fields[0])
            need(t not in ticks, "ECM_DUPLICATE_TICK")
            ticks[t] = (int(fields[3]),int(fields[4]),len(tray_ids.intersection(fields[5].split(";"))))
    return ticks


def dds_by_goal(paths, routes, pin, run):
    raw = ARCH+"raw/raw_dds.jsonl.gz"
    receipt = read_json(paths[ARCH+"raw/receipt.json"])
    need(receipt["source_sha"]==pin and receipt["run_id"]==run
         and receipt["recorder_integrity"]=="COMPLETE" and receipt["dropped"]==0, "DDS_RECEIPT")
    result = {leg:defaultdict(lambda:dict(received=0,cdr_bytes=0)) for leg in routes}
    counts = Counter()
    logical = sha256()
    with gzip.open(paths[raw],"rb") as stream:
        for seq,line in enumerate(stream,1):
            logical.update(line)
            row=json.loads(line)
            topic,stamp,text=row["topic"],row["receive_steady_ns"],row["cdr_base64"]
            need(row["seq"]==seq and len(text)%4==0,"DDS_ROW")
            counts[topic]+=1
            for leg, item in routes.items():
                w=item["goal_window"]
                if w["covered_start_ns"]<=stamp<=w["covered_end_ns"]:
                    counter=result[leg][topic]
                    counter["received"]+=1
                    counter["cdr_bytes"]+=len(text)//4*3-min(2,len(text)-len(text.rstrip("=")))
    need(logical.hexdigest()==receipt["raw_sha256"] and dict(counts)==receipt["native_counts"]
         and sum(counts.values())==receipt["received"]==receipt["written"],"DDS_LOGICAL_JOIN")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run_directory",type=Path)
    cli.add_argument("receipt",type=Path)
    args=cli.parse_args()
    identity=read_json(args.receipt)
    pin,run=identity["source_sha"],identity["run_id"]
    paths,hashes,index_sha=inputs(args.run_directory,identity)
    perf=read_json(paths[ARCH+"perf_native.json"])
    evidence=read_json(paths["session/evidence.json"])
    perf_receipt=read_json(paths[ARCH+"perf_native_receipt.json"])
    need(all(x["source_sha"]==pin and x["run_id"]==run for x in (perf,evidence,perf_receipt))
         and perf_receipt["measurement_sha256"]==hashes[ARCH+"perf_native.json"]
         and not perf["native_stats_truncated"] and perf["callback_errors"]==0,"PERF_ID")
    rows=perf["native_stats"]
    sim,real,steady,it=([x[k] for x in rows] for k in ("sim_ns","real_ns","steady_ns","iterations"))
    need(all(a<b for values in (real,steady) for a,b in zip(values,values[1:]))
         and all(b-a==1_000_000*(c2-c1)>=0 for a,b,c1,c2 in zip(sim,sim[1:],it,it[1:])), "PERF_CLOCK")
    odom=read_rows(paths[RAW+"odom_full.jsonl"])
    events=read_rows(paths[RAW+"nav_events.jsonl"])
    contact=read_rows(paths["session/contacts.jsonl"])
    resources=read_rows(paths[ARCH+"resource_samples.jsonl"])
    log=paths["session/launch.log"].read_text()
    roles=typed_roles(resources,log,read_json(paths[ARCH+"processes.json"]))
    ecm=ecm_ticks(paths,evidence["moving"]["legs"][-1]["end_sim_ns"])
    ticks=list(ecm)
    loaded=[t for t, (c,p,d) in ecm.items() if d>0]
    need(loaded and all(b-a==1_000_000 for a,b in zip(ticks,ticks[1:])), "ECM_COVERAGE")
    t0,t1=loaded[0],loaded[-1]
    review={}
    for i,leg in enumerate(LEGS):
        accepted,terminal,stopped=events[3*i:3*i+3]
        need([x["kind"] for x in (accepted,terminal,stopped)]==["accepted","terminal","stop_verified"]
             and all(x["leg"]==leg and x["goal_uuid"]==accepted["goal_uuid"] and x["run_id"]==run
                     and x["source_sha"]==pin for x in (accepted,terminal,stopped))
             and terminal["terminal_status"]=="SUCCEEDED","GOAL_ID")
        m=window(rows,accepted["steady_ns"],terminal["steady_ns"])
        need(abs(m["native_rtf"]-identity["native_rtf"][leg])<1e-9,"RTF_RECEIPT")
        begin=bisect_left(steady,m["covered_start_ns"])
        end=bisect_right(steady,m["covered_end_ns"])-1
        u,v=sim[begin],sim[end]
        cp=cpu(resources,accepted["steady_ns"],terminal["steady_ns"],roles,m["sim_ns"]/NS)
        kinds=Counter(x["category"] for x in contact if x["phase"]=="e-product_"+leg and u<=x["sim_ns"]<=v)
        e=[ecm[t] for t in ticks[bisect_left(ticks,u):bisect_right(ticks,v)]]
        step_bins=[metric(b-a,d-c)["wall_us_per_step"] for a,b,c,d in
                   zip(sim[begin:end],sim[begin+1:end+1],real[begin:end],real[begin+1:end+1]) if b>a]
        review[leg]=dict(goal_uuid=accepted["goal_uuid"],goal_window=dict(m,sim_start=u,sim_end=v),
                         odom=odom_by_state(odom,u,v,sim,real,(.03,.15)),
                         cost=cp,contact_received=dict(kinds),
                         observed_ecm=dict(steps=len(e),mean_contact_components=mean(r[0] for r in e),
                                           mean_pair_lists=mean(r[1] for r in e),tray_supported_steps=sum(r[2]>0 for r in e)),
                         median_step_bin_us=median(step_bins),p95_step_bin_us=quantiles(step_bins,n=100,method="inclusive")[94])

    for leg, counts in dds_by_goal(paths,review,pin,run).items():
        review[leg]["dds_recorder_received"] = counts

    def adjacent(label,a,b):
        if b-a<200_000_000:
            return {"scope":label,"status":"INSUFFICIENT_SIM_WINDOW","sim_ns":b-a}
        modes=odom_by_state(odom,a,b,sim,real,(.03,.15))
        return {"scope":label,"interval_sim_ns":[a,b], **metric(b-a,lerp(sim,real,b)-lerp(sim,real,a)),
                "odom_modes":modes}
    moves=evidence["moving"]["legs"]
    near=[
        adjacent("T03_POST_STOP_WITHOUT_SUPPORT",t0-1_100_000_000,t0-100_000_000),
        adjacent("T03_SUPPORTED_BEFORE_GOAL",t0+100_000_000,moves[1]["start_sim_ns"]),
        adjacent("RETURN_STILL_SUPPORTED_AFTER_GOAL",moves[1]["end_sim_ns"]+100_000_000,t1-100_000_000),
        adjacent("RETURN_SUPPORT_ENDED_BEFORE_HOME_GOAL",t1+100_000_000,moves[2]["start_sim_ns"]),
    ]
    ui=read_json(paths["session/ui_loop_metrics.json"])
    print(json.dumps(dict(scope="OFFLINE_I5_EXISTING_I4_PHASE_REVIEW",source_sha=pin,run_id=run,
                          archive_sha256=identity["archive_sha256"],index_sha256=index_sha,file_sha256=hashes,
                          route=review,adjacent=near,support_bounds_sim_ns=[t0,t1],ui=ui,
                          scheduler="NOT_MEASURED_IN_I4",motion=False),separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    main()
