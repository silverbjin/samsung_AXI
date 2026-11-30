"""Isolated CI negative fixture only. No motion command or live authority."""
import time
from copy import deepcopy

class PreSendCmProbe:
    def __init__(self,call,write,*,clock=time.monotonic_ns):
        self.call=call;self.write=write;self.clock=clock;self.future=None;self.record=None
    def tick(self,decision,facts,old_graph):
        # This fixture never permits a Goal send, even if ready.
        if self.record is None and decision["ready_shadow"]:
            if (decision["phase"]!="PREPARED" or decision["actual_uuid"] is not None
                or decision["request"]["leg"]!="TO_TABLE" or decision["fault"] is not None
                or facts!={"nav_active":False,"goal_count":0,"stationary":True}
                or old_graph["cm_active"] is not True):
                raise RuntimeError("ARCH_CM_NEGATIVE_ADMISSION")
            self.record=dict(scope="CI_ACTUAL_CM_DEACTIVATE_BEFORE_FIRST_SEND",request=deepcopy(decision["request"]),
                facts=deepcopy(facts),old_graph=deepcopy(old_graph),requested_ns=self.clock(),response=None)
            self.write(self.record)
            self.future=self.call()
        self.poll()
        return False
    def poll(self):
        if self.future is not None and self.future.done():
            t=self.clock()
            response=self.future.result()
            self.record["response"]=dict(success=response.success is True,received_ns=t)
            self.future=None;self.write(self.record)
            if self.record["response"]["success"] is not True:
                raise RuntimeError("ARCH_CM_NEGATIVE_TRANSITION_REJECTED")
