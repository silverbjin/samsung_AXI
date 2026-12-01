"""Nonblocking, process-local diagnostic identity and health transport.

Unix datagram socketpair, inherited FD only. This is not a ROS command path.
No I/O on accepted/terminal/stop callback beyond a nonblocking small send.
"""
import json,math,select,socket,threading,time
from pathlib import Path

KEYS=("source_sha","run_id","request_id","leg","goal_uuid")
MAX_PACKET=8192
MAX_EVENTS=64
HEARTBEAT_MAX_AGE_S=.3 # shadow candidate; existing Odom freshness, not activated as a live gate

def identity(event):
    d={k:event[k] for k in KEYS}
    if any(not isinstance(v,str) or not v for v in d.values()):raise ValueError("ARCH_CHANNEL_ID")
    if len(d["source_sha"])!=40 or len(d["goal_uuid"])!=32 or d["goal_uuid"]=="0"*32 or any(c not in "0123456789abcdef" for c in d["source_sha"]+d["goal_uuid"]):
        raise ValueError("ARCH_CHANNEL_ID")
    if d["leg"] not in ("TO_TABLE","TO_RETURN","TO_HOME"):raise ValueError("ARCH_CHANNEL_LEG")
    return d

def encode(row):
    b=json.dumps(row,allow_nan=False,separators=(",",":")).encode()
    if not 0<len(b)<=MAX_PACKET:raise ValueError("ARCH_CHANNEL_PACKET_SIZE")
    return b

def send(sock,row):
    b=encode(row)
    if sock.send(b)!=len(b):raise RuntimeError("ARCH_CHANNEL_PARTIAL_SEND")

def pair():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
    for s in (a,b):s.setblocking(False)
    return a,b

class IdentityInbox:
    def __init__(self,source,run,bind,close_goal):
        self.source=source;self.run=run;self.bind=bind;self.close_goal=close_goal
        self.seq=0;self.last_event_ns=0;self.active=None;self.terminal=None
        self.seen=set();self.rows=[];self.fault=None
    def receive(self,event,received_ns):
        reason=None
        try:
            if self.fault:raise ValueError("ARCH_CHANNEL_ALREADY_FAULTED")
            if len(self.rows)>=MAX_EVENTS:raise ValueError("ARCH_CHANNEL_EVENT_CAPACITY")
            ident=identity(event)
            if ident["source_sha"]!=self.source or ident["run_id"]!=self.run:raise ValueError("ARCH_CHANNEL_SOURCE_RUN")
            if type(event.get("seq")) is not int or event["seq"]!=self.seq+1:raise ValueError("ARCH_CHANNEL_EVENT_SEQUENCE")
            if type(event.get("steady_ns")) is not int or not self.last_event_ns<=event["steady_ns"]<=received_ns:raise ValueError("ARCH_CHANNEL_EVENT_TIME")
            kind=event.get("kind")
            if kind=="accepted":
                ids=event.get("loaded_ids")
                if self.active is not None or ident["goal_uuid"] in self.seen:raise ValueError("ARCH_CHANNEL_GOAL_REUSE")
                if not self.bind(ident,ids):raise ValueError("ARCH_CHANNEL_BIND_REJECTED")
                self.active=ident;self.terminal=None;self.seen.add(ident["goal_uuid"])
            elif kind=="terminal":
                if ident!=self.active or self.terminal is not None:raise ValueError("ARCH_CHANNEL_TERMINAL_ID")
                terminal=event.get("terminal_status")
                if not isinstance(terminal,str) or not terminal:raise ValueError("ARCH_CHANNEL_TERMINAL_STATUS")
                self.terminal=terminal
            elif kind=="stop_verified":
                if ident!=self.active or self.terminal is None or event.get("terminal_status")!=self.terminal:raise ValueError("ARCH_CHANNEL_STOP_ID")
                if not self.close_goal(ident):raise ValueError("ARCH_CHANNEL_CLOSE_REJECTED")
                self.active=None;self.terminal=None
            else:raise ValueError("ARCH_CHANNEL_EVENT_KIND")
            self.seq=event["seq"];self.last_event_ns=event["steady_ns"]
        except (KeyError,ValueError,TypeError,RuntimeError) as exc:
            reason=str(exc);self.fault=self.fault or reason
        if len(self.rows)<MAX_EVENTS:
            self.rows.append(dict(event=event,received_ns=received_ns,status="ACK" if reason is None else "REJECTED",reason=reason))
        return reason is None
    def receipt(self):
        return dict(scope="SHADOW_IDENTITY_ONLY",source_sha=self.source,run_id=self.run,
            event_count=self.seq,rows=self.rows,active=self.active,terminal=self.terminal,
            first_fault=self.fault,motion_authorization="NONE")

