"""Read-only Linux process/cgroup telemetry for CI shadow diagnosis.
Never changes clocks, affinity, priorities, quotas, or ROS settings.
A separate thread samples cumulative counters; absence is explicit.
"""
import json,os,threading,time
from pathlib import Path

def proc_stat(pid,root=Path("/proc")):
    # comm can contain spaces or parentheses; split after its final ')'.
    raw=(root/str(pid)/"stat").read_text()
    left=raw.index("(");right=raw.rindex(")")
    v=raw[right+2:].split()
    return dict(pid=int(raw[:left].strip()),comm=raw[left+1:right],ppid=int(v[1]),
        user_ticks=int(v[11]),system_ticks=int(v[12]),start_ticks=int(v[19]),rss_pages=int(v[21]))

def subtree(root_pid,proc=Path("/proc")):
    rows={}
    for p in proc.iterdir():
        if not p.name.isdecimal():continue
        try:r=proc_stat(int(p.name),proc)
        except (OSError,ValueError,IndexError):continue # process exited during read
        rows[r["pid"]]=r
    selected={root_pid}
    while True:
        more={pid for pid,r in rows.items() if r["ppid"] in selected}
        if more<=selected:break
        selected|=more
    return [rows[p] for p in sorted(selected) if p in rows]

def read_counter(path):
    try:return {"available":True,"text":Path(path).read_text()[:4096]}
    except OSError as exc:return {"available":False,"reason":type(exc).__name__}

def snapshot(root_pid):
    start=time.monotonic_ns()
    rows=subtree(root_pid)
    # Read only. A disappearing process remains explicit rather than fabricated.
    for r in rows:
        try:r["allowed_cpus"]=sorted(os.sched_getaffinity(r["pid"]))
        except (OSError,ProcessLookupError):r["allowed_cpus"]=None
    return dict(steady_ns=start,end_ns=time.monotonic_ns(),root_pid=root_pid,
        processes=rows,clock_ticks_per_s=os.sysconf("SC_CLK_TCK"),page_size=os.sysconf("SC_PAGE_SIZE"),
        cpu_stat=read_counter("/sys/fs/cgroup/cpu.stat"),cpu_max=read_counter("/sys/fs/cgroup/cpu.max"),
        cpu_pressure=read_counter("/proc/pressure/cpu"),io_pressure=read_counter("/proc/pressure/io"),
        memory_current=read_counter("/sys/fs/cgroup/memory.current"),
        scope="READ_ONLY_PROCFS_CGROUP_CUMULATIVE_NOT_CAUSAL_PROOF")
class ResourceProbe:
    def __init__(self,root,source,run,root_pid=None):
        self.root=Path(root);self.source=source;self.run=run;self.pid=os.getpid() if root_pid is None else root_pid
        self.stop=threading.Event();self.rows=0;self.error=None
        self.thread=threading.Thread(target=self.work,daemon=True);self.thread.start()
    def work(self):
        try:
            with (self.root/"resource_samples.jsonl").open("x",buffering=65536) as f:
                while True:
                    r=snapshot(self.pid);self.rows+=1
                    f.write(json.dumps(r|dict(source_sha=self.source,run_id=self.run,seq=self.rows),separators=(",",":"),allow_nan=False)+"\n")
                    if self.stop.wait(1.):break
        except Exception as exc:self.error=type(exc).__name__+":"+str(exc)
    def close(self):
        self.stop.set();self.thread.join(3.)
        r=dict(source_sha=self.source,run_id=self.run,samples=self.rows,error=self.error,stopped=not self.thread.is_alive(),
            scope="READ_ONLY_DIAGNOSTIC",motion_authorization="NONE")
        (self.root/"resource_receipt.json").write_text(json.dumps(r,indent=2)+"\n")
        return r
