"""Compare existing approved WSL2 archives without a simulation or full extraction."""
import argparse
import json
import math
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile
from xml.etree import ElementTree as ET

import yaml

from smartdish_e_rtf80_gate import LEGS, measure
from smartdish_mvp_ecm_route_reversal_review import (
    lerp, odom_by_state, read_json, read_rows, route, server_pid, thread_metrics,
)
from smartdish_qw_p4_mppi import normalized_digest
from smartdish_qw_to_return_p0 import sha256

SESSION = "session/"
ARCH = SESSION + "architecture_shadow/"
RAW = SESSION + "raw_stop/"
STATIC = SESSION + "static/"
FILES = {
    SESSION + name for name in ("evidence.json", "launch.log", "motion_pose.jsonl")
} | {ARCH + name for name in ("perf_native.json", "resource_samples.jsonl")} | {
    RAW + name for name in ("nav_events.jsonl", "odom_full.jsonl")
} | {STATIC + name for name in (
    "live_nav2.yaml", "nav_recovery_manifest.json", "transfer_robot.sdf", "world.sdf"
)}
MS_NS = 1_000_000
SEC_NS = 1_000_000_000


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def select_files(archive, expected, root):
    sidecar = archive.with_name(archive.name + ".sha256")
    need(sha256(archive) == sidecar.read_text().split()[0] == expected, "I5_ARCHIVE_SHA")
    seen = set()
    largest = 0
    with tarfile.open(archive, "r|gz") as stream:
        for member in stream:
            path = PurePosixPath(member.name)
            name = path.as_posix()
            need(path.parts and path.parts[0] == "a04_live" and ".." not in path.parts
                 and name not in seen and len(seen) < 3000, "I5_TAR_MEMBER")
            seen.add(name)
            largest = max(largest, member.size)
            relative = PurePosixPath(*path.parts[1:]).as_posix()
            if relative not in FILES | {"SHA256SUMS"}:
                continue
            need(member.isfile() and not member.issparse() and 0 < member.size < 160_000_000,
                 "I5_SELECTED_MEMBER")
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                shutil.copyfileobj(stream.extractfile(member), out)
            need(target.stat().st_size == member.size, "I5_SELECTED_SIZE")

    index = {}
    for line in (root / "SHA256SUMS").read_text().splitlines():
        digest, relative = line.split("  ", 1)
        relative = relative.removeprefix("./")
        need(relative not in index, "I5_INDEX_DUPLICATE")
        index[relative] = digest
    for name in sorted(FILES):
        need((root / name).is_file() and sha256(root / name) == index.get(name),
             "I5_INDEX_MISMATCH")
    return dict(tar_sha256=expected, internal_files=len(index),
                selected_file_count=len(FILES), largest_member_bytes=largest)


def leg_summary(name, span, window, probe, pid, poses, odom):
    start, end = span
    rows = [r for r in probe["native_stats"] if start <= r["steady_ns"] <= end]
    sim = [r["sim_ns"] for r in rows]
    real = [r["real_ns"] for r in rows]
    steps = rows[-1]["iterations"] - rows[0]["iterations"]
    need(steps > 0 and sim[-1] - sim[0] == steps * MS_NS, "I5_PHYSICS_STEP")
    length, edge, points, aligned = route(
        [r for r in poses if r["phase"] == "e-product_" + name], sim[0], sim[-1])
    cpu = thread_metrics(probe["samples"], pid, start, end, window["sim_ns"] / SEC_NS, steps)
    per_step = cpu.get("cpu_us_per_native_step")
    result = dict(rtf=window["native_rtf"], sim_s=window["sim_ns"] / SEC_NS,
                  real_s=window["real_ns"] / SEC_NS, steps=steps,
                  wall_ms_per_step=window["real_ns"] / steps / MS_NS,
                  server_main_cpu_ms_per_step=per_step / 1000 if per_step is not None else None,
                  cpu_sample_wall_s=cpu.get("covered_steady_s"), path_m=length,
                  path_edge_ns=edge, xy_101=points)
    if name == "TO_RETURN":
        real_at_distance = [lerp(sim, real, t) for t in aligned]
        indexes = range(0, 100, 10)
        result["spatial_decile_rtf"] = [
            (aligned[i+10] - aligned[i]) / (real_at_distance[i+10] - real_at_distance[i])
            for i in indexes]
        try:
            result["motion_states"] = odom_by_state(odom, sim[0], sim[-1], sim, real, (.03, .15))
        except ValueError as fault:
            result["motion_state_reason"] = str(fault)
    return result


