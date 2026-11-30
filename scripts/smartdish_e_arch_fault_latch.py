"""Sticky shadow safety fault delivery, independent of periodic heartbeat.
Only active Goal snapshots can latch; later healthy samples cannot clear.
No motion authority, no direct cancellation or publication.
"""
from copy import deepcopy
class FaultLatch:
    def __init__(self):
        self.codes=[];self.first=None
    def observe(self,row):
        ident=row.get("identity")
        if ident is None:return False
        faults=row["candidate_faults"]
        if not isinstance(faults,list) or any(not isinstance(x,str) or not x for x in faults):raise ValueError("ARCH_LATCH_FAULT_CONTRACT")
        new=[x for x in faults if x not in self.codes]
        for x in new:
            if x not in self.codes:self.codes.append(x)
        if new and self.first is None:
            self.first=dict(identity=deepcopy(ident),health_seq=row["health_seq"],
                steady_ns=round(row["steady_s"]*1e9),codes=list(new))
        return bool(new)
    def fields(self):
        return dict(latched_safety_faults=list(self.codes),first_safety_fault=deepcopy(self.first))
    def heartbeat_faults(self,instant):
        return list(dict.fromkeys([*instant,*self.codes]))
def heartbeat_due(now,last_beat,ident,last_id,new_fault):
    return ident is not None and (new_fault or ident!=last_id or now-last_beat>=.1)
