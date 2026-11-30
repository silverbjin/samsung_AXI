"""Conservative shadow classification. Not wired to live cancellation.

Historical faults remain MIXED until safety equivalence has been demonstrated
and approved. No disposition here authorizes continued motion or release.
"""
from enum import Enum


class FaultClass(str, Enum):
    SAFETY = "SAFETY"
    REQUIRED_OBSERVATION = "REQUIRED_OBSERVATION"
    PRODUCT = "PRODUCT"
    MIXED = "MIXED_PENDING_SAFETY_PROOF"
    RECORDER = "RECORDER_ONLY_SHADOW"
    UNKNOWN = "UNKNOWN"


_GROUPS = {
    FaultClass.SAFETY: {"E_MOVING_SENSOR_OR_GRAPH", "E_BEFORE_GOAL_SENSOR_STALE",
        "E_BEFORE_GOAL_CM_MARGIN", "ACTUAL_MOVING_CLEARANCE",
        "ACTUAL_MOVING_REGISTRATION", "ACTUAL_ROBOT_TILT", "ACTUAL_VELOCITY_LIMIT",
        "DISH_RELATIVE_POSE_LIMIT", "CONTACT_UNEXPECTED"},
    FaultClass.REQUIRED_OBSERVATION: {"RAW_ROBOT_POSE_STALE", "RAW_DISH_POSE_STALE",
        "NONFINITE_RAW_POSE", "POSE_EPOCH_REVERSED", "CONTACT_UNIDENTIFIED", "ODOM_MISSING",
        "ARCH_SAFETY_HEARTBEAT_MISSING", "ARCH_SAFETY_ID_MISMATCH"},
    FaultClass.MIXED: {"E_PENDING_ROBOT_POSE_STALE", "E_POSE_QUEUE_OVERFLOW",
        "E_POSE_PENDING_GAP", "E_POSE_QUEUE_SELECTION", "E_POSE_QUEUE_ORDER",
        "ROBOT_POSE_GAP", "DISH_POSE_GAP", "DISH_POSE_SKEW", "POSE_TF_SYNC_GAP",
        "MOVING_POSE_COVERAGE"},
    FaultClass.PRODUCT: {"NAV_FAILED", "NAV_ARRIVAL_UNVERIFIED",
        "GOAL_READY_TIMEOUT_NO_SEND", "TRANSFER_UNVERIFIED_NO_ACK"},
    FaultClass.RECORDER: {"ARCH_RAW_QUEUE_OVERFLOW", "ARCH_RAW_WRITE_ERROR",
        "ARCH_RAW_ARCHIVE_INCOMPLETE"},
}


def classify(code):
    if not isinstance(code, str):
        return FaultClass.UNKNOWN
    key = code.split(":", 1)[0]
    for category, codes in _GROUPS.items():
        if key in codes:
            return category
    return FaultClass.UNKNOWN


def shadow_disposition(code):
    category = classify(code)
    return dict(category=category.value,
                existing_live_guard="UNCHANGED",
                motion_authorization="NONE",
                release_status="HOLD_OR_FAIL",
                requires_fail_closed_review=category is not FaultClass.RECORDER)