def review(root, intake):
    evidence = read_json(root / SESSION / "evidence.json")
    source, run = evidence["source_sha"], evidence["run_id"]
    goals = read_rows(root / RAW / "nav_events.jsonl")
    need(len(goals) == 9, "I5_NAV_COUNT")
    spans = {}
    for i, name in enumerate(LEGS):
        a, b, c = goals[i*3:i*3+3]
        need([a["kind"], b["kind"], c["kind"]] == ["accepted", "terminal", "stop_verified"]
             and all((r["source_sha"], r["run_id"], r["leg"], r["goal_uuid"]) ==
                     (source, run, name, a["goal_uuid"]) for r in (a, b, c))
             and b["terminal_status"] == c["terminal_status"] == "SUCCEEDED",
             "I5_NAV_ID")
        spans[name] = (a["steady_ns"], b["steady_ns"])
    probe = read_json(root / ARCH / "perf_native.json")
    metric = measure(probe, spans, source, run)
    resources = read_rows(root / ARCH / "resource_samples.jsonl")
    pid = server_pid((root / SESSION / "launch.log").read_text(errors="replace"), resources)
    poses = read_rows(root / SESSION / "motion_pose.jsonl")
    odom = read_rows(root / RAW / "odom_full.jsonl")
    legs = {name: leg_summary(name, spans[name], metric["windows"][name], probe, pid, poses, odom)
            for name in LEGS}
    sensors = {
        name: [dict(id=node.get("name"), type=node.get("type"),
                    rate=node.findtext("update_rate"), on=node.findtext("always_on"),
                    triggered=node.findtext("camera/triggered"))
               for node in ET.parse(root / STATIC / name).getroot().iter("sensor")]
        for name in ("transfer_robot.sdf", "world.sdf")}
    cfg = yaml.safe_load((root / STATIC / "live_nav2.yaml").read_text())
    recovery = read_json(root / STATIC / "nav_recovery_manifest.json")
    transfer = [{k: r.get(k) for k in ("operation", "status", "entity_ids", "event_sim_ns", "tray_count")}
                for r in evidence["moving"]["transfers"]]
    return dict(source_sha=source, run_id=run, archive=intake, legs=legs, sensors=sensors,
                transfer=transfer, normalized_nav2_sha256=normalized_digest(cfg, recovery),
                ecm_detail=evidence["mvp_ecm_screen"]["detailed_ecm"],
                camera=evidence.get("mvp_camera_observer"),
                all_active=metric["windows"]["ALL_ACTIVE"]["native_rtf"])


def compare_archives(reference, reference_digest, candidate, candidate_digest):
    results = {}
    for name, archive, digest in (("reference", reference, reference_digest),
                                  ("candidate", candidate, candidate_digest)):
        with tempfile.TemporaryDirectory(prefix="smartdish-i5-archive-") as tmp:
            root = Path(tmp)
            results[name] = review(root, select_files(archive, digest, root))
    for leg in LEGS:
        a = results["candidate"]["legs"][leg]
        b = results["reference"]["legs"][leg]
        x = a.pop("xy_101")
        y = b.pop("xy_101")
        a["reference_route_match"] = dict(
            max_gap_m=max(math.dist(i, j) for i, j in zip(x, y)),
            start_gap_m=math.dist(x[0], y[0]), end_gap_m=math.dist(x[-1], y[-1]),
            relative_length_difference=abs(a["path_m"] - b["path_m"]) / b["path_m"])
    return results


def main():
    parser = argparse.ArgumentParser()
    for name in ("reference", "candidate"):
        parser.add_argument("--" + name, type=Path, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    a = parser.parse_args()
    print(json.dumps(compare_archives(a.reference, a.reference_sha256,
                                      a.candidate, a.candidate_sha256), allow_nan=False))


if __name__ == "__main__":
    main()
