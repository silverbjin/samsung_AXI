"""Request-only child protocol, independent of actual Goal identity sequence.
Opt-in shadow scope, no action calls or motion authorization.
"""
from copy import deepcopy
from collections import OrderedDict
from smartdish_e_arch_preaccept import request_key,loaded_ids,prepared_receipt,initial_tf_pending
from smartdish_e_arch_identity_channel import identity,MAX_EVENTS
CHANNEL="ARCH_PREACCEPT_V1"
class RequestObservation:
    def __init__(self,source,run,geom,set_active):
        self.source=source;self.run=run;self.geom=geom;self.set_active=set_active
        self.phase="IDLE";self.seq=0;self.last_event_ns=0;self.request=None;self.ids=None
        self.last=None;self.first_fault=None;self.faults=[];self.events=[];self.used=set()
        self.sent=0;self.lost=0;self.sent_receipts=OrderedDict();self.sent_origins={};self.dispatch_receipt=None;self.registration_handoffs=[];self.withdrawals=[]
    def fail(self,code,now,health_seq=None):
        if code not in self.faults:self.faults.append(code)
        if self.first_fault is None:
            self.first_fault=dict(code=code,steady_ns=now,health_seq=health_seq,request=deepcopy(self.request))
        return False
    def receive(self,event,now):
        ok=False;reason=None
        try:
            if len(self.events)>=MAX_EVENTS or event["channel"]!=CHANNEL:raise ValueError("PREACCEPT_CHANNEL_CAPACITY_OR_ID")
            key=request_key(event["request"]);ids=loaded_ids(key,event["loaded_ids"])
            if "goal_uuid" in event or "goal_uuid" in event["request"] or (key["source_sha"],key["run_id"])!=(self.source,self.run):
                raise ValueError("PREACCEPT_CHANNEL_REQUEST")
            if type(event["seq"]) is not int or event["seq"]!=self.seq+1 or type(event["steady_ns"]) is not int or not self.last_event_ns<=event["steady_ns"]<=now:
                raise ValueError("PREACCEPT_CHANNEL_SEQUENCE_OR_TIME")
            kind=event["kind"]
            if kind=="prepare":
                if self.phase!="IDLE" or self.faults or (key["request_id"],key["leg"]) in self.used:raise ValueError("PREACCEPT_CHANNEL_PREPARE")
                self.phase="PREPARED";self.request=key;self.ids=ids;self.last=None;self.sent_receipts.clear();self.sent_origins.clear();self.dispatch_receipt=None;self.set_active(True)
            elif kind=="dispatched":
                if self.phase!="PREPARED" or key!=self.request or ids!=self.ids:raise ValueError("PREACCEPT_CHANNEL_DISPATCH")
                # Record real dispatch even if shadow evidence is not ready.
                self.phase="DISPATCHED"
                n=event.get("receipt_health_seq")
                chosen=self.sent_receipts.get(n) if type(n) is int else None
                if (chosen is None or chosen["faults"] or chosen.get("readiness_pending") or chosen["request"]!=key or chosen["loaded_ids"]!=ids
                    or not chosen["steady_ns"]<=event["steady_ns"]<=chosen["valid_until_ns"]):
                    self.fail("PREACCEPT_CHANNEL_DISPATCH_UNPROVEN",now)
                else:self.dispatch_receipt=deepcopy(chosen)
            elif kind=="withdraw":
                if self.phase!="PREPARED" or key!=self.request or ids!=self.ids:raise ValueError("PREACCEPT_CHANNEL_WITHDRAW")
                proof=event.get("failure_closure")
                if proof is not None:
                    if (proof["scope"]!="ABORTED_UNDISPATCHED_REQUEST_NOT_STOP_ACK" or not isinstance(proof["reason"],str)
                        or not proof["reason"] or len(proof["reason"])>256 or proof["nav_active"] is not False
                        or proof["nav_locked"] is not True or proof["transfer_locked"] is not True
                        or proof["deferred_pending"] is not False or type(proof["nav_quiescent"]) is not bool
                        or type(proof["goal_count"]) is not int or proof["goal_count"]<0
                        or not isinstance(proof["first_parent_fault"],dict)
                        or self.dispatch_receipt is not None):
                        raise ValueError("PREACCEPT_CHANNEL_WITHDRAW_PROOF")
                self.withdrawals.append(dict(event=deepcopy(event),received_ns=now,first_child_fault=deepcopy(self.first_fault),
                    scope="CHILD_REQUEST_CLOSED_NOT_STOP_ACK"))
                self.used.add((key["request_id"],key["leg"]));self.phase="IDLE";self.request=None;self.ids=None;self.last=None;self.set_active(False)
            else:raise ValueError("PREACCEPT_CHANNEL_KIND")
            self.seq=event["seq"];self.last_event_ns=event["steady_ns"];ok=True
        except (KeyError,TypeError,ValueError,RuntimeError) as e:
            reason=str(e);self.fail(reason,now)
        if len(self.events)<MAX_EVENTS:self.events.append(dict(event=deepcopy(event),received_ns=now,ok=ok,reason=reason))
        return ok
    def sample(self,row):
        if self.phase not in ("PREPARED","DISPATCHED"):return None
        now=round(row["steady_s"]*1e9)
        r=prepared_receipt(self.request|{"loaded_ids":self.ids},row,self.geom)
        pending=(self.phase=="PREPARED" and not self.faults and
            (self.last is None or bool(self.last.get("readiness_pending"))) and initial_tf_pending(row,r))
        r["readiness_pending"]=list(r["faults"]) if pending else []
        if not pending:
            for code in r["faults"]:self.fail(code,now,row["health_seq"])
        r["instant_faults"]=list(r["faults"]);r["faults"]=list(self.faults)
        r["first_fault"]=deepcopy(self.first_fault);r["channel"]=CHANNEL
        self.last=deepcopy(r)
        return r
    def note_sent(self,r,origin=None):
        # Track only datagrams actually sent; bounded storage, never renew timestamps.
        self.sent+=1
        self.sent_receipts[r["health_seq"]]=deepcopy(r)
        if origin is not None:
            self.sent_origins[r["health_seq"]]=deepcopy({k:origin[k] for k in ("identity","source_sha","run_id","health_seq","steady_s","pose_tf","preaccept_receipt")})
        while len(self.sent_receipts)>64:
            seq,_=self.sent_receipts.popitem(last=False);self.sent_origins.pop(seq,None)
    def handoff_registration(self,event,now,window):
        r=self.dispatch_receipt;origin=self.sent_origins.get(r["health_seq"]) if r else None
        ok=bool(self.phase=="ACCEPTED" and not self.faults and r is not None and origin is not None
                and window.seed_prepared(event,r,origin,now))
        proof=dict(accepted=deepcopy(event),received_ns=now,seed_health_seq=r["health_seq"] if ok else None,
                   seeded=ok,scope="ORIGINAL_REQUEST_TO_REAL_UUID_NO_RESTAMP")
        self.registration_handoffs.append(proof)
        return proof
    def accepted(self,event,now):
        # Preserve real accepted identity even if the earlier readiness failed.
        try:
            ident=identity(event);key=request_key(ident)
            if self.phase!="DISPATCHED" or key!=self.request or event["loaded_ids"]!=self.ids:
                raise ValueError("PREACCEPT_CHANNEL_ACCEPT_ID")
            if self.last is None or self.last.get("readiness_pending") or event["steady_ns"]>self.last["valid_until_ns"]:
                self.fail("PREACCEPT_CHANNEL_ACCEPT_OBSERVATION_EXPIRED",now)
            self.phase="ACCEPTED";return True
        except (KeyError,TypeError,ValueError) as e:return self.fail(str(e),now)
    def close(self,event,now):
        if self.phase!="ACCEPTED" or request_key(event)!=self.request:return self.fail("PREACCEPT_CHANNEL_CLOSE",now)
        self.used.add((self.request["request_id"],self.request["leg"]))
        self.phase="IDLE";self.request=None;self.ids=None;self.last=None;self.set_active(False);return True
    def receipt(self):
        return dict(channel=CHANNEL,source_sha=self.source,run_id=self.run,phase=self.phase,
            request=self.request,events=self.events,first_fault=self.first_fault,faults=self.faults,
            sent=self.sent,lost=self.lost,dispatch_receipt=self.dispatch_receipt,registration_handoffs=self.registration_handoffs,withdrawals=self.withdrawals,motion_authorization="NONE")
