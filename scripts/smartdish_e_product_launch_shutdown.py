"""E launch-owned shutdown; one graceful signal, fail-closed per-child audit."""
import os
import re
import signal
import subprocess

POLICY="E_NONINTERACTIVE_LAUNCH_OWNS_CHILD_SIGINT_V1"

def stop_launch(proc):
    # ros2 launch -n explicitly selects noninteractive LaunchService.
    # Only launch receives SIGINT; its shutdown event signals the children.
    # Group SIGKILL is emergency cleanup, never a green result.
    if proc.poll() is not None:return {"exit":proc.returncode,"forced":False}
    proc.send_signal(signal.SIGINT)
    try:return {"exit":proc.wait(timeout=20),"forced":False}
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid,signal.SIGKILL)
        return {"exit":proc.wait(timeout=10),"forced":True}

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