def heartbeat_state(row,source,run,expected,now_ns,previous_seq=0):
    if row is None:return "MISSING"
    try:
        if row["source_sha"]!=source or row["run_id"]!=run or row["identity"]!=expected:return "ID_MISMATCH"
        if type(row["health_seq"]) is not int or row["health_seq"]<=previous_seq:return "SEQUENCE_INVALID"
        t=row["steady_ns"]
        if type(t) is not int or t<0 or t>now_ns:return "TIME_INVALID"
        if (now_ns-t)/1e9>HEARTBEAT_MAX_AGE_S:return "STALE"
        if row.get("motion_authorization")!="NONE":return "AUTHORITY_INVALID"
        return "FRESH_SHADOW"
    except (TypeError,KeyError):return "INVALID"

class HeartbeatReceiver:
    """Independent reader/writer thread; never blocks the A executor."""
    def __init__(self,sock,root,source,run,*,offer=None,prepare_offer=None):
        self.sock=sock;self.root=Path(root);self.source=source;self.run=run;self.offer=offer;self.prepare_offer=prepare_offer;self.prepare_count=0
        self.done=threading.Event();self.error=None;self.count=0;self.last_seq=0
        self.thread=threading.Thread(target=self.work,daemon=True)
        self.thread.start()
    def work(self):
        try:
            from contextlib import ExitStack
            with ExitStack() as stack:
                f=stack.enter_context((self.root/"health_received.jsonl").open("x",buffering=65536))
                pf=stack.enter_context((self.root/"prepare_received.jsonl").open("x",buffering=65536)) if self.prepare_offer is not None else None
                while True:
                    ready,_,_=select.select([self.sock],[],[],.05)
                    if not ready:
                        if self.done.is_set():break
                        continue
                    try:b=self.sock.recv(MAX_PACKET+1)
                    except BlockingIOError:continue
                    if not b:
                        if self.done.is_set():break
                        raise RuntimeError("ARCH_HEALTH_EMPTY_PACKET")
                    received=time.monotonic_ns()
                    if len(b)>MAX_PACKET:raise ValueError("ARCH_HEALTH_PACKET_SIZE")
                    row=json.loads(b)
                    if pf is not None and row.get("channel")=="ARCH_PREACCEPT_V1":
                        receipt=dict(row=row,received_ns=received)
                        self.prepare_offer(receipt);self.prepare_count+=1
                        pf.write(json.dumps(receipt,allow_nan=False,separators=(",",":"))+"\n")
                        continue
                    ident=identity(row["identity"])
                    status=heartbeat_state(row,self.source,self.run,ident,received,self.last_seq)
                    self.last_seq=row["health_seq"];self.count+=1
                    receipt=dict(row=row,received_ns=received,status=status)
                    if self.offer is not None:self.offer(receipt)
                    f.write(json.dumps(receipt,allow_nan=False,separators=(",",":"))+"\n")
        except Exception as exc:self.error=type(exc).__name__+":"+str(exc)
    def close(self):
        self.done.set();self.thread.join(3.)
        r=dict(scope="SHADOW_HEALTH_RECEIPTS",source_sha=self.source,run_id=self.run,
            count=self.count,last_seq=self.last_seq,error=self.error,prepare_count=self.prepare_count,
            stopped=not self.thread.is_alive(),motion_authorization="NONE")
        (self.root/"health_receipt.json").write_text(json.dumps(r,indent=2)+"\n")
        return r
