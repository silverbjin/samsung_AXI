"""G01 component candidate. No launcher/claim authority; QA_FULL is the default.
Reuse the qualified QW08 journal and live STOP/CM guards, never its OFF
automatic post-LOAD capture for normal MVP OFF service.
"""
import hashlib
import math
from xml.etree import ElementTree as ET
from smartdish_qw02_camera_policy import (
    prepare, sensors, one, FRONT, TRAY, TRIGGER, verify_product_sensor_baseline,
)
from smartdish_qw08_runtime import load_identity, guard

PROFILE = "MVP_LIGHT"
SCOPE = "MVP_G01_CAMERA_COMPONENT_NOT_PRODUCT_ACCEPTANCE"
RGB_BYTES = 640 * 480 * 3
FRONT_TOPICS = {"camera/image_raw", "/camera/image_raw"}

def need(ok, fault):
    if not ok:
        raise RuntimeError("MVP_G01_" + fault)

def overlay_candidate(source, bridge):
    """Return generated XML and bridge config; never mutate input or installed model.
    Keep legacy RGBD entries pending actual endpoint/consumer audit.
    Reject ambiguous front bridges rather than deleting unrelated topics.
    """
    baseline = verify_product_sensor_baseline(source)
    raw = source.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == baseline["original_sha256"], "SOURCE_DRIFT")
    candidate = prepare(ET.fromstring(raw), "MVP_LIGHT_640")
    result = []
    removed = []
    for row in bridge:
        ros, gz = row.get("ros_topic_name"), row.get("gz_topic_name")
        need(ros != TRIGGER and gz != TRIGGER, "DUPLICATE_TRIGGER_BRIDGE")
        if ros in FRONT_TOPICS or gz in FRONT_TOPICS:
            need(gz in FRONT_TOPICS and row.get("ros_type_name") == "sensor_msgs/msg/Image"
                 and row.get("gz_type_name") == "gz.msgs.Image"
                 and row.get("direction") == "GZ_TO_ROS", "AMBIGUOUS_FRONT_BRIDGE")
            removed.append(dict(row))
        else:
            result.append(dict(row))
    need(len(removed) <= 1, "DUPLICATE_FRONT_BRIDGE")
    result.append(dict(ros_topic_name=TRIGGER, gz_topic_name=TRIGGER,
                       ros_type_name="std_msgs/msg/Bool", gz_type_name="gz.msgs.Boolean",
                       direction="ROS_TO_GZ"))
    tray = one(candidate, TRAY)[1]
    need(not any(s.get("name") == FRONT for _, s in sensors(candidate))
         and tray.findtext("camera/triggered") == "true"
         and tray.findtext("camera/trigger_topic") == TRIGGER
         and (tray.findtext("camera/image/width"), tray.findtext("camera/image/height"))
         == ("640", "480"), "SDF_POLICY")
    data = ET.tostring(candidate, encoding="utf-8", xml_declaration=True)
    need(source.read_bytes() == raw, "SOURCE_DRIFT")
    return data, result, dict(profile=PROFILE, scope=SCOPE, front_rgb=False,
        tray_policy="REQUEST_ONLY_640X480", ai_off_frames=0, packed_rgb_bytes=RGB_BYTES,
        original_sha256=baseline["original_sha256"], candidate_sha256=hashlib.sha256(data).hexdigest(),
        removed_front_bridges=removed, sensor_names=[s.get("name") for _, s in sensors(candidate)],
        product_acceptance=False)

class CapturePermit:
    """Single-use authorization for ONE loaded transaction; no publisher here.
    Call from A's authority executor with the trusted D phase, not from arbitrary
    DDS request fields. Commit the returned identity before publishing a trigger.
    A duplicate request is a no-op; a failed attempt is never re-armed.
    """
    def __init__(self, mode):
        need(mode in ("AI_OFF", "AI_ON_FIXTURE", "AI_ON", "OFF_CAMERA_QUALIFICATION"), "MODE")
        self.mode = mode
        self.identity = None
        self.completed = False
        self.failed = False
        self.trigger_sim_ns = None
        self.deadline = None

    def reserve(self, runtime, ack, request, *, phase, sim_ns, now, deadline):
        need(not self.failed, "FAILED_LATCH")
        try:
            need(self.mode != "AI_OFF", "OFF_CAPTURE_FORBIDDEN")
            expected = "LOADING" if self.mode == "OFF_CAMERA_QUALIFICATION" else "CAPTURING"
            need(phase == expected, "PHASE")
            ident = load_identity(runtime, ack)
            guard(runtime, ident["request_id"])
            for k in ("request_id", "stack_id", "transfer_id"):
                need(request.get(k) == ident[k], "REQUEST_BINDING")
            cid = request.get("capture_id")
            need(type(cid) is str and 0 < len(cid) <= 128, "CAPTURE_ID")
            need(type(request.get("min_sim_stamp_ns")) is int
                 and request["min_sim_stamp_ns"] == ident["load_event_ns"], "LOAD_STAMP")
            ident = dict(ident, capture_id=cid)
            if self.identity is not None:
                need(self.identity == ident, "DUPLICATE_CONFLICT")
                return None
            need(type(sim_ns) is int and sim_ns >= ident["load_event_ns"], "TRIGGER_CLOCK")
            need(math.isfinite(now) and math.isfinite(deadline) and 0 < deadline - now <= 5, "DEADLINE")
            self.identity = ident
            self.trigger_sim_ns = sim_ns
            self.deadline = deadline
            return dict(ident, trigger_sim_ns=sim_ns, scope=SCOPE)
        except Exception:
            self.failed = True
            raise

    def verify_frame(self, runtime, frame, *, independent_sha256, now):
        """Require actual packed RGB and independent DDS witness; no synthetic ACK."""
        need(not self.failed and not self.completed and self.identity is not None, "FRAME_AUTHORITY")
        try:
            guard(runtime, self.identity["request_id"])
            need(math.isfinite(now) and now < self.deadline, "FRAME_DEADLINE")
            need(type(frame.stamp_ns) is int and frame.stamp_ns > self.trigger_sim_ns
                 and frame.frame_id == "smartdish_tray_optical", "FRAME_IDENTITY")
            need(type(frame.rgb) is bytes and len(frame.rgb) == RGB_BYTES, "FRAME_BYTES")
            digest = hashlib.sha256(frame.rgb).hexdigest()
            need(digest == frame.rgb_sha256 == independent_sha256, "FRAME_HASH")
            self.completed = True
            return dict(self.identity, image_stamp_ns=frame.stamp_ns, frame_id=frame.frame_id,
                        width=640, height=480, packed_rgb_bytes=RGB_BYTES, rgb_sha256=digest)
        except Exception:
            self.failed = True
            raise
