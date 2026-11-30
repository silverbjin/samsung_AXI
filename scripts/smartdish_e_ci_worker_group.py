"""CI harness worker lifetime, separate from product launch writer ownership."""
import subprocess,time
from pathlib import Path

class WorkerGroup:
    def __init__(self,root):
        self.root=Path(root);self.children={};self.receipt=None
    def start(self,kind,argv):
        if self.receipt is not None or kind in self.children:raise RuntimeError("E_STRESS_WORKER_STATE")
        with (self.root/(kind+".log")).open("x") as log:
            self.children[kind]=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT)
        return self.children[kind]
    def stop(self,boundary):
        if self.receipt is not None:return self.receipt
        begin=time.monotonic();(self.root/"stop").touch();exits={};forced=[]
        for kind,p in self.children.items():
            try:exits[kind]=p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                forced.append(kind);p.kill();exits[kind]=p.wait(timeout=5)
        self.receipt=dict(boundary=boundary,started_s=begin,ended_s=time.monotonic(),
                          pids={k:p.pid for k,p in self.children.items()},children=exits,forced=forced)
        return self.receipt
