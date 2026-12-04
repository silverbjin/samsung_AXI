"""Read-only stationary Gazebo GPU diagnostic probes."""
import json
import math
import os
import signal
import sys
import threading
import time
from pathlib import Path

from smartdish_e_perf_probe import ns
from smartdish_qw_to_return_p2_schedstat import delta, snapshot


def read_sensor_rows(path, start_ns, end_ns):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    return {k: [r for r in rows if r["sensor"] == k and start_ns <= r["wall_ns"] <= end_ns]
            for k in ("scan", "image")}


def scan_summary(rows):
    if not rows:
        return {"count": 0}
    sim_seconds = (rows[-1]["sim_ns"] - rows[0]["sim_ns"]) / 1e9
    wall_seconds = (rows[-1]["wall_ns"] - rows[0]["wall_ns"]) / 1e9
    shapes = {tuple(r["shape"]) for r in rows}
    return {
        "count": len(rows),
        "sim_hz": (len(rows) - 1) / sim_seconds if sim_seconds > 0 else None,
        "wall_hz": (len(rows) - 1) / wall_seconds if wall_seconds > 0 else None,
        "shapes": sorted(shapes),
        "min_finite_ranges": min(r["finite_ranges"] for r in rows),
        "strict_sim_stamps": all(a["sim_ns"] < b["sim_ns"] for a, b in zip(rows, rows[1:])),
    }


class ProcSampler:
    def __init__(self, pids):
        self.pids = pids
        self.rows = []
        self.stop = threading.Event()
        self.worker = threading.Thread(target=self.sample, daemon=True)
        self.worker.start()

    def sample(self):
        while not self.stop.is_set():
            start = time.monotonic_ns()
            entry = {role: snapshot(pid, limit=512) for role, pid in self.pids.items()}
            end = time.monotonic_ns()
            self.rows.append({"begin_ns": start, "end_ns": end, "roles": entry})
            self.stop.wait(max(0, 1 - (end - start) / 1e9))

    def close(self):
        self.stop.set()
        self.worker.join(4)
        return not self.worker.is_alive()

    def summary(self, start_ns, end_ns, real_ns, sim_ns):
        inside = [r for r in self.rows if start_ns <= r["begin_ns"] and r["end_ns"] <= end_ns]
        if len(inside) < 2:
            return {"status": "NOT_MEASURED", "samples": len(inside)}
        out = {}
        elapsed = (inside[-1]["begin_ns"] - inside[0]["begin_ns"]) / 1e9
        for role in self.pids:
            first, last = (s["roles"][role] for s in (inside[0], inside[-1]))
            key = lambda r: (r["pid"], r["pid_start_ticks"], r["tid"], r["tid_start_ticks"])
            previous = {key(r): r for r in first["rows"]}
            hz = first["ticks_per_s"]
            rows = []
            for r in last["rows"]:
                old = previous.get(key(r))
                if old is None or r["cpu_ticks"] < old["cpu_ticks"]:
                    continue
                sched = delta(old, r)
                rows.append({"tid": r["tid"], "name": r["comm"], "leader": r["pid"] == r["tid"],
                             "cpu_s": (r["cpu_ticks"] - old["cpu_ticks"]) / hz,
                             "runnable_wait_s": sched["runqueue_wait_ns"] / 1e9
                             if sched and sched["runqueue_wait_ns"] is not None else None})
            cpu = sum(r["cpu_s"] for r in rows)
            waits = [r["runnable_wait_s"] for r in rows if r["runnable_wait_s"] is not None]
            out[role] = {"threads_matched": len(rows), "cpu_s": cpu, "cpu_s_per_wall_s": cpu / elapsed,
                         "cpu_s_per_sim_s_estimate": cpu / elapsed * real_ns / sim_ns,
                         "runnable_wait_thread_s": sum(waits) if waits else None,
                         "sched_threads": len(waits),
                         "top_threads": sorted(rows, key=lambda r: -r["cpu_s"])[:8],
                         "truncated": first["truncated"] or last["truncated"]}
        return {"samples": len(inside), "covered_wall_s": elapsed,
                "probe_cpu_accounting": "MATCHED_THREADS_IN_OBSERVED_WINDOW",
                "total_probe_wall_ms": sum(r["end_ns"] - r["begin_ns"] for r in inside) / 1e6,
                "roles": out}


def render_log(path):
    log = path / ".gz/rendering/ogre2.log"
    if not log.exists():
        return {"status": "NOT_MEASURED"}
    lines = [ln for ln in log.read_text(errors="replace").splitlines()
             if any(token in ln for token in ("GL_RENDERER", "GL_VENDOR", "GL_VERSION", "FSAA"))][:20]
    return {"status": "MEASURED" if any("GL_RENDERER" in ln for ln in lines) else "NO_RENDERER_LINE",
            "lines": lines}


def capture(path):
    if not os.environ.get("GZ_PARTITION", "").startswith("mvp_ecm_detail_"):
        raise ValueError("ECM_GPU_PROBE_PARTITION")
    from gz.transport13 import Node
    from gz.msgs10.image_pb2 import Image
    from gz.msgs10.laserscan_pb2 import LaserScan

    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    mutex = threading.Lock()
    with path.open("x", buffering=1) as stream:
        def write(row):
            with mutex:
                if not stop.is_set():
                    stream.write(json.dumps(row) + "\n")

        def scan(msg):
            at = time.monotonic_ns()
            write({"sensor": "scan", "sim_ns": ns(msg.header.stamp), "wall_ns": at,
                   "shape": [msg.count, msg.vertical_count, len(msg.ranges)],
                   "finite_ranges": sum(math.isfinite(x) for x in msg.ranges)})

        def image(msg):
            write({"sensor": "image", "sim_ns": ns(msg.header.stamp), "wall_ns": time.monotonic_ns()})

        node = Node()
        if not node.subscribe(LaserScan, "/scan", scan) or not node.subscribe(
                Image, "/smartdish/tray/image_raw", image):
            raise RuntimeError("ECM_GPU_PROBE_SUBSCRIBE")
        stop.wait(155)
        with mutex:
            stop.set()


if __name__ == "__main__":
    capture(Path(sys.argv[1]))
