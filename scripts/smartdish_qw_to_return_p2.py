#!/usr/bin/env python3
"""Two stationary one-factor BAAB diagnostic blocks. No product control."""
import argparse
import fcntl
from pathlib import Path
import json
import math
import os
import re
import statistics
import subprocess
import threading
import time

from smartdish_qw_to_return_p1 import arm, inputs, need, sha
from smartdish_qw_to_return_p2_schedstat import snapshot

CONFIG={
    "CONTROL_LOADED":(True,False),
    "METERED_LOADED":(True,True),
    "NO_POSE_TRANSPORT_LOADED":(False,True),
}
BLOCKS=(
    ("PROBE_OVERHEAD",("METERED_LOADED","CONTROL_LOADED","CONTROL_LOADED","METERED_LOADED")),
    ("POSE_TRANSPORT_EFFECT",("NO_POSE_TRANSPORT_LOADED","METERED_LOADED","METERED_LOADED","NO_POSE_TRANSPORT_LOADED")),
)

def compare_block(order,rows):
    if tuple(x["arm"] for x in rows)!=order or not all(x["metric_valid"] for x in rows):
        return dict(decision="HOLD_INCOMPLETE")
    a,b,c,d=[x["rtf"]["native_rtf"] for x in rows]
    need(all(math.isfinite(x) and x>0 for x in (a,b,c,d)),"P2_RTF")
    drift=100*max(abs(a-d),abs(b-c))
    contrast=100*(statistics.fmean((a,d))-statistics.fmean((b,c)))
    decision=("HOLD_REPEAT_DRIFT" if drift>3 else
              "DIRECTIONAL_EFFECT" if abs(contrast)>=3 else "SUBTHRESHOLD")
    return dict(decision=decision,repeat_drift_pp=drift,outer_minus_inner_pp=contrast)

def marker(source,blocks,status="RUNNING"):
    return dict(source_sha=source,blocks=blocks,status=status,scope="P2_GUI_STATIONARY_DIAGNOSTIC",
                owner_acceptance="HOLD",motion_authorization="NONE",product_acceptance=False,goal_pass=False)

class Probe:
    def __init__(self):
        self.stop=threading.Event()
        self.count=0
        self.error=None
        self.t=None

    def start(self,pid,path):
        def work():
            try:
                with path.open("x") as f:
                    while not self.stop.is_set():
                        r=snapshot(pid)
                        f.write(json.dumps(r,separators=(",",":"),allow_nan=False)+"\n")
                        f.flush()
                        self.count+=1
                        self.stop.wait(2)
            except Exception as e:
                self.error=repr(e)
        self.t=threading.Thread(target=work,daemon=True)
        self.t.start()

    def finish(self):
        self.stop.set()
        self.t.join(5)
        return dict(stopped=not self.t.is_alive(),samples=self.count,error=self.error)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    repo=Path(__file__).resolve().parents[1]
    def git(*args):
        return subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()
    need(re.fullmatch("[a-f0-9]{40}",a.source) and git("rev-parse","HEAD")==a.source
         and not git("status","--porcelain","--untracked-files=no"),"P2_PIN")
    need(os.geteuid()!=0 and os.uname().nodename.lower()=="desktop-edhhfag" and os.environ.get("WSL_DISTRO_NAME"),"P2_HOST")
    evidence_root=Path.home()/".local/state/smartdish-rtf-stage-evidence"
    lock=evidence_root/"delegated-d.lock"
    need(lock.is_file() and not lock.is_symlink() and a.out.parent.resolve()==evidence_root.resolve()
         and re.fullmatch(r"qw-to-return-p2-[a-z0-9_-]{1,90}",a.out.name),"P2_OUT_OR_LOCK")
    with lock.open("r+") as lease:
        fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return run(a)

def run(a):
    assets=inputs()
    a.out.mkdir(parents=True,exist_ok=False)
    blocks=[]
    def save(status):
        tmp=a.out/"state.tmp";tmp.write_text(json.dumps(marker(a.source,blocks,status),indent=2,allow_nan=False)+"\n")
        tmp.replace(a.out/"state.json")
        print("P2_STATE",status,sha(a.out/"state.json"),flush=True)
    for label,order in BLOCKS:
        rows=[];record=dict(name=label,history=rows)
        blocks.append(record)
        for i,name in enumerate(order):
            record["next_arm"]=name;save("RUNNING")
            obs,probe=CONFIG[name]
            try:
                r=arm(name,a.out/f"{label}_{i+1}",a.source,*assets,pose_transport=obs,
                      probe=Probe() if probe else None)
                if probe:
                    t=r.get("thread_probe",{})
                    if not (t.get("stopped") and not t.get("error") and t.get("samples",0)>=5):
                        r["metric_valid"]=False;r["thread_probe_hold"]="NO_VALID_THREAD_SERIES"
            except Exception as e:r=dict(arm=name,metric_valid=False,error=repr(e))
            rows.append(r);record["comparison"]=compare_block(order,rows)
            if not r["metric_valid"]:
                save("HOLD_ARM");return 2
        record.pop("next_arm")
    # An overhead effect or repeat drift precludes treating the observer contrast as causal.
    blocks[-1]["attribution_scope"]="DIRECTIONAL_DIAGNOSTIC_ONLY" if blocks[0]["comparison"]["decision"]=="SUBTHRESHOLD" else "HOLD_PROBE_OVERHEAD_OR_DRIFT"
    save("TERMINAL_DIAGNOSTIC")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
