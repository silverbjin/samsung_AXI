"""CI additive request observation boundary. A executor owns all state.
The reader only enqueues immutable original receipts. No ROS control API.
"""
from copy import deepcopy
from queue import Queue,Empty,Full
import time
from smartdish_e_arch_preaccept import PreparedGate,request_key
from smartdish_e_arch_preaccept_channel import CHANNEL
from smartdish_e_arch_identity_channel import MAX_EVENTS
class PreacceptParent:
    def __init__(self,source,run,send,*,clock=time.monotonic_ns,capacity=64):
        self.source=source;self.run=run;self.send=send;self.clock=clock
        self.gate=PreparedGate(source,run);self.queue=Queue(maxsize=capacity)
        self.overflow=False;self.events=[];self.dispatches=[];self.handoffs=[]
        self.closed={};self.withdrawals=[];self.received=0;self.trailing=0;self.last_received_seq=0;self.last_used=None
    def offer(self,receipt):
        try:self.queue.put_nowait(receipt)
        except Full:self.overflow=True
    def emit(self,kind,now,**extra):
        if len(self.events)>=MAX_EVENTS:return self.gate.fail("PREPARE_PARENT_EVENT_CAPACITY",now)
        v=dict(channel=CHANNEL,seq=len(self.events)+1,kind=kind,steady_ns=now,
            request=deepcopy(self.gate.request),loaded_ids=deepcopy(self.gate.ids),**extra)
        self.events.append(v)
        try:self.send(v)
        except (OSError,ValueError,RuntimeError):return self.gate.fail("PREPARE_PARENT_SEND_LOST",now)
        return True
    def begin(self,request,ids):
        now=self.clock()
        q=dict(source_sha=self.source,run_id=self.run,request_id=request["request_id"],leg=request["leg"],loaded_ids=list(ids))
        if self.gate.phase=="PREPARED":
            if request_key(q)!=self.gate.request or q["loaded_ids"]!=self.gate.ids:return self.gate.fail("PREPARE_PARENT_REQUEST_CHANGED",now)
            return self.gate.fault is None
        self.last_used=None
        return self.gate.prepare(q,now) and self.emit("prepare",now)
    def poll(self):
        if self.overflow:self.gate.fail("PREPARE_PARENT_QUEUE_OVERFLOW",self.clock())
        for _ in range(self.queue.maxsize):
            try:r=self.queue.get_nowait()
            except Empty:break
            now=self.clock();self.received+=1
            try:
                h=r["row"];at=r["received_ns"];seq=h["health_seq"];t=h["steady_ns"]
                if (h["channel"]!=CHANNEL or type(seq) is not int or seq<=self.last_received_seq
                    or type(t) is not int or type(at) is not int or not 0<=t<=at<=now
                    or h["motion_authorization"]!="NONE" or h["existing_live_guard"]!="UNCHANGED"):
                    raise ValueError("PREPARE_PARENT_PACKET")
                self.last_received_seq=seq
                k=request_key(h["request"]);key=(k["request_id"],k["leg"])
                if (k["source_sha"],k["run_id"])!=(self.source,self.run):raise ValueError("PREPARE_PARENT_SOURCE")
                if self.gate.phase in ("PREPARED","DISPATCHED") and k==self.gate.request:
                    if self.gate.observe(h,at,now):self.last_used=deepcopy(r)
                elif self.gate.phase=="ACCEPTED" and k==self.gate.request and h["loaded_ids"]==self.gate.ids:
                    # A packet emitted before the child sees accepted may
                    # arrive after parent acceptance. Never renew admission.
                    self.trailing+=1
                    if h["faults"]!=[]:self.gate.fail("PREPARE_PARENT_TRAILING_FAULT",now)
                elif key in self.closed and k==self.closed[key]["request"] and h["loaded_ids"]==self.closed[key]["loaded_ids"] and t<=self.closed[key]["steady_ns"]:
                    self.trailing+=1
                    if h["faults"]!=[]:self.gate.fail("PREPARE_PARENT_CLOSED_FAULT",now)
                else:raise ValueError("PREPARE_PARENT_UNEXPECTED_RECEIPT")
            except (KeyError,TypeError,ValueError):self.gate.fail("PREPARE_PARENT_PACKET",now)
        return self.gate.decision(self.clock())
    def dispatch(self,request=None,ids=None):
        self.poll();now=self.clock()
        if request is not None and (self.gate.request is None or any(request[k]!=self.gate.request[k] for k in ("request_id","leg")) or list(ids)!=self.gate.ids):
            return self.gate.fail("PREPARE_PARENT_DISPATCH_ID",now)
        if not self.gate.dispatched(now):return False
        chosen=deepcopy(self.gate.last)
        self.dispatches.append(dict(request=deepcopy(self.gate.request),selected=chosen,selected_received_ns=self.last_used["received_ns"],dispatch_ns=now,send_return_ns=None))
        return self.emit("dispatched",now,receipt_health_seq=chosen["health_seq"])
    def sent(self):
        now=self.clock();row=self.dispatches[-1];row["send_return_ns"]=now
        if now>row["selected"]["valid_until_ns"]:return self.gate.fail("PREPARE_PARENT_SEND_RETURN_EXPIRED",now)
        return True
    def nav_event(self,row):
        now=self.clock();kind=row["kind"]
        if kind=="accepted":
            # Only evidence consumed before the actual acceptance can prove
            # this boundary. Later queued samples are trailing, not renewal.
            prior=deepcopy(self.last_used)
            if prior is not None and prior["received_ns"]>row["steady_ns"]:
                self.gate.fail("PREPARE_PARENT_ACCEPT_RECEIPT_FUTURE",now)
            ok=self.gate.accepted(row,now)
            self.handoffs.append(dict(event=deepcopy(row),processed_ns=now,ok=ok,selected_at_accept=prior,decision=self.gate.decision(now)))
            return ok
        if kind=="stop_verified":
            self.poll();now=self.clock()
            if self.gate.request is not None:
                key=(self.gate.request["request_id"],self.gate.request["leg"])
                self.closed[key]=dict(request=deepcopy(self.gate.request),loaded_ids=deepcopy(self.gate.ids),steady_ns=now)
            return self.gate.close(row,now)
        return True
    def withdraw(self,*,failure=None):
        if self.gate.phase!="PREPARED":return False
        now=self.clock();req=deepcopy(self.gate.request);key=(req["request_id"],req["leg"])
        # PREPARED alone is not a receipt that no action was sent.
        # Refuse to erase any request with dispatch/accept evidence.
        if self.gate.actual is not None or any(x["request"]==req for x in self.dispatches) or any(request_key(x["event"])==req for x in self.handoffs):
            return self.gate.fail("PREPARE_PARENT_WITHDRAW_DISPATCH_EVIDENCE",now)
        extra={} if failure is None else {"failure_closure":deepcopy(failure)}
        record=dict(request=req,loaded_ids=deepcopy(self.gate.ids),steady_ns=now,first_parent_fault=deepcopy(self.gate.fault),failure_closure=deepcopy(failure),transport_sent=False)
        ok=self.emit("withdraw",now,**extra)
        record["transport_sent"]=ok;self.withdrawals.append(record)
        if not ok:return False # do not claim request closure on failed transport
        self.closed[key]=dict(request=req,loaded_ids=deepcopy(self.gate.ids),steady_ns=now)
        self.gate.used.add(key);self.gate.phase="IDLE";self.gate.request=None;self.gate.ids=None;self.gate.last=None
        return True
    def withdraw_failed(self,reason,*,nav_active,nav_locked,transfer_locked,deferred_pending,nav_quiescent,goal_count):
        if self.gate.phase!="PREPARED":return False
        now=self.clock()
        if (not isinstance(reason,str) or not reason or nav_active is not False or nav_locked is not True
            or transfer_locked is not True or deferred_pending is not False or type(nav_quiescent) is not bool
            or type(goal_count) is not int or goal_count<0):
            return self.gate.fail("PREPARE_PARENT_WITHDRAW_UNPROVEN_NO_SEND",now)
        self.gate.fail("PREPARE_PARENT_ABORTED_BEFORE_SEND",now)
        proof=dict(scope="ABORTED_UNDISPATCHED_REQUEST_NOT_STOP_ACK",reason=reason[:256],nav_active=False,
            nav_locked=True,transfer_locked=True,deferred_pending=False,nav_quiescent=nav_quiescent,goal_count=goal_count,
            first_parent_fault=deepcopy(self.gate.fault))
        return self.withdraw(failure=proof)
    def receipt(self):
        return dict(scope="CI_ADDITIVE_PREACCEPT_NOT_MOTION_AUTHORITY",decision=self.poll(),events=self.events,
            dispatches=self.dispatches,handoffs=self.handoffs,withdrawals=self.withdrawals,received=self.received,trailing=self.trailing,
            overflow=self.overflow,motion_authorization="NONE",existing_live_guard="UNCHANGED")
