"""E launch-owned shutdown; one graceful signal, fail-closed per-child audit."""
import os
import re
import signal
import subprocess
import time
from pathlib import Path

POLICY="E_NONINTERACTIVE_LAUNCH_OWNS_CHILD_SIGINT_V1"

def process_identity(pid,token):
    try:
        p=Path("/proc")/str(pid)
        if p.stat().st_uid!=os.getuid():return None
        stat=(p/"stat").read_text().rsplit(")",1)[1].split()
        if stat[0]=="Z":return None
        if ("SMARTDISH_E_SESSION_TOKEN="+token).encode() not in (p/"environ").read_bytes().split(b"\0"):
            return None
        return dict(pid=pid,ppid=int(stat[1]),start_ticks=int(stat[19]))
    except (OSError,ValueError,IndexError):return None

def owned_identities(token):
    if not token:raise RuntimeError("E_SHUTDOWN_SESSION_TOKEN_REQUIRED")
    result={}
    for p in Path("/proc").iterdir():
        if not p.name.isdecimal() or int(p.name)==os.getpid():continue
        row=process_identity(int(p.name),token)
        if row:result[row["pid"]]=row
    return result

def gazebo_descendants(rows,launch_pid,launch_log):
    """Only nested descendants of the exact launch-recorded Gazebo processes.
    Never signal RSP/bridge/Nav2 directly and never match process names globally.
    """
    roots={int(m.group(1)) for m in re.finditer(
        r"\[INFO\] \[gazebo-\d+\]: process started with pid \[(\d+)\]",launch_log)}
    roots={pid for pid in roots if pid in rows and rows[pid]["ppid"]==launch_pid}
    result=[]
    for pid,row in sorted(rows.items()):
        if pid in roots or pid==launch_pid:continue
        parent=row["ppid"];seen={pid}
        while parent in rows and parent not in seen:
            if parent in roots:result.append(row);break
            seen.add(parent);parent=rows[parent]["ppid"]
    return result

def bridge_identity(rows,launch_pid,launch_log):
    """Find the exact launch-owned bridge, not arbitrary host processes."""
    matches=re.findall(r"\[INFO\] \[parameter_bridge-\d+\]: process started with pid \[(\d+)\]",launch_log)
    if len(matches)!=1:return None
    row=rows.get(int(matches[0]))
    return row if row is not None and row["ppid"]==launch_pid else None

def wait_bridge_exit(row,token,deadline,*,now=time.monotonic,sleep=time.sleep):
    """Bounded observation only. Launch, not this function, signals the bridge."""
    start=now();until=min(deadline,start+2.)
    while True:
        current=process_identity(row["pid"],token)
        if current is None or current["start_ticks"]!=row["start_ticks"]:
            return dict(pid=row["pid"],start_ticks=row["start_ticks"],observed_exit=True,started_s=start,ended_s=now())
        t=now()
        if t>=until:return dict(pid=row["pid"],start_ticks=row["start_ticks"],observed_exit=False,started_s=start,ended_s=t)
        sleep(min(.05,until-t))

