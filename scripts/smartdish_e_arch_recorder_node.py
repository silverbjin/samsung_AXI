#!/usr/bin/env python3
"""Separate ROS 2 shadow process; raw CDR subscriptions only."""
import argparse
import json
import signal
import time
from pathlib import Path
from smartdish_e_arch_observation import RawRecorder


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--source-sha", required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--capacity", type=int, default=4096)
    p.add_argument("--gzip", action="store_true")
    a = p.parse_args()
    from rclpy import init, shutdown, create_node
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
    from rosidl_runtime_py.utilities import get_message
    config = json.loads(Path(a.manifest).read_text())
    if not isinstance(config, list) or not config:
        raise ValueError("ARCH_EMPTY_SUBSCRIPTIONS")
    names = set()
    for item in config:
        if item["topic"] in names or not item["topic"].startswith("/"):
            raise ValueError("ARCH_DUPLICATE_OR_RELATIVE_TOPIC")
        names.add(item["topic"])
        if item["qos"] not in ("sensor", "reliable", "transient"):
            raise ValueError("ARCH_QOS")
    recorder = RawRecorder(a.out, a.source_sha, a.run_id, a.capacity, compressed=a.gzip)
    stop = False
    def on_signal(*_):
        nonlocal stop
        stop = True
    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)
    node = None
    executor = None
    initialized = False
    receipt = None
    from smartdish_e_arch_startup_data import RawStartup, enabled
    startup = RawStartup(Path(a.out)/"startup_data.json",a.source_sha,a.run_id) if enabled() else None
    try:
        init(signal_handler_options=SignalHandlerOptions.NO)
        initialized = True
        node = create_node("smartdish_e_arch_shadow_recorder")
        def callback_for(topic, typ):
            def callback(raw):
                at=time.monotonic_ns()
                ok=recorder.offer(topic, typ, raw, at)
                if startup is not None and ok:startup.receive(topic,at/1e9)
            return callback
        for item in config:
            qos = QoSProfile(depth=100,
                reliability=ReliabilityPolicy.BEST_EFFORT if item["qos"] == "sensor" else ReliabilityPolicy.RELIABLE,
                durability=DurabilityPolicy.TRANSIENT_LOCAL if item["qos"] == "transient" else DurabilityPolicy.VOLATILE)
            node.create_subscription(get_message(item["type"]), item["topic"],
                callback_for(item["topic"], item["type"]), qos, raw=True)
        executor = SingleThreadedExecutor()
        if not executor.add_node(node):
            raise RuntimeError("ARCH_RECORDER_EXECUTOR_ADD")
        (Path(a.out) / "ready.json").write_text(json.dumps(dict(scope="SHADOW_ONLY", topics=sorted(names))))
        while not stop and recorder.writer_error is None:
            executor.spin_once(timeout_sec=.05)
            if startup is not None:
                startup.publish(time.monotonic(),recorder)
                if startup.finished:startup=None
    finally:
        try:
            if executor is not None:
                executor.remove_node(node)
                if not executor.shutdown(timeout_sec=2):
                    raise RuntimeError("ARCH_RECORDER_EXECUTOR_SHUTDOWN")
        finally:
            try:
                if node is not None:
                    node.destroy_node()
                if initialized:
                    shutdown()
            finally:
                receipt = recorder.close()
    return 0 if receipt["recorder_integrity"] == "COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
