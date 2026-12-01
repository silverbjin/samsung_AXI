"""Request-bound pre-accept shadow contract. No ROS action or motion authority.
Existing A guard stays authoritative. An actual late accepted UUID is retained
even after a failure, for the existing cancel/drain boundary to consume later.
"""
from copy import deepcopy
import math
from smartdish_e_arch_identity_channel import identity
from smartdish_e_arch_health_gate import LIMIT_NS

REQUEST_KEYS=("source_sha","run_id","request_id","leg")
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")

def request_key(row):
    d={k:row[k] for k in REQUEST_KEYS}
    if any(not isinstance(v,str) or not v for v in d.values()):
        raise ValueError("PREPARE_REQUEST_ID")
    if len(d["source_sha"])!=40 or any(c not in "0123456789abcdef" for c in d["source_sha"]) or d["leg"] not in LEGS:
        raise ValueError("PREPARE_REQUEST_ID")
    return d

def loaded_ids(key,ids):
    n=3 if key["leg"]=="TO_RETURN" else 0
    if not isinstance(ids,list) or len(ids)!=n or any(type(x) is not int or x<=0 for x in ids) or len(set(ids))!=n:
        raise ValueError("PREPARE_LOADED_IDS")
    return list(ids)

def prepared_receipt(request,row,geom):
    """Recompute existing safety predicates from an ORIGINAL unbound snapshot.
    Do not refresh any DDS receipt or treat a historical TF pair as exact.
    This is a pure candidate; request IDs must later come from actual A.
    """
    from smartdish_e_arch_safety_shadow import evaluate
    from smartdish_e_arch_registration_shadow import exact_pair
    from smartdish_e_product_pose_window import MAX_AGE_S
    from smartdish_e_product_cm_lease import SEND_MAX_AGE,MAX_AGE
    key=request_key(request);ids=loaded_ids(key,request["loaded_ids"])
    if "goal_uuid" in request or row["identity"] is not None or row["source_sha"]!=key["source_sha"] or row["run_id"]!=key["run_id"]:
        raise ValueError("PREPARE_SNAPSHOT_ID")
    now=row["steady_s"];inp=deepcopy(row["inputs"]);p=row["pose_tf"]
    if not math.isfinite(now) or now!=p["now_steady_s"]:raise ValueError("PREPARE_SNAPSHOT_TIME")
    inp["loaded_ids"]=ids
    faults=list(evaluate(inp,geom,now)["faults_or_missing"])
    if inp.get("input_faults") or p.get("fault_counts") or "input_faults" not in inp or "fault_counts" not in p:
        faults.append("PREPARE_INPUT_HEALTH")
    pubs=inp.get("graph",{}).get("contact_publishers",{})
    if not pubs or any(n!=1 for n in pubs.values()):faults.append("PREPARE_CONTACT_GRAPH")
    try:
        exact_pair(inp["robot"],p["current"])
    except (ValueError,TypeError,KeyError,ArithmeticError):
        faults.append("PREPARE_EXACT_TF")
    lease=inp.get("graph",{}).get("cm_lease",{})
    response=lease.get("cm_response")
    deadline=0
    try:
        if not (lease["cm_active"] is True and response["state"]==3 and response["error"] is None
                and 0<=now-response["received_s"]<=SEND_MAX_AGE and 0<=response["rtt_s"]<=MAX_AGE):
            raise ValueError("CM")
        deadlines=[now+LIMIT_NS/1e9,inp["scan_at"]+.8,inp["odom_at"]+.3,inp["robot"]["steady_s"]+MAX_AGE_S,response["received_s"]+SEND_MAX_AGE]
        if lease["cm_pending"] is not None:deadlines.append(lease["cm_pending"]["sent_s"]+MAX_AGE)
        if ids:deadlines.extend(v["steady_s"]+MAX_AGE_S for v in inp["dishes"].values())
        if not all(math.isfinite(v) and v>=now for v in deadlines):raise ValueError("deadline")
        deadline=math.floor(min(deadlines)*1e9)
    except (ValueError,KeyError,TypeError,ArithmeticError):
        faults.append("PREPARE_FRESHNESS_OR_CM_SEND_LEASE")
    return dict(scope="REQUEST_BOUND_SHADOW_ONLY",request=key,loaded_ids=ids,
        health_seq=row["health_seq"],steady_ns=round(now*1e9),valid_until_ns=deadline,
        faults=list(dict.fromkeys(faults)),motion_authorization="NONE",existing_live_guard="UNCHANGED")

