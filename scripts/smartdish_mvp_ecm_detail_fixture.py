#!/usr/bin/env python3
"""Run the ECM function-cost fixture on WSL2 without starting product control."""
import argparse
import csv
import fcntl
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from xml.etree import ElementTree as ET

from smartdish_qw02_auto_sensor_route import idle
from smartdish_qw02_camera_screen import capture_stats
from smartdish_qw02_shutdown_discriminator import call, finish, sha
from smartdish_qw_to_return_p1 import POSE, need, pose_check
from smartdish_e_arch_resource_probe import subtree
from smartdish_e_rtf80_gate import window

BASE_PIN = "846eb0055fb16d8eaebd6cbc913592fc24774e1e"
BASE_RUN = "20261204T064200Z-306005"
ARCHIVE_SHA = "5abc7cde0e0c634e89afe5740375e0e322e70379578e68a6f4bf2ff0913a2c20"
ORIGINAL_PLUGIN_SHA = "de796421570dda5870531bad8c0fd61caca8129630c8c732bf91849e4265bc4f"
NS = 10**9


def scene(base):
    run = base / "runs" / BASE_RUN
    need(sha(run / "a04-live.tar.gz") == ARCHIVE_SHA, "ECM_FIXTURE_ARCHIVE_SHA")
    original = run / "a04_live"
    index = {name.removeprefix("./"): checksum for checksum, name in
             (line.split(maxsplit=1) for line in (original / "SHA256SUMS").read_text().splitlines())}
    session = original / "session"
    world_path = session / "static/world.sdf"
    robot_path = session / "static/transfer_robot.sdf"
    dishes = sorted((session / "product_receipts/physical").glob("*/smartdish_product_dish_*.sdf"))
    need(len(dishes) == 3, "ECM_FIXTURE_DISH_COUNT")
    for path in (world_path, robot_path, *dishes):
        need(sha(path) == index.get(str(path.relative_to(original))), "ECM_FIXTURE_INPUT_SHA")
    world = ET.parse(world_path)
    robot = ET.parse(robot_path).getroot().find("model")
    robot.set("name", "waffle_pi")
    x, y, z, yaw = POSE
    robot.find("pose").text = f"{x} {y} {z} 0 0 {yaw}"
    world.find("world").append(robot)
    for p in dishes:
        world.find("world").append(ET.parse(p).getroot().find("model"))
    return world


def profile_delta(path, enabled):
    snapshots = {}
    with path.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            stage = row.pop("stage")
            steps = int(row.pop("active_steps"))
            row.pop("iteration")
            snapshot = snapshots.setdefault(steps, {})
            need(stage not in snapshot, "ECM_FIXTURE_DUPLICATE_STAGE")
            snapshot[stage] = {k: int(v) for k, v in row.items()}
    start, end = (snapshots[n] for n in (4096, 12288))
    need(start.keys() == end.keys(), "ECM_FIXTURE_PROFILE_STAGE_SET")
    delta = {stage: {k: end[stage][k] - vals[k] for k in vals}
             for stage, vals in start.items() if stage != "timer_overhead"}
    need(all(min(x.values()) >= 0 and x["cpu_errors"] == 0 for x in delta.values()),
         "ECM_FIXTURE_PROFILE_CLOCK")
    if enabled:
        need(delta["post_update_detail"]["calls"] == 8192
             and delta["tick_tsv_stream"]["calls"] == 8192
             and delta["world_pose"]["calls"] == 4 * 8192, "ECM_FIXTURE_DETAIL_COVERAGE")
    else:
        need(all(x["calls"] == 0 for x in delta.values()), "ECM_FIXTURE_OFF_DETAIL")
    return {"active_steps": 8192, "detail_cost": delta, "timer_overhead": start["timer_overhead"]}


def gui_render_ready(gui, server):
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline and gui.poll() is None and server.poll() is None:
        for row in subtree(gui.pid):
            tasks = Path("/proc") / str(row["pid"]) / "task"
            for task in tasks.glob("*/comm"):
                try:
                    if task.read_text().strip() == "QSGRenderThread":
                        return time.monotonic_ns()
                except OSError:
                    continue
        time.sleep(.2)
    raise RuntimeError("ECM_FIXTURE_GUI_RENDER_NOT_READY")


