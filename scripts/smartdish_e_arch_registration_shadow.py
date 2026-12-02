"""Candidate bounded registration proof, shadow only; never motion authority.

A current raw robot pose and an original exact TF/pose pair are different
observations. Preserve both original stamps and receipt times. No invented
transforms, pose interpolation or refresh of an old pair. Reuse existing
PoseWindow age/gap and A04 registration limits; not a live guard replacement.
"""
from copy import deepcopy
import math
from smartdish_e_arch_safety_shadow import valid_pose, vector
from smartdish_a04_clearance import NOMINAL, REGISTRATION_MARGIN
from smartdish_e_product_pose_window import MAX_AGE_S, MAX_GAP_NS
from smartdish_robot.product_physics import ROBOT

KEYS=("source_sha","run_id","request_id","leg","goal_uuid")
EDGES=(("map_to_odom","map","odom"),("odom_to_base","odom","base_footprint"),
       ("map_to_base","map","base_footprint"))

def identity_key(d):
    if not isinstance(d,dict) or any(not isinstance(d.get(k),str) or not d[k] for k in KEYS):
        raise ValueError("ARCH_REGISTRATION_ID")
    if len(d["source_sha"])!=40 or len(d["goal_uuid"])!=32 or any(c not in "0123456789abcdef" for c in d["source_sha"]+d["goal_uuid"]):
        raise ValueError("ARCH_REGISTRATION_ID")
    if d["leg"] not in ("TO_TABLE","TO_RETURN","TO_HOME"):
        raise ValueError("ARCH_REGISTRATION_LEG")
    return tuple(d[k] for k in KEYS)

def exact_pair(robot, current):
    if not isinstance(current,dict) or current.get("complete") is not True or current.get("query_sim_ns")!=robot["sim_ns"]:
        raise ValueError("ARCH_REGISTRATION_QUERY_ID")
    tf=current.get("tf_exact")
    if not isinstance(tf,dict) or tf.get("query_sim_ns")!=robot["sim_ns"]:
        raise ValueError("ARCH_REGISTRATION_TF_ID")
    for name,parent,child in EDGES:
        v=tf.get(name)
        if (not isinstance(v,dict) or v.get("stamp_ns")!=robot["sim_ns"]
            or (v.get("parent"),v.get("child"))!=(parent,child)
            or not vector(v.get("xyz"),3) or not vector(v.get("q"),4)
            or sum(x*x for x in v["q"])<=0):
            raise ValueError("ARCH_REGISTRATION_EDGE_ID")
        edge=current.get("edges",{}).get(name,{})
        if edge.get("available") is not True or edge.get("transform")!=v:
            raise ValueError("ARCH_REGISTRATION_EDGE_PROVENANCE")
    xy=tf["map_to_base"]["xyz"]
    distance=math.dist(robot["xyz"][:2],[xy[0]+NOMINAL[0],xy[1]+NOMINAL[1]])
    return dict(robot=deepcopy(robot),tf_exact=deepcopy(tf),distance_m=distance)

