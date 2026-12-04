import copy
import hashlib
import tempfile
import types
import unittest
from pathlib import Path
from test_smartdish_qw02_camera_policy import XML
from test_smartdish_qw08_runtime import Tests as QW08Fixture
from smartdish_mvp_g01_camera import *

class MVPTests(unittest.TestCase):
    def test_generated_sdf_and_bridge(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"robot.sdf"
            path.write_text(XML)
            bridge = [dict(ros_topic_name="/scan"),
                      dict(ros_topic_name="/restaurant/rgbd/image"),
                      dict(ros_topic_name="/camera/image_raw",gz_topic_name="camera/image_raw",
                           ros_type_name="sensor_msgs/msg/Image",gz_type_name="gz.msgs.Image",
                           direction="GZ_TO_ROS")]
            saved = copy.deepcopy(bridge)
            data, rows, receipt = overlay_candidate(path, bridge)
            self.assertEqual(path.read_text(), XML)
            self.assertEqual(bridge, saved)
            self.assertEqual(rows[:2], saved[:2])
            self.assertEqual(rows[-1]["ros_topic_name"], TRIGGER)
            self.assertFalse(receipt["product_acceptance"])
            root = ET.fromstring(data)
            self.assertEqual(receipt["sensor_names"], ["hls_lfcd_lds","tb3_imu",TRAY])
            cam = one(root,TRAY)[1].find("camera")
            for k in ("triggered","trigger_topic"): cam.remove(cam.find(k))
            self.assertEqual(ET.tostring(root), ET.tostring(prepare(ET.fromstring(XML),"FRONT_OFF")))
            for bad in ([dict(ros_topic_name=TRIGGER)], [dict(ros_topic_name="/camera/image_raw")]):
                with self.assertRaises(RuntimeError): overlay_candidate(path,bad)
    def fixture(self):
        runtime, ack = QW08Fixture().fixture()
        req = {k:ack[k] for k in ("request_id","stack_id","transfer_id")}
        req.update(capture_id="c",min_sim_stamp_ns=42)
        return runtime, ack, req
    def reserve(self, permit, r, a, q, **kw):
        return permit.reserve(r,a,q,**(dict(phase="CAPTURING",sim_ns=43,now=1.,deadline=6.) | kw))
    def test_off_no_capture(self):
        r,a,q = self.fixture()
        with self.assertRaisesRegex(RuntimeError,"OFF_CAPTURE_FORBIDDEN"):
            self.reserve(CapturePermit("AI_OFF"),r,a,q)
    def test_phase_and_identity_negative(self):
        for phase in ("IDLE","TO_TABLE","TO_RETURN","TO_HOME","LOADING","UNLOADING"):
            r,a,q = self.fixture()
            with self.assertRaisesRegex(RuntimeError,"PHASE"):
                self.reserve(CapturePermit("AI_ON_FIXTURE"),r,a,q,phase=phase)
        for key,bad in (("request_id","other"),("stack_id","other"),("transfer_id","other"),("min_sim_stamp_ns",41)):
            r,a,q = self.fixture(); q[key]=bad
            with self.assertRaises(RuntimeError): self.reserve(CapturePermit("AI_ON_FIXTURE"),r,a,q)
        r,a,q = self.fixture(); r.nav.active=object()
        with self.assertRaisesRegex(RuntimeError,"STOP_OR_AUTHORITY"):
            self.reserve(CapturePermit("AI_ON_FIXTURE"),r,a,q)
        r,a,q = self.fixture(); a["status"]="FAIL"
        with self.assertRaisesRegex(RuntimeError,"LOAD_ACK"):
            self.reserve(CapturePermit("AI_ON_FIXTURE"),r,a,q)
    def test_idempotent_and_diagnostic_only(self):
        r,a,q = self.fixture()
        p = CapturePermit("AI_ON_FIXTURE")
        self.assertEqual(self.reserve(p,r,a,q)["arrival_uuid"],"g")
        self.assertIsNone(self.reserve(p,r,a,q))
        q["capture_id"]="other"
        with self.assertRaisesRegex(RuntimeError,"DUPLICATE_CONFLICT"): self.reserve(p,r,a,q)
        self.assertTrue(p.failed)
        r,a,q = self.fixture()
        self.assertIsNotNone(self.reserve(CapturePermit("OFF_CAMERA_QUALIFICATION"),r,a,q,phase="LOADING"))
    def test_frame_hash_freshness_timeout(self):
        rgb = bytes(RGB_BYTES); digest = hashlib.sha256(rgb).hexdigest()
        good = dict(stamp_ns=44,frame_id="smartdish_tray_optical",rgb=rgb,rgb_sha256=digest)
        for change, witness, now in (({"stamp_ns":43},digest,2.), ({"rgb":b"x"},digest,2.),
                                      ({}, "0"*64,2.), ({},digest,6.)):
            r,a,q = self.fixture(); p=CapturePermit("AI_ON_FIXTURE")
            self.reserve(p,r,a,q)
            with self.assertRaises(RuntimeError):
                p.verify_frame(r,types.SimpleNamespace(**(good|change)),independent_sha256=witness,now=now)
            self.assertTrue(p.failed)
        r,a,q = self.fixture(); p=CapturePermit("AI_ON_FIXTURE")
        self.reserve(p,r,a,q)
        self.assertEqual(p.verify_frame(r,types.SimpleNamespace(**good),independent_sha256=digest,now=2.)["rgb_sha256"],digest)
        with self.assertRaisesRegex(RuntimeError,"FRAME_AUTHORITY"):
            p.verify_frame(r,types.SimpleNamespace(**good),independent_sha256=digest,now=2.)

if __name__ == "__main__": unittest.main()
