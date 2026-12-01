"""L0 focused boundary checks; no ROS / Gazebo required."""
import base64
import hashlib
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from smartdish_e_arch_observation import RawBuffer, RawRecorder
from smartdish_e_arch_fault_policy import classify, FaultClass, shadow_disposition
from smartdish_e_product_pose_window import PoseWindow


class TestShadow(unittest.TestCase):
    def test_old_join_red_remains_mixed(self):
        w = PoseWindow("robot")
        w.push(dict(name="robot", sim_ns=80_250_000_000, steady_s=10.0))
        w.push(dict(name="robot", sim_ns=80_450_000_000, steady_s=10.439147))
        with self.assertRaisesRegex(RuntimeError, "E_PENDING_ROBOT_POSE_STALE"):
            w.guard_age(10.504816)
        self.assertEqual(classify("E_PENDING_ROBOT_POSE_STALE"), FaultClass.MIXED)
        self.assertEqual(shadow_disposition("E_PENDING_ROBOT_POSE_STALE")["motion_authorization"], "NONE")

    def test_fault_classes(self):
        for code, expected in [("ACTUAL_MOVING_CLEARANCE", FaultClass.SAFETY),
            ("DISH_RELATIVE_POSE_LIMIT", FaultClass.SAFETY),
            ("RAW_DISH_POSE_STALE", FaultClass.REQUIRED_OBSERVATION),
            ("E_POSE_QUEUE_OVERFLOW:robot", FaultClass.MIXED),
            ("ARCH_RAW_WRITE_ERROR", FaultClass.RECORDER),
            ("UNRECOGNIZED", FaultClass.UNKNOWN), (None, FaultClass.UNKNOWN)]:
            self.assertEqual(classify(code), expected)
            self.assertEqual(shadow_disposition(code)["existing_live_guard"], "UNCHANGED")
            self.assertEqual(shadow_disposition(code)["release_status"], "HOLD_OR_FAIL")

    def test_queue_overflow_no_overwrite(self):
        q = RawBuffer(1)
        self.assertTrue(q.offer("/tf", "tf2_msgs/msg/TFMessage", b"a", 1))
        self.assertFalse(q.offer("/tf", "tf2_msgs/msg/TFMessage", b"b", 2))
        self.assertEqual((q.received, q.dropped), (2, 1))
        self.assertEqual(q.queue.get_nowait(), (1, "/tf", "tf2_msgs/msg/TFMessage", b"a", 1))
        self.assertTrue(q.offer("/tf", "tf2_msgs/msg/TFMessage", b"c", 3))
        self.assertEqual(q.queue.get_nowait()[0], 3)

    def test_original_bytes_and_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            recorder = RawRecorder(out, "a"*40, "fixture", 16)
            payload = bytes(range(256))
            self.assertTrue(recorder.offer("/tf", "tf2_msgs/msg/TFMessage", payload, 123))
            receipt = recorder.close()
            self.assertEqual(receipt["recorder_integrity"], "COMPLETE")
            self.assertEqual(receipt["release_status"], "HOLD_INDEPENDENT_QA_REQUIRED")
            raw = (out / "raw_dds.jsonl").read_bytes()
            row = json.loads(raw)
            self.assertEqual(base64.b64decode(row["cdr_base64"]), payload)
            self.assertEqual(row["receive_steady_ns"], 123)
            self.assertEqual(row["cdr_sha256"], hashlib.sha256(payload).hexdigest())
            self.assertEqual(receipt["raw_sha256"], hashlib.sha256(raw).hexdigest())

    def test_gzip_preserves_logical_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"run"
            rec=RawRecorder(out,"a"*40,"gzip",16,compressed=True)
            for i in range(5):
                self.assertTrue(rec.offer("/tf","tf2_msgs/msg/TFMessage",bytes(range(256)),i))
            receipt=rec.close()
            raw=gzip.decompress((out/"raw_dds.jsonl.gz").read_bytes())
            self.assertEqual(receipt["recorder_integrity"],"COMPLETE")
            self.assertEqual(receipt["raw_sha256"],hashlib.sha256(raw).hexdigest())
            self.assertEqual(receipt["raw_compression"],"gzip")
            self.assertEqual([base64.b64decode(json.loads(l)["cdr_base64"]) for l in raw.splitlines()],[bytes(range(256))]*5)

    def test_event_only_contact_manifest(self):
        from smartdish_e_arch_session_shadow import manifest
        rows={r["topic"]:r for r in manifest({"/contact/c000":{},"/contact/c025":{}})}
        self.assertFalse(rows["/contact/c000"]["required"])
        self.assertFalse(rows["/contact/c025"]["required"])
        self.assertTrue(rows["/collection/request"]["required"])
        self.assertTrue(rows["/scan"]["required"])

    def test_request_gate_requires_named_raw_recorder_in_shadow(self):
        from smartdish_e_arch_request_transport import evaluate_endpoints,D,A,RECORDER
        def ep(n,**kw):return dict(name=n,namespace="/",type="std_msgs/msg/String",reliable=True,volatile=True)|kw
        d,a,r=[ep(n) for n in (D,A,RECORDER)]
        self.assertTrue(evaluate_endpoints([d,a],2)["ready"])
        self.assertFalse(evaluate_endpoints([d,a],2,require_shadow=True)["ready"])
        self.assertFalse(evaluate_endpoints([d,r],2,require_shadow=True)["ready"])
        self.assertFalse(evaluate_endpoints([d,a,r],2,require_shadow=True)["ready"])
        self.assertFalse(evaluate_endpoints([d,a,r,r],4,require_shadow=True)["ready"])
        self.assertFalse(evaluate_endpoints([d,a,ep(RECORDER,namespace="/wrong")],3,require_shadow=True)["ready"])
        self.assertFalse(evaluate_endpoints([d,a,ep(RECORDER,reliable=False)],3,require_shadow=True)["ready"])
        self.assertTrue(evaluate_endpoints([d,a,r],3,require_shadow=True)["ready"])

    def test_empty_is_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            recorder = RawRecorder(Path(tmp)/"run", "a"*40, "empty")
            self.assertEqual(recorder.close()["recorder_integrity"], "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