class RegistrationWindow:
    """One instance per explicitly bound real accepted goal; sticky bad inputs."""
    def __init__(self,identity,*,retry_original_pairs=False):
        self.identity=identity_key(identity)
        self.latest=None
        self.pair=None
        self.fault=None
        self.last_now=None
        self.retry_original_pairs=retry_original_pairs
        self.observed={}
    def seed_prepared(self,accepted,receipt,origin,received_ns):
        """Carry only the original request-bound observation into its real UUID."""
        try:
            key=identity_key(accepted)
            req={k:accepted[k] for k in KEYS if k!="goal_uuid"}
            t=receipt["steady_ns"];at=accepted["steady_ns"];end=receipt["valid_until_ns"]
            if (key!=self.identity or self.pair is not None or self.latest is not None or self.fault
                or accepted["kind"]!="accepted" or receipt["request"]!=req or receipt["loaded_ids"]!=accepted["loaded_ids"]
                or receipt.get("readiness_pending") or receipt["faults"]!=[] or receipt["instant_faults"]!=[] or receipt["first_fault"] is not None
                or receipt["motion_authorization"]!="NONE" or receipt["existing_live_guard"]!="UNCHANGED"
                or origin["identity"] is not None or origin["source_sha"]!=req["source_sha"] or origin["run_id"]!=req["run_id"]
                or origin["health_seq"]!=receipt["health_seq"] or origin["preaccept_receipt"]!=receipt
                or any(type(v) is not int for v in (t,at,end,received_ns))
                or not 0<=t<=at<=received_ns<=end or round(origin["steady_s"]*1e9)!=t):
                return False
            snap=origin["pose_tf"];robot=snap["latest"][ROBOT]
            if snap["now_steady_s"]!=origin["steady_s"] or snap["fault_counts"] or not valid_pose(robot,ROBOT,received_ns/1e9):
                return False
            pair=exact_pair(robot,snap["current"])
            if pair["distance_m"]>REGISTRATION_MARGIN:return False
        except (KeyError,TypeError,ValueError,ArithmeticError):return False
        self.latest=deepcopy(robot);self.pair=pair;self.last_now=origin["steady_s"]
        return True

    def pending_stamps(self,snapshot,now):
        """Previously observed original poses from this bound UUID only.
        No restamp, robot-pose interpolation or Time(0). At most five probes.
        """
        if not self.retry_original_pairs or self.fault or snapshot.get("fault_counts"):return ()
        robot=snapshot.get("latest",{}).get(ROBOT);current=snapshot.get("current")
        if not valid_pose(robot,ROBOT,now) or not isinstance(current,dict) or current.get("complete") is True or current.get("query_sim_ns")!=robot["sim_ns"]:return ()
        floor=self.pair["robot"]["sim_ns"] if self.pair else -1
        stamps=[s for s,v in self.observed.items() if floor<s<robot["sim_ns"]
                and 0<robot["sim_ns"]-s<=MAX_GAP_NS and valid_pose(v,ROBOT,now)]
        return tuple(sorted(stamps,reverse=True)[:5])

    def observe(self,identity,snapshot,now):
        def result(status,reason=None):
            p=self.pair
            return dict(status=status,reason=reason,identity=dict(zip(KEYS,self.identity)),
                current_pose_stamp_ns=None if self.latest is None else self.latest["sim_ns"],
                pair_stamp_ns=None if p is None else p["robot"]["sim_ns"],
                pair_received_s=None if p is None else p["robot"]["steady_s"],
                pair_age_s=None if p is None else now-p["robot"]["steady_s"],
                pair_sim_lag_ns=None if p is None or self.latest is None else self.latest["sim_ns"]-p["robot"]["sim_ns"],
                registration_m=None if p is None else p["distance_m"],
                scope="REGISTRATION_CANDIDATE_SHADOW_ONLY",motion_authorization="NONE",
                existing_live_guard="UNCHANGED")
        def fail(reason):
            if self.fault is None:self.fault=reason
            return result("FAIL",self.fault)
        try:
            if identity_key(identity)!=self.identity:return fail("ARCH_REGISTRATION_ID_MISMATCH")
        except (TypeError,ValueError):return fail("ARCH_REGISTRATION_ID_INVALID")
        if type(now) not in (int,float) or not math.isfinite(now):
            raise ValueError("ARCH_REGISTRATION_NOW")
        if self.last_now is not None and now<self.last_now:return fail("ARCH_REGISTRATION_STEADY_REVERSE")
        self.last_now=now
        if self.fault:return result("FAIL",self.fault)
        if snapshot.get("fault_counts"):return fail("ARCH_REGISTRATION_RAW_POSE_FAULT")
        robot=snapshot.get("latest",{}).get(ROBOT)
        if not valid_pose(robot,ROBOT,now):return result("MISSING","ARCH_REGISTRATION_LATEST_POSE_INVALID_OR_STALE")
        old=self.latest
        if old is not None:
            if robot["sim_ns"]<old["sim_ns"]:return fail("ARCH_REGISTRATION_POSE_REVERSE")
            if robot["sim_ns"]==old["sim_ns"] and robot!=old:return fail("ARCH_REGISTRATION_DUPLICATE_CHANGED")
        self.latest=deepcopy(robot)
        pending=self.pending_stamps(snapshot,now)
        if self.retry_original_pairs:
            history=snapshot.get("historical")
            if not isinstance(history,dict) or set(history)!={str(s) for s in pending}:
                return fail("ARCH_REGISTRATION_RETRY_QUERY_SET")
            self.observed={s:v for s,v in self.observed.items() if 0<=robot["sim_ns"]-s<=MAX_GAP_NS and valid_pose(v,ROBOT,now)}
            self.observed[robot["sim_ns"]]=deepcopy(robot)
            if len(self.observed)>32:return fail("ARCH_REGISTRATION_RETRY_CAPACITY")
        current=snapshot.get("current")
        if isinstance(current,dict) and current.get("complete") is True:
            try:p=exact_pair(robot,current)
            except (ValueError,KeyError,TypeError,ArithmeticError):return fail("ARCH_REGISTRATION_INVALID_EXACT_PAIR")
            if p["distance_m"]>REGISTRATION_MARGIN:return fail("ACTUAL_MOVING_REGISTRATION")
            # Same original header never replaces its receipt timestamp.
            if self.pair is not None and p["robot"]["sim_ns"]==self.pair["robot"]["sim_ns"]:
                if p["robot"]!=self.pair["robot"]:return fail("ARCH_REGISTRATION_PAIR_CHANGED")
            elif self.pair is not None and p["robot"]["sim_ns"]<self.pair["robot"]["sim_ns"]:
                return fail("ARCH_REGISTRATION_PAIR_REVERSE")
            self.pair=p
            return result("EXACT_CURRENT")
        if not isinstance(current,dict) or current.get("query_sim_ns")!=robot["sim_ns"]:
            return result("MISSING","ARCH_REGISTRATION_CURRENT_QUERY_MISSING")
        recovered=False
        if self.retry_original_pairs:
            best=None
            for s in pending:
                query=history[str(s)]
                if not isinstance(query,dict) or query.get("query_sim_ns")!=s:
                    return fail("ARCH_REGISTRATION_RETRY_QUERY_ID")
                if query.get("complete") is not True:continue
                try:p=exact_pair(self.observed[s],query)
                except (ValueError,KeyError,TypeError,ArithmeticError):return fail("ARCH_REGISTRATION_INVALID_HISTORICAL_PAIR")
                if p["distance_m"]>REGISTRATION_MARGIN:return fail("ACTUAL_MOVING_REGISTRATION")
                if best is None:best=p
            if best is not None:self.pair=best;recovered=True
        if self.pair is None:return result("MISSING","ARCH_REGISTRATION_NO_ORIGINAL_PAIR")
        age=now-self.pair["robot"]["steady_s"]
        lag=robot["sim_ns"]-self.pair["robot"]["sim_ns"]
        if not 0<=age<=MAX_AGE_S or not 0<=lag<=MAX_GAP_NS:
            return result("MISSING","ARCH_REGISTRATION_ORIGINAL_PAIR_EXPIRED")
        # This is NOT exact-current success. Candidate continuity for comparison only.
        return result("RECENT_ORIGINAL_TF_PENDING","ARCH_REGISTRATION_RECOVERED_ORIGINAL_PAIR" if recovered else "ARCH_REGISTRATION_CURRENT_TF_PENDING")
