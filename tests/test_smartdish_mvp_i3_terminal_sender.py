import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smartdish_mvp_i3_terminal_sender as sender


EVENT = dict(event_id="a" * 64, source_sha="b" * 40, job_id="job_abcd",
             proof=dict(review_commit="c" * 40))
PIN = "d" * 40
RUN = dict(id=123, status="completed", conclusion="success")
ACK = dict(event_id=EVENT["event_id"], state="DUPLICATE_NOOP",
           dispatch_authorized=False, next="READY")


class SenderTests(unittest.TestCase):
    def test_durable_ack_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d, \
                patch.object(sender, "matching", side_effect=[None, RUN]), \
                patch.object(sender, "head", return_value=PIN), \
                patch.object(sender, "api") as post, \
                patch.object(sender, "artifact", return_value=(2, "e" * 64,
                    {"mvp-i3-terminal.json": json.dumps(ACK).encode()})):
            result = sender.deliver(EVENT, PIN, Path(d))
            again = sender.deliver(EVENT, PIN, Path(d))
            self.assertEqual(result["state"], "ACK_STORED")
            self.assertEqual(again["state"], "ACK_ALREADY_STORED")
            self.assertEqual(result["ack_run"], 123)
            post.assert_called_once()

    def test_lost_post_response_reuses_discovered_run(self):
        with tempfile.TemporaryDirectory() as d, \
                patch.object(sender, "matching", side_effect=[None, RUN]), \
                patch.object(sender, "head", return_value=PIN), \
                patch.object(sender, "api", side_effect=subprocess.TimeoutExpired("gh", 60)) as post, \
                patch.object(sender, "artifact", return_value=(2, "e" * 64,
                    {"mvp-i3-terminal.json": json.dumps(ACK).encode()})):
            with self.assertRaises(subprocess.TimeoutExpired):
                sender.deliver(EVENT, PIN, Path(d))
            self.assertEqual(sender.deliver(EVENT, PIN, Path(d))["state"], "ACK_STORED")
            post.assert_called_once()

    def test_bad_ack_is_rejected(self):
        with tempfile.TemporaryDirectory() as d, \
                patch.object(sender, "matching", return_value=RUN), \
                patch.object(sender, "api") as post, \
                patch.object(sender, "artifact", return_value=(2, "e" * 64,
                    {"mvp-i3-terminal.json": json.dumps(ACK | {"event_id": "x"}).encode()})):
            with self.assertRaisesRegex(ValueError, "RELAY_ACK_IDENTITY"):
                sender.deliver(EVENT, PIN, Path(d))
            post.assert_not_called()

    def test_controller_drift_stops_before_sending(self):
        with tempfile.TemporaryDirectory() as d, \
                patch.object(sender, "matching", return_value=None), \
                patch.object(sender, "head", return_value="e" * 40), \
                patch.object(sender, "api") as post:
            with self.assertRaisesRegex(ValueError, "STALE_CONTROLLER"):
                sender.deliver(EVENT, PIN, Path(d))
            post.assert_not_called()
