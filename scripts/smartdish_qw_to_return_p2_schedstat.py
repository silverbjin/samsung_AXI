"""Read-only P2 scheduler counters; not solver attribution or acceptance."""
from pathlib import Path
import time

from smartdish_e_arch_resource_probe import proc_stat
from smartdish_e_perf_probe import thread_snapshot

IDENTITY=("pid","pid_start_ticks","tid","tid_start_ticks")
COUNTERS=("runtime_ns","runqueue_wait_ns","timeslices")

def parse_schedstat(raw):
    fields=raw.split()
    if len(fields)!=3 or not all(x.isascii() and x.isdecimal() for x in fields):
        raise ValueError("SCHEDSTAT_FORMAT")
    return dict(zip(COUNTERS,map(int,fields)))

def delta(first,last):
    if any(first[k]!=last[k] for k in IDENTITY):
        return None
    a,b=first["schedstat"],last["schedstat"]
    if a is None or b is None or any(a[k]>b[k] for k in COUNTERS):
        return None
    d={k:b[k]-a[k] for k in COUNTERS}
    if b["runqueue_wait_ns"]==b["timeslices"]==0:
        d["runqueue_wait_ns"]=None
    return d

def read_schedstat(row, proc=Path("/proc")):
    pid,tid=row["pid"],row["tid"]
    tasks=proc/str(pid)/"task"
    try:
        sched=parse_schedstat((tasks/str(tid)/"schedstat").read_text())
        if (proc_stat(pid,proc)["start_ticks"]!=row["pid_start_ticks"] or
            proc_stat(tid,tasks)["start_ticks"]!=row["tid_start_ticks"]):
            raise ValueError("SCHEDSTAT_IDENTITY_CHANGED")
    except (OSError,ValueError,IndexError) as exc:
        return dict(schedstat=None,schedstat_unavailable=type(exc).__name__)
    return dict(schedstat=sched)

def snapshot(root,proc=Path("/proc"),limit=256):
    if not 1<=limit<=4096 or root<=0:
        raise ValueError("P2_PROC_SCOPE")
    start=time.monotonic_ns()
    data=thread_snapshot(root,proc,limit)
    for row in data["rows"]:
        row.update(read_schedstat(row,proc))
    return dict(data,start_steady_ns=start,end_steady_ns=time.monotonic_ns(),
                scope="READ_ONLY_HOST_SCHEDSTAT_NOT_SOLVER_ATTRIBUTION")
