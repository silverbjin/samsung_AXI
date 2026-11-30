"""One bounded no-motion AMCL update during pre-goal discovery.
Never manufactures a pose, sets initialpose, changes lifecycle or grants READY.
The existing all-flags gate must observe the real AMCL callback.
"""
class StartupAmclUpdate:
    def __init__(self,receipt):
        self.r=receipt;self.pending=None
        receipt.update(policy="ONE_NOMOTION_UPDATE_IF_ONLY_AMCL_MISSING",state="NOT_NEEDED",state_probes=0,update_calls=0)
    def tick(self,flags,now,deadline,*,fresh,probe_ready,update_ready,probe,update):
        if self.pending is not None and self.pending.done():
            phase=self.r["state"]
            try:
                result=self.pending.result()
                if result is None:raise RuntimeError("empty service result")
                if phase=="STATE_PENDING":
                    self.r["amcl_state_id"]=int(result.current_state.id)
                    self.r["state"]="ACTIVE_CONFIRMED" if self.r["amcl_state_id"]==3 else "INACTIVE_NO_UPDATE"
                else:
                    self.r["state"]="UPDATE_ACK_WAIT_REAL_POSE";self.r["response_s"]=now
            except Exception as exc:
                self.r.update(state="SERVICE_ERROR",error=repr(exc))
            self.pending=None
        if flags.get("amcl") is True:
            if self.r["update_calls"]:self.r.setdefault("pose_observed_s",now)
            return
        if (now>=deadline or not fresh or flags.get("amcl") is not False or not all(v is True for k,v in flags.items() if k!="amcl") or self.pending is not None):return
        if self.r["state"]=="NOT_NEEDED" and probe_ready and update_ready:
            self.r.update(state="STATE_PENDING",state_probes=1,probe_s=now)
            try:self.pending=probe()
            except Exception as exc:self.r.update(state="SERVICE_ERROR",error=repr(exc))
        elif self.r["state"]=="ACTIVE_CONFIRMED" and update_ready:
            self.r.update(state="UPDATE_PENDING",update_calls=1,request_s=now,eligibility_flags=dict(flags))
            try:self.pending=update()
            except Exception as exc:self.r.update(state="SERVICE_ERROR",error=repr(exc))
