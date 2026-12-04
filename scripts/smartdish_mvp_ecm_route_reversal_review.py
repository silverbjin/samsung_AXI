"""Compare the archived I1-E GUI routes offline. This script does not run a robot."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median, quantiles

from smartdish_e_rtf80_gate import LEGS, window
from smartdish_mvp_ecm_ab import detail_files_ok, need
from smartdish_mvp_ecm_ab_pair_review import load_selected, normalized_params, transfer_scope
from smartdish_mvp_ecm_ab_raw import fingerprint

NS = 10**9
ARCH = "session/architecture_shadow/"
RAW = "session/raw_stop/"
MOVES = ("TO_TABLE", "TO_RETURN")
TAGS = (
    "20261204T064200Z-306005",
    "20261204T064200Z-306006",
)
PIN = "846eb0055fb16d8eaebd6cbc913592fc24774e1e"
EVIDENCE = Path(__file__).resolve().parents[1] / "docs/reports/smartdish/e/performance/evidence"


def read_json(path):
    return json.loads(path.read_text())


def read_rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def verified_file(root, index, rel):
    path = root / rel
    with path.open("rb") as stream:
        need(hashlib.file_digest(stream, "sha256").hexdigest() == index.get(rel), f"FILE_SHA:{rel}")
    return path


def lerp(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_right(xs, x) - 1
    return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])


def metric(sim_ns, real_ns):
    return {"sim_s": sim_ns / NS, "real_s": real_ns / NS,
            "wall_us_per_step": real_ns / sim_ns * 1000,
            "native_rtf": sim_ns / real_ns}


def route(pose, start, end):
    points = [row["robot_world"] for row in pose]
    ts = [row["sim_ns"] for row in points]
    need(len(ts) >= 101 and all(b > a for a, b in zip(ts, ts[1:])), "POSE_EPOCH")
    xy = [tuple(row["xyz"][:2]) for row in points]
    dims = tuple(zip(*xy))
    uncovered = [max(0, ts[0] - start), max(0, end - ts[-1])]
    need(max(uncovered) <= 150_000_000, "POSE_EDGE")
    timed = [(start, tuple(lerp(ts, d, start) for d in dims))]
    timed.extend((t, p) for t, p in zip(ts, xy) if start < t < end)
    timed.append((end, tuple(lerp(ts, d, end) for d in dims)))
    length = 0.0
    arc = [0.0]
    times, points = zip(*timed)
    for a, b in zip(points, points[1:]):
        length += math.dist(a, b)
        arc.append(length)
    need(length > 0, "EMPTY_ROUTE")
    dims = tuple(zip(*points))
    bounds = [length * i / 100 for i in range(101)]
    samples = [tuple(lerp(arc, d, x) for d in dims) for x in bounds]
    aligned_ts = [lerp(arc, times, x) for x in bounds]
    return length, uncovered, samples, aligned_ts


def odom_by_state(odom, sim_start, sim_end, ts, reals, thresholds):
    linear, angular = thresholds
    accumulated = defaultdict(lambda: [0, 0])
    covered = 0
    for a, b in zip(odom, odom[1:]):
        start, end = max(sim_start, a["sim_ns"]), min(sim_end, b["sim_ns"])
        if start >= end:
            continue
        need(b["sim_ns"] - a["sim_ns"] <= 150_000_000, "ODOM_SAMPLE_GAP")
        move = math.hypot(*a["linear"][:2]) >= linear
        turn = abs(a["angular"][2]) >= angular
        state = ("mixed" if turn else "translate") if move else ("rotate" if turn else "stopped")
        accumulated[state][0] += end - start
        accumulated[state][1] += lerp(ts, reals, end) - lerp(ts, reals, start)
        covered += end - start
    need(covered == sim_end - sim_start, "ODOM_COVERAGE")
    return {k: metric(*v) for k, v in sorted(accumulated.items())}


def thread_metrics(samples, pid, start, end, sim_s, steps):
    points = []
    for sample in samples:
        if not start <= sample["steady_ns"] - sample["probe_wall_ns"] <= sample["steady_ns"] <= end:
            continue
        snapshot = sample["thread_snapshot"]
        found = [row for row in snapshot["rows"] if row["pid"] == row["tid"] == pid]
        if found and not snapshot["truncated"]:
            points.append((sample["steady_ns"], snapshot["ticks_per_s"], found[0]))
    if len(points) < 2:
        return {"status": "NOT_MEASURED"}
    t0, hz, a = points[0]
    t1, end_hz, b = points[-1]
    identity = a["pid_start_ticks"], a["tid_start_ticks"]
    need(all((r["pid_start_ticks"], r["tid_start_ticks"]) == identity and h == hz
             for _, h, r in points) and hz == end_hz, "SERVER_THREAD_REUSED")
    cpu = (b["cpu_ticks"] - a["cpu_ticks"]) / hz
    covered = (t1 - t0) / NS
    return dict(samples=len(points), covered_steady_s=covered, pid=pid, start_ticks=identity[0],
                cpu_s=cpu, cpu_s_per_observed_wall_s=cpu / covered, cpu_s_per_native_sim_s=cpu / sim_s,
                cpu_us_per_native_step=cpu / steps * 10**6)


def server_pid(log, resources):
    parent = re.findall(r"\[INFO\] \[gazebo-3\]: process started with pid \[(\d+)\]", log)
    need(len(parent) == 1 and "gz sim -r -s" in log and "gz sim -g" in log, "SERVER_LAUNCH")
    found = {p["pid"] for row in resources for p in row["processes"]
             if p["ppid"] == int(parent[0]) and p["comm"] == "ruby"}
    need(len(found) == 1, "SERVER_ROLE")
    return found.pop()


def window_context(decisions, a, b, leg):
    applicable = [r for r in decisions if a <= r["steady_ns"] <= b
                  and r["context"].get("phase") == f"e-product_{leg}"]
    counts = dict(Counter(r["decision"] for r in applicable))
    queues = [r["context"]["queue"] for r in applicable if "queue" in r["context"]]
    return {"decision_counts": counts, "pose_queue_max_depth": max(q["max_depth"] for q in queues)}


def navigation_log_counts(log):
    """Use log order for counts, without mixing ROS log wall time and WSL monotonic."""
    leg_logs = log.split("[bt_navigator]: Goal succeeded")
    need(len(leg_logs) == len(LEGS) + 1, "NAV_LOG_GOAL_COUNT")
    markers = {
        "controller_start": "[controller_server]: Received a goal, begin computing control effort.",
        "controller_progress_failure": "[controller_server]: Failed to make progress",
        "controller_new_path": "[controller_server]: Passing new path to controller.",
        "controller_rate_warning": "[controller_server]: Control loop missed its desired rate",
        "local_costmap_clear": "[local_costmap.local_costmap]: Received request to clear entirely the local_costmap",
    }
    return {leg: {k: segment.count(marker) for k, marker in markers.items()}
            for leg, segment in zip(LEGS, leg_logs)}


def arm(directory, run):
    join = read_json(EVIDENCE / f"mvp_i1_e_{run}/join.json")
    root = directory / "a04_live"
    files = load_selected(directory / "a04-live.tar.gz", join["archive_sha256"])
    index = dict((rel.removeprefix("./"), digest)
                 for digest, rel in (line.split("  ", 1) for line in files["SHA256SUMS"].decode().splitlines()))
    e = json.loads(files["session/evidence.json"])
    on = join["arm"] == "A_ON"
    need(e["run_id"] == join["run_id"] == run and e["source_sha"] == join["source_sha"] == PIN, "RUN_ID")
    need(e["mvp_ecm_screen"]["detailed_ecm"] is on and e["mvp_ecm_screen"]["pose_transport"] is True
         and e["mvp_ecm_screen"]["live_guards_unchanged"] is True, "ECM_SWITCH")
    detail_files_ok(on, "session/ecm_ticks.tsv" in index, "session/ecm_pairs.tsv" in index)
    fp_paths = ["host.txt", "renderer.log", "owner_common_input_manifest.json", "ecm_binary.sha256",
                "session/static/world.sdf", "session/static/launch_overlay/passive_rviz_receipt.json"]
    for rel in fp_paths:
        verified_file(root, index, rel)
    fp = fingerprint(root, e, {"index": index}, {"detailed_ecm": on})
    fp["params"] = normalized_params(files, {"source_sha": PIN, "run_id": run,
                                            "fingerprint": {"params": fp["params"]}})
    need(transfer_scope(files) == {"TO_TABLE": "NOT_REQUIRED", "TO_RETURN": "PASS", "TO_HOME": "PASS"}, "TRANSFER")
    fields = {
        "nav": RAW+"nav_events.jsonl", "odom": RAW+"odom_full.jsonl", "perf": ARCH+"perf_native.json",
        "perf_receipt": ARCH+"perf_native_receipt.json", "resources": ARCH+"resource_samples.jsonl",
        "launch": "session/launch.log", "poses": "session/motion_pose.jsonl", "contacts": "session/contacts.jsonl",
        "decisions": "session/pose_sample_decisions.jsonl", "ui": "session/ui_events.jsonl",
        "recorder": ARCH+"raw/native_receipt.json",
    }
    paths = {name: verified_file(root, index, rel) for name, rel in fields.items()}
    events = read_rows(paths["nav"])
    odom = read_rows(paths["odom"])
    perf = read_json(paths["perf"])
    receipt = read_json(paths["perf_receipt"])
    need(perf["run_id"] == receipt["run_id"] == run and perf["source_sha"] == receipt["source_sha"] == PIN
         and receipt["measurement_sha256"] == index[fields["perf"]] and receipt["child_exit"] == 0
         and not perf["native_stats_truncated"] and not perf["callback_errors"], "NATIVE_ID")
    native = perf["native_stats"]
    need(len(events) == 9, "GOAL_EVENT_COUNT")
    need(all(b["sim_ns"] > a["sim_ns"] for a, b in zip(odom, odom[1:])), "ODOM_EPOCH")
    log = paths["launch"].read_text()
    pid = server_pid(log, read_rows(paths["resources"]))
    nav_log = navigation_log_counts(log)
    poses, contacts, decisions, ui = (read_rows(paths[name]) for name in ("poses", "contacts", "decisions", "ui"))
    recorder = read_json(paths["recorder"])
    need(recorder["run_id"] == run and recorder["source_sha"] == PIN and recorder["complete"], "RECORDER_ID")
    result = {"run": run, "job": join["job_id"], "archive_sha256": join["archive_sha256"],
              "prior_raw_review_sha256": join["review_sha256"], "fingerprints": fp,
              "native_probe_receipt_sha256": index[fields["perf_receipt"]],
              "verified_inputs": {f: index[f] for f in fields.values()},
              "launch_log_open": log.splitlines()[0],
              "recorder_whole_run": {k: recorder[k] for k in ("received", "dropped", "queue_high_water", "queue_bytes_high_water")},
              "odom_consume_whole_run": e["mvp_odom_consumption"],
              "loaded_entity_ids": join["loaded_entity_ids"], "shutdown": join["first_error"], "legs": {}}
    for i, leg in enumerate(LEGS):
        a, b, c = events[3*i:3*i+3]
        need([r["kind"] for r in (a, b, c)] == ["accepted", "terminal", "stop_verified"], "GOAL_EVENT_KIND")
        need(all(r["leg"] == leg and r["goal_uuid"] == a["goal_uuid"] and r["request_id"] == a["request_id"]
                 and r["run_id"] == run and r["source_sha"] == PIN for r in (a,b,c))
             and b["terminal_status"] == c["terminal_status"] == "SUCCEEDED"
             and a["steady_ns"] < b["steady_ns"] < c["steady_ns"], "GOAL_EVENT_ID")
        stats = window(native, a["steady_ns"], b["steady_ns"])
        need(math.isclose(stats["native_rtf"], join["rtf_native"][leg], abs_tol=1e-9)
             and .95 <= stats["native_real_to_steady"] <= 1.05, "NATIVE_METRIC")
        rows = [r for r in native if a["steady_ns"] <= r["steady_ns"] <= b["steady_ns"]]
        ts = [r["sim_ns"] for r in rows]
        reals = [r["real_ns"] for r in rows]
        step = [r["iterations"] for r in rows]
        need(all(t1-t0 == (n1-n0)*1_000_000 > 0 for t0,t1,n0,n1 in zip(ts,ts[1:],step,step[1:])),
             "PHYSICS_STEP_SIZE")
        bins = [1000 * (r1-r0) / (t1-t0) for t0,t1,r0,r1 in zip(ts,ts[1:],reals,reals[1:])]
        x = {"goal_uuid": a["goal_uuid"], "terminal": b["terminal_status"], "native": stats,
             "iterations": step[-1] - step[0], "wall_us_per_step": stats["real_ns"] / (step[-1]-step[0]) / 1000,
             "stats_bin_wall_us_per_step": {"median": median(bins), "p95": quantiles(bins, n=100, method="inclusive")[94],
                                            "max": max(bins), "bin_count": len(bins)},
             "server_main": thread_metrics(perf["samples"], pid, a["steady_ns"], b["steady_ns"],
                                           stats["sim_ns"]/NS, step[-1]-step[0])}
        coords = [q for q in poses if q["phase"] == f"e-product_{leg}"]
        length, edge, points, times = route(coords, ts[0], ts[-1])
        x.update({"length_m": length, "pose_edge_uncovered_ns": edge, "path_xy_101": points})
        if leg in MOVES:
            sampled_real = [lerp(ts, reals, t) for t in times]
            x["deciles"] = [
                metric(times[j+10]-times[j], sampled_real[j+10]-sampled_real[j])
                for j in range(0, 100, 10)
            ]
            x["first_sim_s"] = metric(NS, lerp(ts, reals, ts[0]+NS)-reals[0])
            x["odom_modes"] = {f"{v}/{w}": odom_by_state(odom, ts[0], ts[-1], ts, reals, (v,w))
                               for v,w in ((.02,.10),(.03,.15),(.04,.20))}
            x["pose_decisions"] = window_context(decisions, a["steady_ns"], b["steady_ns"], leg)
            x["nav_log_counts"] = nav_log[leg]
            x["ui_event_counts"] = dict(Counter(r["event"] for r in ui
                                               if a["steady_ns"] <= round(r["steady_s"]*NS) <= b["steady_ns"]))
            matching = [r for r in contacts if r["phase"] == f"e-product_{leg}" and ts[0] <= r["sim_ns"] <= ts[-1]]
            x["contact_records"] = dict(Counter(r["category"] for r in matching))
        if leg == "TO_RETURN":
            load = next(r for r in e["moving"]["transfers"] if r["operation"] == "LOAD")
            receipt_sim = load["event_sim_ns"]
            x["load_ack_sim_ns"] = receipt_sim
            before = [r for r in native if receipt_sim <= r["sim_ns"] and r["steady_ns"] < a["steady_ns"]]
            x["native_stats_between_load_ack_and_goal_accept"] = len(before)
        result["legs"][leg] = x
    result["all_active"] = window(native, events[0]["steady_ns"], events[-2]["steady_ns"])
    result["sum_navigation_windows"] = {k: sum(leg["native"][k] for leg in result["legs"].values())
                                        for k in ("sim_ns","real_ns","wall_ns")}
    return result


def compare(on, off):
    need(on["fingerprints"] == off["fingerprints"] and len(on["fingerprints"]) == 13, "NORMALIZED_FP")
    need(on["loaded_entity_ids"] == off["loaded_entity_ids"] and len(on["loaded_entity_ids"]) == 3, "LOAD_ID")
    result = {}
    for leg in LEGS:
        a, b = on["legs"][leg], off["legs"][leg]
        points_a = a.pop("path_xy_101")
        points_b = b.pop("path_xy_101")
        distances = [math.dist(p, q) for p, q in zip(points_a, points_b)]
        length_delta = abs(b["length_m"]-a["length_m"])/a["length_m"]
        status = "MATCHED" if distances[0]<=.1 and distances[-1]<=.1 and max(distances)<=.25 and length_delta<=.05 else "HOLD_ROUTE_MISMATCH"
        x = {"start_m": distances[0], "end_m": distances[-1], "max_m": max(distances),
             "length_delta_fraction_of_on": length_delta, "status": status}
        if leg in MOVES:
            need(status == "MATCHED", "DECILE_ROUTE_UNMATCHED")
            deltas = []
            for da, db in zip(a["deciles"], b["deciles"]):
                ca, cb = da["wall_us_per_step"]/1000, db["wall_us_per_step"]/1000
                sa, sb = da["sim_s"], db["sim_s"]
                deltas.append({"delta_real_s": db["real_s"]-da["real_s"],
                               "sim_duration_contribution_s": (sb-sa)*(ca+cb)/2,
                               "step_pacing_contribution_s": (cb-ca)*(sa+sb)/2,
                               "delta_wall_us_per_step": db["wall_us_per_step"]-da["wall_us_per_step"]})
            x["decile_deltas"] = deltas
            x["additive_real_time_delta_s"] = {k: sum(d[k] for d in deltas) for k in deltas[0] if k.endswith("_s")}
            total = x["additive_real_time_delta_s"]
            need(math.isclose(total["delta_real_s"], (b["native"]["real_ns"]-a["native"]["real_ns"])/NS, abs_tol=1e-7)
                 and math.isclose(total["delta_real_s"], total["sim_duration_contribution_s"]+total["step_pacing_contribution_s"],
                                  abs_tol=1e-7), "DECOMPOSITION")
        result[leg] = x
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--on", type=Path, required=True)
    parser.add_argument("--off", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    on, off = arm(args.on, TAGS[0]), arm(args.off, TAGS[1])
    comparisons = compare(on, off)
    result = {"scope": "OFFLINE_DIAGNOSTIC_EXISTING_WSL2_GUI_RAW", "pin": PIN,
              "product_acceptance": False, "arms": {"ON": on, "OFF": off}, "comparisons": comparisons,
              "preserved_holds": ["TO_HOME", "ALL_ACTIVE"]}
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
