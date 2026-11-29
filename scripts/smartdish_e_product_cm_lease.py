"""Read-only Collision Monitor lifecycle lease. No motion or lifecycle mutation."""
import json
import threading
import time

MAX_AGE=2.
SEND_MAX_AGE=.8

class CmLease:
    def __init__(self,write,*,now=time.monotonic):
        self.now=now;self.write=write;self.lock=threading.Lock()
        self.last=None;self.pending=None;self.seq=0
    def request(self):
        with self.lock:
            if self.pending is not None:raise RuntimeError("CM_DUPLICATE_REQUEST")
            self.seq+=1
            self.pending={"seq":self.seq,"sent_s":self.now()}
            self.write({"event":"request",**self.pending})
            return self.seq
    def response(self,seq,state,error=None):
        with self.lock:
            if self.pending is None or self.pending["seq"]!=seq:raise RuntimeError("CM_RESPONSE_ID")
            at=self.now();p=self.pending;self.pending=None
            self.last=dict(**p,received_s=at,rtt_s=at-p["sent_s"],state=state,error=error)
            self.write({"event":"response",**self.last})
    def snapshot(self):
        with self.lock:
            t=self.now();last=self.last;pending=self.pending
            age=None if last is None else t-last["received_s"]
            active=bool(last and last["state"]==3 and last["error"] is None
                        and 0<=last["rtt_s"]<=MAX_AGE and 0<=age<=MAX_AGE
                        and (pending is None or 0<=t-pending["sent_s"]<=MAX_AGE))
            return dict(cm_active=active,cm_age_s=age,cm_response=None if last is None else dict(last),
                        cm_pending=None if pending is None else dict(pending),checked_s=t)
    def send_ready(self):
        r=self.snapshot()
        return r["cm_active"] and r["cm_age_s"]<=SEND_MAX_AGE
