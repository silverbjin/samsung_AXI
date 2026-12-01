"""Nominal post-stop idle observation handoff to a new accepted UUID.
This is a bounded original registration comparison ONLY. It is not request
readiness, pre-accept authorization or a replacement for the original guard.
"""
from copy import deepcopy
import hashlib,json,math
from smartdish_e_arch_registration_shadow import identity_key,exact_pair
from smartdish_e_arch_safety_shadow import valid_pose,vector,fresh
from smartdish_e_product_pose_window import MAX_AGE_S
from smartdish_a04_clearance import REGISTRATION_MARGIN
from smartdish_robot.product_physics import ROBOT

EXPECTED_IDLE={"LOADED_ENTITY_ID_CONTRACT","ARCH_SAFETY_IDENTITY"}
PREDECESSOR={"TO_RETURN":"TO_TABLE","TO_HOME":"TO_RETURN"}
def original_sha(row):
    return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def seed_idle_transition(window,accepted,received_ns,previous_stop,origin):
    """Only an observed successful same-request stop and immediate idle row.
    No fabricated TF, UUID, timestamps, preaccept receipt or safety authority.
    A rejected seed leaves the normal strict missing/fail behavior in place.
    """
    if previous_stop is None or origin is None:return None
    try:
        prev=previous_stop["event"];stop_rx=previous_stop["received_ns"];at=accepted["steady_ns"]
        stamp=round(origin["steady_s"]*1e9);now=received_ns/1e9
        if (window.identity!=identity_key(accepted) or window.latest is not None or window.pair is not None or window.fault
            or accepted["kind"]!="accepted" or previous_stop["status"]!="ACK" or previous_stop["reason"] is not None
            or prev["kind"]!="stop_verified" or prev["terminal_status"]!="SUCCEEDED"
            or any(prev[k]!=accepted[k] for k in ("source_sha","run_id","request_id"))
            or PREDECESSOR.get(accepted["leg"])!=prev["leg"] or prev["goal_uuid"]==accepted["goal_uuid"]
            or type(prev["seq"]) is not int or accepted["seq"]!=prev["seq"]+1
            or any(type(t) is not int for t in (received_ns,stop_rx,at,prev["steady_ns"]))
            or not 0<=prev["steady_ns"]<=stop_rx<=stamp<=at<=received_ns
            or received_ns-stamp>round(MAX_AGE_S*1e9)
            or origin["source_sha"]!=accepted["source_sha"] or origin["run_id"]!=accepted["run_id"]
            or origin["identity"] is not None or origin["registration_candidate"] is not None
            or type(origin["health_seq"]) is not int or origin["health_seq"]<=0
            or origin["motion_authorization"]!="NONE" or origin["existing_live_guard"]!="UNCHANGED"
            or origin["identity_channel_fault"] is not None or origin["latched_safety_faults"]!=[] or origin["first_safety_fault"] is not None
            or set(origin["candidate_faults"])!=EXPECTED_IDLE
            or set(origin["verdict"]["faults_or_missing"])!=EXPECTED_IDLE):
            return None
        checks=origin["verdict"]["checks"]
        if any(checks[k]["status"]!="MISSING" for k in EXPECTED_IDLE) or any(v["status"]!="PASS" for k,v in checks.items() if k not in EXPECTED_IDLE):return None
        s=origin["pose_tf"];inp=origin["inputs"];robot=s["latest"][ROBOT];odom=inp["odom_twist"]
        if (s["now_steady_s"]!=origin["steady_s"] or s["fault_counts"] or inp["input_faults"] or inp["loaded_ids"] is not None
            or not valid_pose(robot,ROBOT,now) or not fresh(now,inp["odom_at"],.3)
            or not vector(odom["linear"],3) or not vector(odom["angular"],3)
            or math.hypot(*odom["linear"])>.01 or math.hypot(*odom["angular"])>.02):
            return None
        pair=exact_pair(robot,s["current"])
        if pair["distance_m"]>REGISTRATION_MARGIN:return None
        receipt=dict(scope="NOMINAL_IDLE_ORIGINAL_PAIR_SHADOW_ONLY",origin_health_seq=origin["health_seq"],origin_sha256=original_sha(origin),
            prior_stop_seq=prev["seq"],prior_stop_received_ns=stop_rx,accepted_seq=accepted["seq"],accepted_received_ns=received_ns,
            source_sha=accepted["source_sha"],run_id=accepted["run_id"],request_id=accepted["request_id"],leg=accepted["leg"],goal_uuid=accepted["goal_uuid"],
            pair_stamp_ns=robot["sim_ns"],pair_received_s=robot["steady_s"],registration_m=pair["distance_m"],
            motion_authorization="NONE",existing_live_guard="UNCHANGED")
    except (KeyError,TypeError,ValueError,ArithmeticError):return None
    window.latest=deepcopy(robot);window.pair=pair;window.last_now=origin["steady_s"]
    return receipt