def arm(name, path, base, plugin, enabled, instrumented, gui_config, server_driver=None):
    need(idle(), "ECM_FIXTURE_EXISTING_SIMULATION")
    path.mkdir()
    tree = scene(base)
    observer = tree.find("./world/plugin[@name='smartdish::A04Observer']")
    observer.set("filename", str(plugin))
    observer.find("output").text = str(path / "ecm")
    ET.SubElement(observer, "detailed_ecm").text = str(enabled).lower()
    if instrumented:
        ET.SubElement(observer, "detail_profile").text = "true"
    world = path / "world.sdf"
    tree.write(world, encoding="utf-8", xml_declaration=True)
    env = os.environ | {"GZ_PARTITION": f"mvp_ecm_detail_{os.getpid()}_{name}",
                        "GALLIUM_DRIVER": "d3d12", "MESA_D3D12_DEFAULT_ADAPTER_NAME": "NVIDIA"}
    for key in ("LIBGL_ALWAYS_SOFTWARE", "LIBGL_ALWAYS_INDIRECT", "MESA_LOADER_DRIVER_OVERRIDE"):
        env.pop(key, None)
    rc, share = call(["ros2", "pkg", "prefix", "--share", "turtlebot3_gazebo"], env)
    need(rc == 0 and Path(share.strip()).is_dir(), "ECM_FIXTURE_OVERLAY")
    env["GZ_SIM_RESOURCE_PATH"] = str(Path(share.strip()) / "models") + ":" + env.get("GZ_SIM_RESOURCE_PATH", "")
    result = {"arm": name, "plugin_sha256": sha(plugin), "world_sha256": sha(world),
              "detailed_ecm": enabled, "instrumented": instrumented, "gui": gui_config is not None}
    server_env = gui_env = env
    if server_driver is not None:
        from smartdish_mvp_ecm_gpu_probe import ProcSampler, read_sensor_rows, render_log, scan_summary
        server_home, gui_home = path / "server-render", path / "gui-render"
        server_home.mkdir()
        gui_home.mkdir()
        server_env = env | {"GALLIUM_DRIVER": server_driver, "GZ_HOMEDIR": str(server_home)}
        gui_env = env | {"GZ_HOMEDIR": str(gui_home)}
        result["requested_drivers"] = {"server": server_driver, "gui": env["GALLIUM_DRIVER"]}
        result["clock_anchor"] = {"utc_ns": time.time_ns(), "steady_ns": time.monotonic_ns()}
    rows = []
    server = collector = thread = gui = sampler = sensor = None
    with (path / "server.log").open("w") as log, (path / "stats.jsonl").open("w") as stats, \
            (path / "gui.log").open("w") as gui_log:
        try:
            collector = subprocess.Popen(
                ["stdbuf", "-oL", "gz", "topic", "-e", "-t", "/world/restaurant/stats", "--json-output"],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
            thread = threading.Thread(target=capture_stats, args=(collector, rows, stats), daemon=True)
            thread.start()
            if server_driver is not None:
                probe = Path(__file__).with_name("smartdish_mvp_ecm_gpu_probe.py")
                sensor = subprocess.Popen([sys.executable, str(probe), str(path / "sensor.jsonl")],
                                          env=env, stdout=log, stderr=subprocess.STDOUT,
                                          start_new_session=True)
            before = resource.getrusage(resource.RUSAGE_CHILDREN)
            server = subprocess.Popen(["gz", "sim", "-s", "-r", "--iterations", "13000",
                                       "-v2", str(world), "--force-version", "8"],
                                      env=server_env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            if gui_config is not None:
                config = path / "gui.config"
                shutil.copyfile(gui_config, config)
                result["gui_config_sha256_at_start"] = sha(config)
                gui = subprocess.Popen(["gz", "sim", "-g", "--gui-config", str(config),
                                        "-v2", "--force-version", "8"], env=gui_env,
                                       stdout=gui_log, stderr=subprocess.STDOUT, start_new_session=True)
                result["gui_render_ready_ns"] = gui_render_ready(gui, server)
            if server_driver is not None:
                sampler = ProcSampler({"server": server.pid, "gui": gui.pid})
            result["server_rc"] = server.wait(timeout=150)
            after = resource.getrusage(resource.RUSAGE_CHILDREN)
            result["server_cpu_s"] = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
            if gui is not None:
                need(gui.poll() is None, "ECM_FIXTURE_GUI_EARLY_EXIT")
        finally:
            if sampler is not None:
                result["proc_probe_joined"] = sampler.close()
            if sensor is not None:
                result["sensor_rc"], result["sensor_cleanup_escalated"] = finish(sensor)
            if gui is not None:
                result["gui_rc"], result["gui_cleanup_escalated"] = finish(gui)
            if server is not None:
                finish(server)
            if collector is not None:
                finish(collector)
            if thread is not None:
                thread.join(5)
    # A completed measurement may survive a post-window shutdown fault.
    # Hold any further arm unless the simulation has actually left the host.
    for _ in range(10):
        if idle():
            break
        time.sleep(.5)
    else:
        raise RuntimeError("ECM_FIXTURE_RESIDUAL_SIMULATION")
    result["shutdown"] = "CLEAN" if result["server_rc"] == 0 else "RED"
    covered = [r for r in rows if 4096 <= r["iterations"] <= 12288 and not r["paused"]]
    need(len(covered) >= 60 and covered[-1]["sim_ns"] - covered[0]["sim_ns"] >= 7 * NS,
         "ECM_FIXTURE_NATIVE_COVERAGE")
    if gui is not None:
        need(result["gui_render_ready_ns"] <= covered[0]["steady_ns"]
             and not result["gui_cleanup_escalated"], "ECM_FIXTURE_GUI_WINDOW_COVERAGE")
    result["rtf"] = window(covered, covered[0]["steady_ns"], covered[-1]["steady_ns"])
    need(.95 <= result["rtf"]["native_real_to_steady"] <= 1.05, "ECM_FIXTURE_CLOCK_AGREEMENT")
    if server_driver is not None:
        metric = result["rtf"]
        need(result["proc_probe_joined"], "ECM_GPU_PROBE_JOIN")
        (path / "proc_samples.json").write_text(json.dumps(sampler.rows) + "\n")
        result["renderer"] = {"server": render_log(server_home), "gui": render_log(gui_home)}
        sensor_rows = read_sensor_rows(path / "sensor.jsonl", metric["start_ns"], metric["end_ns"])
        result["scan"] = scan_summary(sensor_rows["scan"])
        result["image_callbacks"] = len(sensor_rows["image"])
        result["proc"] = sampler.summary(metric["start_ns"], metric["end_ns"], metric["real_ns"], metric["sim_ns"])
        need(result["sensor_rc"] == 0 and not result["sensor_cleanup_escalated"], "ECM_GPU_SENSOR_PROBE_FAILED")
    if instrumented:
        result["profile"] = profile_delta(path / "ecm_detail_profile.tsv", enabled)
    if enabled:
        result["stationary_contact_pose"] = pose_check(path / "ecm_ticks.tsv", path / "ecm_pairs.tsv",
                                                      covered[0]["sim_ns"], covered[-1]["sim_ns"], True)
    else:
        need(not (path / "ecm_ticks.tsv").exists() and not (path / "ecm_pairs.tsv").exists(),
             "ECM_FIXTURE_OFF_FILES")
    files = list(path.iterdir())
    if server_driver is not None:
        files.extend(home / ".gz/rendering/ogre2.log" for home in (server_home, gui_home))
    result["files_sha256"] = {str(p.relative_to(path)): sha(p) for p in sorted(files) if p.is_file()}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--metered-only", action="store_true",
                        help="Reuse an already recovered ON_BASE diagnostic outside this run")
    parser.add_argument("--gui", action="store_true", help="Apply only the separate Gazebo GUI client")
    parser.add_argument("--gpu-contrast", choices=("on", "off"),
                        help="Stationary matched server D3D12/llvmpipe comparison with fixed GPU GUI")
    parser.add_argument("--server-driver", choices=("d3d12", "llvmpipe"),
                        help="Select only the remaining arm of a GPU contrast")
    args = parser.parse_args()
    if (args.gpu_contrast and (not args.gui or not args.metered_only)) or (
            args.server_driver and not args.gpu_contrast):
        parser.error("GPU contrast requires --gui --metered-only")
    repo = Path(__file__).resolve().parents[1]
    need(re.fullmatch(r"[a-f0-9]{40}", args.source)
         and subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip() == args.source
         and not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=repo),
         "ECM_FIXTURE_PIN")
    need(os.geteuid() != 0 and os.uname().nodename.lower() == "desktop-edhhfag"
         and os.environ.get("WSL_DISTRO_NAME") == "Ubuntu-24.04" and os.environ.get("DISPLAY"),
         "ECM_FIXTURE_HOST")
    state = Path.home() / ".local/state"
    root = state / "smartdish-rtf-stage-evidence"
    lock = root / "delegated-d.lock"
    need(args.out.is_absolute() and args.out.parent.resolve() == root.resolve()
         and re.fullmatch(r"mvp-ecm-detail-[0-9TZ-]+", args.out.name)
         and lock.is_file() and not lock.is_symlink(), "ECM_FIXTURE_SCOPE")
    with lock.open() as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        need(idle(), "ECM_FIXTURE_EXISTING_SIMULATION")
        args.out.mkdir(exist_ok=False)
        build = args.out / "build"
        base = state / "smartdish-e-product" / BASE_PIN
        original = base / "observer/libsmartdish_a04_observer.so"
        need(sha(original) == ORIGINAL_PLUGIN_SHA, "ECM_FIXTURE_ORIGINAL_PLUGIN")
        gui_config = Path.home() / ".gz/sim/8/gui.config" if args.gui else None
        if gui_config is not None:
            need(args.metered_only and gui_config.is_file(), "ECM_FIXTURE_GUI_CONFIG")
        if not args.gpu_contrast:
            with (args.out / "build.log").open("w") as log:
                subprocess.run(["cmake", "-S", str(repo / "scripts/smartdish_a04_observer"),
                                "-B", str(build), "-DSMARTDISH_A04_DETAIL_PROFILE=ON"],
                               check=True, stdout=log, stderr=subprocess.STDOUT, timeout=80)
                subprocess.run(["cmake", "--build", str(build), "-j2"], check=True,
                               stdout=log, stderr=subprocess.STDOUT, timeout=100)
        metered = build / original.name
        receipt = {"scope": "ECM_STATIONARY_EPISODE_NO_NAVIGATION", "source_sha": args.source,
                   "reference_run": BASE_RUN, "reference_archive_sha256": ARCHIVE_SHA,
                   "motion_authorization": "NONE", "product_acceptance": False, "arms": []}
        arms = [
            ("ON_METERED", metered, True, True, None),
            ("OFF_METERED", metered, False, True, None),
        ]
        if not args.metered_only:
            arms.insert(0, ("ON_BASE", original, True, False, None))
        if args.gpu_contrast:
            enabled = args.gpu_contrast == "on"
            drivers = ("d3d12", "llvmpipe") if enabled else ("llvmpipe", "d3d12")
            arms = [(driver.upper(), original, enabled, False, driver) for driver in drivers
                    if args.server_driver in (None, driver)]
        for name, plugin, enabled, instrumented, driver in arms:
            print("ECM_DETAIL_START", name, flush=True)
            try:
                receipt["arms"].append(arm(name, args.out / name, base, plugin, enabled, instrumented, gui_config, driver))
            except Exception as error:
                receipt["first_fault"] = {"arm": name, "type": type(error).__name__, "reason": str(error)}
                raise
            finally:
                (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        print("ECM_DETAIL_TERMINAL", json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