INITIAL_TF_PENDING=["ACTUAL_MOVING_REGISTRATION","PREPARE_EXACT_TF"]

def initial_tf_pending(row,receipt):
    """Initial stationary readiness only, never a valid send receipt.
    Other failures and all post-dispatch missing evidence remain fail-closed.
    """
    try:
        inp=row["inputs"];p=row["pose_tf"];c=p["current"];robot=inp["robot"]
        from smartdish_e_arch_registration_shadow import EDGES
        from smartdish_e_arch_safety_shadow import vector
        if (receipt["faults"]!=INITIAL_TF_PENDING or row["identity"] is not None
            or row["verdict"]["checks"]["ACTUAL_MOVING_REGISTRATION"]["status"]!="MISSING"
            or c["complete"] is not False or c["query_sim_ns"]!=robot["sim_ns"]
            or c.get("tf_exact") is not None or set(c["edges"])!={n for n,_,_ in EDGES}
            or receipt["valid_until_ns"]<receipt["steady_ns"]):
            return False
        missing=0
        for n,parent,child in EDGES:
            e=c["edges"][n]
            if e["available"] is False and e["transform"] is None and e["reason"]=="ExtrapolationException":
                missing+=1
            elif e["available"] is True:
                v=e["transform"]
                if (v["parent"],v["child"],v["stamp_ns"])!=(parent,child,robot["sim_ns"]) or not vector(v["xyz"],3) or not vector(v["q"],4) or not any(v["q"]):
                    return False
            else:return False
        v=inp["odom_twist"]["linear"];w=inp["odom_twist"]["angular"]
        return missing>0 and vector(v,3) and vector(w,3) and math.hypot(*v)<=.01 and math.hypot(*w)<=.02
    except (KeyError,TypeError,ValueError,ArithmeticError):return False