def stop_launch(proc,launch_log,receipt,*,now=time.monotonic,sleep=time.sleep):
    """Launch owns direct children; separately signal only nested Gazebo writers.
    Do not parse any evidence until every exact-session process has exited.
    """
    token=os.environ.get("SMARTDISH_E_SESSION_TOKEN","")
    started=now();deadline=started+20.
    rows=owned_identities(token)
    nested=gazebo_descendants(rows,proc.pid,launch_log)
    receipt.update(policy=POLICY,initial_processes=list(rows.values()),nested_gazebo=nested,
                   nested_signals=[],started_s=started,deadline_s=deadline,all_writers_exited=False)
    if proc.poll() is not None:
        receipt["remaining"]=list(owned_identities(token).values())
        return {"exit":proc.returncode,"forced":False}
    bridge=bridge_identity(rows,proc.pid,launch_log)
    bridge_rows=[]
    ids=re.findall(r"\[INFO\] \[parameter_bridge-\d+\]: process started with pid \[(\d+)\]",launch_log)
    if len(ids)==2 and len(set(ids))==2:
        bridge_rows=[rows[int(pid)] for pid in ids if int(pid) in rows and rows[int(pid)]["ppid"]==proc.pid]
    proc.send_signal(signal.SIGINT)
    # Hypothesis under test: avoid our additional nested server SIGINT racing
    # ros_gz_bridge teardown. Direct children remain launch-owned; if the bridge
    # is slow, retain the original overall 20s budget and fail on any crash.
    if bridge is not None:
        receipt["bridge_before_nested"]=wait_bridge_exit(bridge,token,deadline,now=now,sleep=sleep)
    elif bridge_rows:
        bridge_deadline=min(deadline,now()+2.)
        receipt["bridge_before_nested"]=[wait_bridge_exit(x,token,bridge_deadline,now=now,sleep=sleep) for x in bridge_rows]
    else:receipt["bridge_before_nested"]=None
    for row in nested:
        # Reparenting during shutdown is expected; exact PID/start epoch/token must match.
        current=process_identity(row["pid"],token)
        if current is None or current["start_ticks"]!=row["start_ticks"]:continue
        try:
            os.kill(row["pid"],signal.SIGINT)
            receipt["nested_signals"].append(dict(pid=row["pid"],start_ticks=row["start_ticks"],signal="SIGINT"))
        except ProcessLookupError:pass
    forced=False
    try:
        proc.wait(timeout=max(.001,deadline-now()))
    except subprocess.TimeoutExpired:
        forced=True
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        proc.wait(timeout=10)
    # A ruby wrapper exit is not a writer-exit receipt. No successful parser
    # path may race the server, even if launch's direct-child audit is green.
    remaining=owned_identities(token)
    while remaining and now()<deadline and not forced:
        sleep(min(.05,max(0.,deadline-now())))
        remaining=owned_identities(token)
    receipt["remaining"]=list(remaining.values())
    receipt["elapsed_s"]=now()-started
    receipt["all_writers_exited"]=not remaining and not forced and proc.returncode==0
    # Residual processes are a failure; outer exact-token supervisor performs emergency cleanup.
    return {"exit":proc.returncode,"forced":forced or bool(remaining)}

def audit_children(text):
    starts={};ends={};signals={};faults=[]
    for line in text.splitlines():
        m=re.search(r"\[INFO\] \[([^\]]+)\]: process started with pid \[(\d+)\]",line)
        if m:
            name,pid=m.group(1),int(m.group(2))
            if name in starts:faults.append("DUPLICATE_START:"+name)
            starts[name]=pid
        m=re.search(r"\[INFO\] \[([^\]]+)\]: sending signal '(SIGINT|SIGTERM|SIGKILL)' to process\[([^\]]+)\]",line)
        if m:
            name,sg,target=m.groups()
            if name!=target:faults.append("SIGNAL_TARGET:"+name)
            signals.setdefault(name,[]).append(sg)
        m=re.search(r"\[(?:INFO|ERROR)\] \[([^\]]+)\]: process has (finished cleanly|died) \[pid (\d+)(?:, exit code (-?\d+))?",line)
        if m:
            name,kind,pid,code=m.groups();pid=int(pid)
            if name in ends:faults.append("DUPLICATE_EXIT:"+name)
            code=0 if kind=="finished cleanly" else int(code) if code is not None else None
            ends[name]={"pid":pid,"exit":code,"signals":list(signals.get(name,[]))}
        if re.search(r"Segmentation fault|Aborted \(core dumped\)|escalating to 'SIGKILL'",line,re.I):
            faults.append("CRASH_OR_KILL:"+line[:400])
    if not starts:faults.append("NO_CHILD_START")
    if set(starts)!=set(ends):faults.append("CHILD_EXIT_SET")
    for name,row in ends.items():
        if starts.get(name)!=row["pid"]:faults.append("PID_MISMATCH:"+name)
        code=row["exit"];sent=row["signals"]
        if code!=0 and not (code==-2 and "SIGINT" in sent or code==-15 and "SIGTERM" in sent):
            faults.append("UNEXPECTED_EXIT:"+name+":"+str(code))
        if "SIGKILL" in sent:faults.append("FORCED_CHILD:"+name)
    for name in signals:
        if name not in starts:faults.append("UNKNOWN_SIGNAL_TARGET:"+name)
    return {"policy":POLICY,"pass":not faults,"children":ends,"started_count":len(starts),"faults":faults}
