"""CI additive observation-fault monitor: no new velocity or action interface.
Receiver thread offers immutable receipts to a bounded FIFO; A executor alone
owns the gate. Monotonic receipt and evaluation instants are never conflated.
"""
from queue import Queue,Empty,Full
import time
from smartdish_e_arch_health_gate import HealthGate
class OnlineHealth:
    def __init__(self,source,run,*,capacity=64,clock=time.monotonic_ns):
        self.gate=HealthGate(source,run);self.clock=clock;self.queue=Queue(maxsize=capacity)
        self.overflow=False;self.processed=0;self.last=None;self.events=[];self.injection=None
    def offer(self,receipt):
        try:self.queue.put_nowait(receipt)
        except Full:self.overflow=True
    def event(self,row):
        now=self.clock()
        if row["kind"]=="accepted":ok=self.gate.bind(row,now)
        else:ok=self.gate.event(row,now)
        self.events.append(dict(event=row,processed_ns=now,accepted=ok))
        return ok
    def poll(self):
        if self.overflow:self.gate.fail("ARCH_HEALTH_RECEIPT_QUEUE_OVERFLOW",self.clock())
        for _ in range(self.queue.maxsize):
            try:r=self.queue.get_nowait()
            except Empty:break
            self.processed+=1;self.last=r
            if self.gate.active is not None:
                self.gate.observe(r["row"],r["received_ns"],evaluation_ns=self.clock())
            elif r["row"]["identity"]["goal_uuid"] not in self.gate.closed:
                self.gate.fail("ARCH_HEALTH_UNEXPECTED_UNBOUND_RECEIPT",self.clock())
        return self.gate.decision(self.clock())
    def receipt(self):
        return dict(scope="CI_ADDITIVE_CANCEL_ONLY_NOT_MOTION_AUTHORIZATION",decision=self.gate.decision(self.clock()),
            processed=self.processed,overflow=self.overflow,last_consumed=self.last,events=self.events,
            injection=self.injection,motion_authorization="NONE",existing_live_guard="UNCHANGED")
