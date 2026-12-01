"""L1 actual Jazzy DDS, separate process, exact TF edge stamp and CDR audit."""
import base64
import hashlib
import gzip
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import rclpy
from rclpy.serialization import deserialize_message
from rclpy.qos import QoSProfile, ReliabilityPolicy
from geometry_msgs.msg import TransformStamped
from tf2_msgs.msg import TFMessage

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=False)
manifest = out / "manifest.json"
manifest.write_text(json.dumps([dict(topic="/tf", type="tf2_msgs/msg/TFMessage", qos="reliable")]))
run = out / "recorder"
compressed = "--gzip" in sys.argv[2:]
pin = os.environ["GITHUB_SHA"]
proc = subprocess.Popen([sys.executable, str(root/"scripts/smartdish_e_arch_recorder_node.py"),
    "--manifest", str(manifest), "--out", str(run), "--source-sha", pin, "--run-id", "arch-dds-fixture", *(["--gzip"] if compressed else [])])
rclpy.init()
node = rclpy.create_node("arch_fixture_tf_publisher")
pub = node.create_publisher(TFMessage, "/tf", QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE))
try:
    until = time.monotonic() + 20
    while not ((run/"ready.json").exists() and pub.get_subscription_count() >= 1):
        assert proc.poll() is None and time.monotonic() < until, "ARCH_DDS_DISCOVERY"
        rclpy.spin_once(node, timeout_sec=.1)
    expected = set()
    for i, (parent, child) in enumerate([("map", "odom"), ("odom", "base_footprint")], 1):
        t = TransformStamped()
        t.header.frame_id, t.child_frame_id = parent, child
        t.header.stamp.sec, t.header.stamp.nanosec = 80, 250_000_000 + i
        t.transform.translation.x = float(i)
        t.transform.rotation.w = 1.
        expected.add((parent, child, 80, 250_000_000+i, float(i)))
        pub.publish(TFMessage(transforms=[t]))
        rclpy.spin_once(node, timeout_sec=.2)
    # Wait on actual persisted receive count, bounded; no success by sleep alone.
    deadline = time.monotonic()+10
    while True:
        p = run/"raw_dds.jsonl"
        if p.exists() and p.read_bytes().count(b"\n") >= len(expected):
            break
        # Writer buffers until close; DDS delivery itself is checked after close.
        if time.monotonic() >= deadline:
            break
        assert proc.poll() is None
        rclpy.spin_once(node, timeout_sec=.1)
finally:
    node.destroy_node()
    rclpy.shutdown()
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
    try:
        rc = proc.wait(timeout=20)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise
assert rc == 0, ("ARCH_RECORDER_EXIT", rc)
receipt = json.loads((run/"receipt.json").read_text())
raw = gzip.decompress((run/"raw_dds.jsonl.gz").read_bytes()) if compressed else (run/"raw_dds.jsonl").read_bytes()
assert receipt["raw_sha256"] == hashlib.sha256(raw).hexdigest()
assert receipt["source_sha"] == pin and receipt["run_id"] == "arch-dds-fixture"
assert receipt["recorder_integrity"] == "COMPLETE" and receipt["dropped"] == 0
seen = set()
rows = [json.loads(line) for line in raw.splitlines()]
assert len(rows) == len(expected) == receipt["received"] == receipt["written"]
for row in rows:
    payload = base64.b64decode(row["cdr_base64"], validate=True)
    assert row["cdr_sha256"] == hashlib.sha256(payload).hexdigest()
    assert row["topic"] == "/tf" and row["receive_steady_ns"] > 0
    for t in deserialize_message(payload, TFMessage).transforms:
        seen.add((t.header.frame_id, t.child_frame_id, t.header.stamp.sec,
                  t.header.stamp.nanosec, t.transform.translation.x))
assert seen == expected, (seen, expected)
print("ARCH_SHADOW_DDS_PASS: exact edge headers and CDR integrity, not Gazebo or safety qualification")
