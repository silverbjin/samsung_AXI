"""Goal-bound online health decision candidate, not a motion permission API.

Existing A/Nav2/CM remains authoritative. Never grants motion, never sends a
cancel, never suppresses a legacy guard. Sticky failures survive later green
messages. Evidence-only faults remain separate pending G02-06 proof.
"""
from copy import deepcopy
from smartdish_e_arch_identity_channel import identity,heartbeat_state,HEARTBEAT_MAX_AGE_S
LIMIT_NS=round(HEARTBEAT_MAX_AGE_S*1e9)
class HealthGate:
    def __init__(self,source,run):
        self.source=source;self.run=run;self.active=None;self.accepted_ns=None
        self.last=None;self.last_seq=0;self.last_now=0;self.closed=set()
        self.fault=None;self.evidence_fault=None;self.terminal=None
    def fail(self,reason,now):
        if self.fault is None:self.fault=dict(reason=reason,steady_ns=now,identity=deepcopy(self.active))
        return False
    def time(self,now):
        if type(now) is not int or now<self.last_now:return self.fail("ARCH_HEALTH_STEADY_REVERSE",self.last_now)
        self.last_now=now;return True
    def bind(self,event,now):
        if not self.time(now) or self.fault:return False
        try:i=identity(event)
        except (KeyError,TypeError,ValueError):return self.fail("ARCH_HEALTH_BIND_ID",now)
        if self.active is not None or i["goal_uuid"] in self.closed or i["source_sha"]!=self.source or i["run_id"]!=self.run:
            return self.fail("ARCH_HEALTH_BIND_ID",now)
        t=event.get("steady_ns")
        if event.get("kind")!="accepted" or type(t) is not int or not 0<=t<=now or now-t>LIMIT_NS:
            return self.fail("ARCH_HEALTH_BIND_EVENT_TIME",now)
        self.active=i;self.accepted_ns=t;self.last=None;self.terminal=None;return True
    def observe(self,row,received_ns,*,evaluation_ns=None):
        # Preserve actual receiver clock; executor may consume the receipt later.
        now=received_ns if evaluation_ns is None else evaluation_ns
        if not self.time(now) or self.fault:return False
        if type(received_ns) is not int or not 0<=received_ns<=now:
            return self.fail("ARCH_HEALTH_RECEIPT_TIME",now)
        if self.last is not None and received_ns<self.last["received_ns"]:
            return self.fail("ARCH_HEALTH_RECEIPT_REVERSE",now)
        if now-received_ns>LIMIT_NS:
            return self.fail("ARCH_HEALTH_RECEIPT_EXPIRED_IN_QUEUE",now)
        if self.active is None:return self.fail("ARCH_HEALTH_UNBOUND",received_ns)
        result=heartbeat_state(row,self.source,self.run,self.active,received_ns,self.last_seq)
        if result!="FRESH_SHADOW":return self.fail("ARCH_HEALTH_"+result,now)
        if now-row["steady_ns"]>LIMIT_NS:return self.fail("ARCH_HEALTH_SAMPLE_EXPIRED_IN_QUEUE",now)
        if row["steady_ns"]<self.accepted_ns:return self.fail("ARCH_HEALTH_BEFORE_ACCEPT",now)
        faults=row.get("candidate_faults")
        if not isinstance(faults,list) or any(not isinstance(x,str) or not x for x in faults):
            return self.fail("ARCH_HEALTH_FAULT_CONTRACT",now)
        if type(row.get("writer_dropped")) is not int or row["writer_dropped"]<0 or (row.get("writer_error") is not None and not isinstance(row["writer_error"],str)):
            return self.fail("ARCH_HEALTH_WRITER_CONTRACT",now)
        self.last_seq=row["health_seq"];self.last=dict(row=deepcopy(row),received_ns=received_ns)
        if row["writer_dropped"] or row.get("writer_error"):
            self.evidence_fault=self.evidence_fault or dict(reason="ARCH_DERIVED_EVIDENCE_INCOMPLETE",steady_ns=received_ns)
        if faults:return self.fail("ARCH_HEALTH_CANDIDATE_FAULT:"+",".join(faults),now)
        if row.get("registration_status") not in ("EXACT_CURRENT","RECENT_ORIGINAL_TF_PENDING"):
            return self.fail("ARCH_HEALTH_REGISTRATION_UNPROVEN",now)
        return True
    def event(self,event,now):
        if not self.time(now):return False
        try:i=identity(event)
        except (KeyError,TypeError,ValueError):return self.fail("ARCH_HEALTH_EVENT_ID",now)
        if i!=self.active:return self.fail("ARCH_HEALTH_EVENT_ID",now)
        t=event.get("steady_ns")
        if type(t) is not int or not self.accepted_ns<=t<=now:return self.fail("ARCH_HEALTH_EVENT_TIME",now)
        kind=event.get("kind");status=event.get("terminal_status")
        if kind=="terminal" and self.terminal is None and status in ("SUCCEEDED","CANCELED","ABORTED"):
            self.terminal=dict(status=status,steady_ns=t);return True
        if kind=="stop_verified" and self.terminal is not None and self.terminal["status"]==status and self.terminal["steady_ns"]<=t:
            self.closed.add(i["goal_uuid"]);self.active=None;self.last=None;self.terminal=None
            # Sticky faults are not reset by stop; new requests remain locked.
            return True
        return self.fail("ARCH_HEALTH_EVENT_SEQUENCE",now)
    def decision(self,now):
        self.time(now)
        if self.fault is None and self.active is not None:
            if self.last is None:
                if now-self.accepted_ns>LIMIT_NS:self.fail("ARCH_HEALTH_FIRST_HEARTBEAT_MISSING",now)
            else:
                if now-self.last["row"]["steady_ns"]>LIMIT_NS or now-self.last["received_ns"]>LIMIT_NS:
                    self.fail("ARCH_HEALTH_HEARTBEAT_EXPIRED",now)
        status=("REQUIRED_OBSERVATION_OR_SAFETY_FAULT" if self.fault else
            "EVIDENCE_FAULT_PENDING_ISOLATION" if self.evidence_fault else
            "UNBOUND" if self.active is None else "PENDING_FIRST_HEARTBEAT" if self.last is None else "FRESH_SHADOW_ONLY")
        return dict(scope="ADDITIVE_HEALTH_CANDIDATE_NOT_LIVE_CONTROL",status=status,
            identity=deepcopy(self.active),fault=deepcopy(self.fault),evidence_fault=deepcopy(self.evidence_fault),
            health_seq=self.last_seq,existing_live_guard="UNCHANGED",motion_authorization="NONE")