class PreparedGate:
    def __init__(self,source,run):
        self.source=source;self.run=run;self.phase="IDLE";self.request=None;self.ids=None
        self.last=None;self.seq=0;self.last_now=0;self.prepared_ns=None;self.sent_ns=None
        self.actual=None;self.fault=None;self.used=set();self.last_sample_ns=None;self.initial_pending_count=0
    def fail(self,code,now):
        if self.fault is None:self.fault=dict(reason=code,steady_ns=now)
        return False
    def time(self,now):
        if type(now) is not int or now<self.last_now:return self.fail("PREPARE_TIME_REVERSE",self.last_now)
        self.last_now=now;return True
    def prepare(self,row,now):
        if not self.time(now) or self.fault:return False
        try:
            key=request_key(row);ids=loaded_ids(key,row["loaded_ids"])
            if "goal_uuid" in row or (key["source_sha"],key["run_id"])!=(self.source,self.run) or self.phase!="IDLE" or (key["request_id"],key["leg"]) in self.used:
                raise ValueError("prepare")
        except (KeyError,TypeError,ValueError):return self.fail("PREPARE_ID_OR_SEQUENCE",now)
        self.request=key;self.ids=ids;self.prepared_ns=now;self.phase="PREPARED";return True
    def observe(self,row,received_ns,now):
        if not self.time(now) or self.fault:return False
        try:
            t=row["steady_ns"];seq=row["health_seq"];end=row["valid_until_ns"]
            if self.phase not in ("PREPARED","DISPATCHED") or row["request"]!=self.request or row["loaded_ids"]!=self.ids or row["motion_authorization"]!="NONE" or row["existing_live_guard"]!="UNCHANGED":
                return self.fail("PREPARE_RECEIPT_ID",now)
            if any(type(v) is not int for v in (t,seq,end,received_ns)) or seq<=self.seq or not self.prepared_ns<=t<=received_ns<=now<=end<=t+LIMIT_NS:
                return self.fail("PREPARE_RECEIPT_TIME_OR_SEQUENCE",now)
            if self.last_sample_ns is not None and t<=self.last_sample_ns:return self.fail("PREPARE_SAMPLE_REPLAY",now)
            if row["faults"]!=[]:return self.fail("PREPARE_OBSERVATION_FAULT",now)
            if row.get("readiness_pending"):
                if (self.phase!="PREPARED" or self.last is not None or row["readiness_pending"]!=INITIAL_TF_PENDING
                    or row.get("instant_faults")!=INITIAL_TF_PENDING or row.get("first_fault") is not None):
                    return self.fail("PREPARE_PENDING_NOT_INITIAL",now)
                self.seq=seq;self.last_sample_ns=t;self.initial_pending_count+=1
                return False
            if row.get("instant_faults"):return self.fail("PREPARE_OBSERVATION_FAULT",now)
        except (KeyError,TypeError,ValueError):return self.fail("PREPARE_RECEIPT_INVALID",now)
        self.last=deepcopy(row);self.seq=seq;self.last_sample_ns=t;return True
    def decision(self,now):
        self.time(now)
        if self.phase=="DISPATCHED" and (self.last is None or now>self.last["valid_until_ns"]):
            self.fail("PREPARE_PENDING_ACCEPT_OBSERVATION_EXPIRED",now)
        ready=self.phase=="PREPARED" and self.fault is None and self.last is not None and now<=self.last["valid_until_ns"]
        return dict(phase=self.phase,request=deepcopy(self.request),loaded_ids=deepcopy(self.ids),
            ready_shadow=ready,actual_uuid=None if self.actual is None else self.actual["goal_uuid"],
            cancel_required=bool(self.fault and self.phase in ("DISPATCHED","ACCEPTED")),
            fault=deepcopy(self.fault),initial_pending_count=self.initial_pending_count,motion_authorization="NONE",existing_live_guard="UNCHANGED")
    def dispatched(self,now):
        if not self.decision(now)["ready_shadow"]:return self.fail("PREPARE_DISPATCH_WITHOUT_FRESH_RECEIPT",now)
        self.phase="DISPATCHED";self.sent_ns=now;return True
    def accepted(self,event,now):
        # Capture actual UUID even if a pending-accept fault has latched.
        self.decision(now)
        try:
            ident=identity(event)
            if (self.phase!="DISPATCHED" or request_key(ident)!=self.request or event["kind"]!="accepted"
                    or event["loaded_ids"]!=self.ids or type(event["steady_ns"]) is not int
                    or not self.sent_ns<=event["steady_ns"]<=now):
                raise ValueError("accept")
        except (KeyError,TypeError,ValueError):return self.fail("PREPARE_ACCEPT_ID_OR_SEQUENCE",now)
        self.actual=ident;self.phase="ACCEPTED";return self.fault is None
    def close(self,event,now):
        if not self.time(now):return False
        try:
            if self.phase!="ACCEPTED" or identity(event)!=self.actual or event["kind"]!="stop_verified" or event["terminal_status"] not in ("SUCCEEDED","CANCELED","ABORTED"):
                raise ValueError("close")
        except (KeyError,TypeError,ValueError):return self.fail("PREPARE_CLOSE_ID",now)
        # Existing accepted-bound gate still verifies terminal/stop sequence.
        self.used.add((self.request["request_id"],self.request["leg"]))
        self.phase="IDLE";self.request=None;self.ids=None;self.last=None;self.actual=None
        return True
