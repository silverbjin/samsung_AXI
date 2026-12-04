#!/usr/bin/env python3
"""Bounded read-only Gazebo transport and procfs performance diagnostic.
Never sends robot commands or changes system settings. Transport counts are
subscriber observations, not publisher completeness. No acceptance decision.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time
from smartdish_e_arch_resource_probe import proc_stat, subtree

CONTACT = re.compile(r"/smartdish/a04/contact/c[0-9]{3}\Z")
WORLD = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
PIN = re.compile(r"[0-9a-f]{40}\Z")


def ns(t):
    if not 0 <= t.nsec < 10**9:
        raise ValueError("INVALID_NSEC")
    return int(t.sec)*10**9+int(t.nsec)


class Counter:
    """Constant memory, lock owned by collector. No raw data replacement."""
    def __init__(self):
        self.count = self.repeated = self.reversed = 0
        self.first = self.last = None
        self.first_wall = self.last_wall = None
    def add(self, stamp, wall):
        if self.last is not None:
            self.repeated += int(stamp == self.last)
            self.reversed += int(stamp < self.last)
        if self.first is None:
            self.first, self.first_wall = stamp, wall
        self.last, self.last_wall = stamp, wall
        self.count += 1
    def result(self):
        def rate(a,b):
            return (self.count-1)*1e9/(b-a) if a is not None and b>a and self.count>1 else None
        return dict(count=self.count, first_stamp_ns=self.first, last_stamp_ns=self.last,
                    duplicate_adjacent=self.repeated, reversed=self.reversed,
                    observed_sim_hz=rate(self.first,self.last) if not self.reversed else None,
                    observed_wall_hz=rate(self.first_wall,self.last_wall),
                    scope="TRANSPORT_SUBSCRIBER_OBSERVATION_NOT_PUBLISHER_COMPLETENESS")


def thread_snapshot(root, proc=Path("/proc"), limit=4096):
    rows=[];unavailable=0;truncated=False
    for parent in subtree(root,proc):
        pid=parent["pid"]
        try:
            tids=sorted((p for p in (proc/str(pid)/"task").iterdir() if p.name.isdecimal()),key=lambda p:int(p.name))
        except OSError:
            unavailable+=1
            continue
        for tid in tids:
            if len(rows)>=limit:
                truncated=True
                break
            try:
                # proc_stat(root/tid/stat) works with /proc/<pid>/task as root.
                row=proc_stat(int(tid.name),proc/str(pid)/"task")
                rows.append(dict(pid=pid,pid_start_ticks=parent["start_ticks"],tid=row["pid"],
                                 tid_start_ticks=row["start_ticks"],comm=row["comm"],
                                 cpu_ticks=row["user_ticks"]+row["system_ticks"]))
            except (OSError,ValueError,IndexError):
                unavailable+=1
        if truncated:break
    return dict(rows=rows,unavailable=unavailable,truncated=truncated,ticks_per_s=os.sysconf("SC_CLK_TCK"))


def thread_delta(a,b,elapsed_ns):
    if elapsed_ns<=0 or a["ticks_per_s"]!=b["ticks_per_s"]:raise ValueError("THREAD_TIME")
    def key(r):return tuple(r[k] for k in ("pid","pid_start_ticks","tid","tid_start_ticks"))
    previous={key(r):r for r in a["rows"]}
    rows=[]
    for r in b["rows"]:
        old=previous.get(key(r))
        if old is None or r["cpu_ticks"]<old["cpu_ticks"]:continue
        rows.append(dict(r,cpu_percent=100*(r["cpu_ticks"]-old["cpu_ticks"])*1e9/b["ticks_per_s"]/elapsed_ns))
    return sorted(rows,key=lambda r:-r["cpu_percent"])

def gazebo_leader_schedstat(snapshot, proc=Path("/proc")):
    """Sample the Ruby process leaders. Roles are resolved from launch and PPID at review."""
    from smartdish_qw_to_return_p2_schedstat import read_schedstat
    leaders=[]
    for row in snapshot["rows"]:
        if row["pid"]!=row["tid"] or row["comm"]!="ruby":
            continue
        start=time.monotonic_ns()
        measurement=read_schedstat(row,proc)
        leaders.append(dict(row,**measurement,start_steady_ns=start,end_steady_ns=time.monotonic_ns()))
    return leaders


def gazebo_renderer_evidence(snapshot, observed, proc=Path("/proc")):
    """Capture one Linux renderer fingerprint per live Ruby process identity."""
    for leader in snapshot["rows"]:
        pid=leader["pid"]
        key=(pid,leader["pid_start_ticks"])
        if pid!=leader["tid"] or leader["comm"]!="ruby" or key in observed:
            continue
        threads=[r["comm"] for r in snapshot["rows"] if r["pid"]==pid
                 and (":gdrv" in r["comm"] or r["comm"].startswith("llvmpipe-"))]
        if not threads:
            continue
        task=proc/str(pid)
        try:
            start=time.monotonic_ns()
            d3d12=any("libd3d12" in line for line in (task/"maps").read_text().splitlines())
            env=(task/"environ").read_bytes().split(b"\0")
            flags=[x.decode() for x in env if x.startswith((b"GALLIUM_DRIVER=",b"MESA_D3D12_DEFAULT_ADAPTER_NAME="))]
            if proc_stat(pid,proc)["start_ticks"]!=key[1]:
                continue
            observed[key]=dict(pid=pid,start_ticks=key[1],driver_threads=threads,
                               d3d12_library_mapped=d3d12,renderer_env=flags,steady_ns=start)
        except (OSError,ValueError,IndexError):
            continue


def gpu_snapshot():
    try:
        exe=Path("/usr/lib/wsl/lib/nvidia-smi")
        cmd=str(exe) if exe.is_file() else "nvidia-smi"
        p=subprocess.run([cmd,"--query-gpu=utilization.gpu,utilization.memory,memory.used",
                          "--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=2)
        if p.returncode!=0:return dict(status="UNKNOWN_COMMAND_FAILED",exit_code=p.returncode)
        rows=[]
        for line in p.stdout.splitlines():
            a,b,c=[int(x.strip()) for x in line.split(",")]
            if not (0<=a<=100 and 0<=b<=100 and c>=0):raise ValueError("GPU_RANGE")
            rows.append(dict(gpu_percent=a,memory_percent=b,memory_used_mib=c))
        return dict(status="MEASURED" if rows else "UNKNOWN_EMPTY",rows=rows,scope="DEVICE_WIDE_NOT_PROCESS_ATTRIBUTION")
    except (OSError,subprocess.TimeoutExpired,ValueError):
        return dict(status="UNKNOWN_UNAVAILABLE")


class Collector:
    def __init__(self,world,contacts):
        if not WORLD.fullmatch(world) or len(contacts)>4 or len(set(contacts))!=len(contacts) or any(not CONTACT.fullmatch(c) for c in contacts):
            raise ValueError("PROBE_SCOPE")
        self.world=world;self.contacts=contacts;self.lock=threading.Lock()
        self.counters={c:Counter() for c in contacts};self.stats=[];self.stats_count=0;self.errors=0
        self.stats_truncated=False
    def stats_callback(self,msg):
        try:
            row=dict(steady_ns=time.monotonic_ns(),sim_ns=ns(msg.sim_time),real_ns=ns(msg.real_time),
                     iterations=int(msg.iterations),paused=bool(msg.paused),native_rtf=float(msg.real_time_factor))
            if not math.isfinite(row["native_rtf"]):raise ValueError("RTF")
            with self.lock:
                self.stats_count+=1
                # 12000 rows is bounded; incomplete traces are explicitly marked.
                if len(self.stats)<24000:self.stats.append(row)
                else:self.stats_truncated=True
        except (ValueError,OverflowError):
            with self.lock:self.errors+=1
    def contact_callback(self,topic,msg):
        try:
            if not msg.HasField("header") or not msg.header.HasField("stamp"):raise ValueError("STAMP")
            t=ns(msg.header.stamp);w=time.monotonic_ns()
            with self.lock:self.counters[topic].add(t,w)
        except (ValueError,OverflowError):
            with self.lock:self.errors+=1
    def subscribe(self):
        from gz.transport13 import Node
        from gz.msgs10.world_stats_pb2 import WorldStatistics
        from gz.msgs10.contacts_pb2 import Contacts
        self.node=Node()
        self.node.subscribe(WorldStatistics,"/world/"+self.world+"/stats",self.stats_callback)
        for c in self.contacts:
            self.node.subscribe(Contacts,c,lambda msg,topic=c:self.contact_callback(topic,msg))
    def snapshot(self):
        with self.lock:
            return dict(native_stats=list(self.stats),native_stats_received=self.stats_count,
                        native_stats_truncated=self.stats_truncated,callback_errors=self.errors,
                        contacts={c:v.result() for c,v in self.counters.items()})


def collect(world,contacts,root_pid,duration,source_sha,run_id,stop=None,*,server_schedstat=False):
    stop=threading.Event() if stop is None else stop
    if not PIN.fullmatch(source_sha) or not re.fullmatch(r"[A-Za-z0-9_-]{1,96}",run_id):
        raise ValueError("PROBE_IDENTITY")
    partition=os.environ.get("GZ_PARTITION","")
    if not partition.startswith(("smartdish_a04_owner_","smartdish_perf_fixture_","smartdish_a04_e_")):
        raise ValueError("PROBE_PARTITION")
    if not 1<=duration<=2000 or root_pid<=0:raise ValueError("PROBE_BOUNDS")
    c=Collector(world,contacts);c.subscribe()
    start=time.monotonic_ns();prev=None;prev_at=None; samples=[]
    renderers={}
    while not stop.is_set() and time.monotonic_ns()-start<duration*1e9:
        at=time.monotonic_ns();t=thread_snapshot(root_pid)
        scheduler={}
        if server_schedstat:
            sched_start=time.monotonic_ns()
            cpu_start=time.process_time_ns()
            leaders=gazebo_leader_schedstat(t)
            gazebo_renderer_evidence(t,renderers)
            scheduler=dict(gazebo_leader_schedstat=leaders,scheduler_probe_wall_ns=time.monotonic_ns()-sched_start,
                           scheduler_probe_cpu_ns=time.process_time_ns()-cpu_start)
        gpu=gpu_snapshot();end=time.monotonic_ns()
        samples.append(dict(steady_ns=at,probe_wall_ns=end-at,thread_snapshot=t,
                            thread_cpu=thread_delta(prev,t,at-prev_at)[:30] if prev is not None else [],
                            gpu=gpu,**scheduler))
        prev,prev_at=t,at
        # Avoid busy loop; work time is separately measured.
        stop.wait(max(0,min(2-(end-at)/1e9,duration-(end-start)/1e9)))
    result=c.snapshot()
    if server_schedstat:
        result.update(scheduler_scope="READ_ONLY_GAZEBO_LEADER_SCHEDSTAT",renderer_processes=list(renderers.values()))
    return dict(result,scope="PERF_DIAGNOSTIC_ONLY",motion_authorization="NONE",acceptance=False,
                source_sha=source_sha,run_id=run_id,world=world,partition=partition,
                root_pid=root_pid,elapsed_ns=time.monotonic_ns()-start,samples=samples,
                stop_requested=stop.is_set(),
                status="MEASURED_REVIEW_REQUIRED" if result["native_stats_received"] and not result["native_stats_truncated"] and not result["callback_errors"] else "HOLD_NATIVE_STATS_OR_CALLBACK",
                producer_rate_scope="OBSERVED_GZ_TRANSPORT_NOT_DIRECT_PUBLISHER_COUNTER",
                queue_high_water=None)



class ProbeChild:
    """Lifecycle of one optional diagnostic child; no control or QA authority."""
    def __init__(self,root,source,run,world,contacts,root_pid=None,*,server_schedstat=False):
        self.root=Path(root);self.source=source;self.run=run;self.world=world
        self.contacts=tuple(contacts);self.root_pid=os.getpid() if root_pid is None else root_pid
        self.server_schedstat=server_schedstat
        self.process=None;self.log=None;self.error=None;self.forced=False
        self.stop_requested=False;self.closed=False
        if not PIN.fullmatch(source) or not re.fullmatch(r"[A-Za-z0-9_-]{1,96}",run):
            raise ValueError("PROBE_CHILD_IDENTITY")
        Collector(world,list(self.contacts))
    def start(self):
        if self.process is not None or self.closed:raise RuntimeError("PROBE_CHILD_REUSE")
        try:
            self.log=(self.root/"perf_native.log").open("x")
            args=[sys.executable,"-u",str(Path(__file__).resolve()),"--world",self.world,
                  "--source-sha",self.source,"--run-id",self.run,
                  "--duration","2000","--root-pid",str(self.root_pid),
                  "--out",str(self.root/"perf_native.json")]
            for topic in self.contacts:args.extend(("--contact",topic))
            if self.server_schedstat:args.append("--server-schedstat")
            self.process=subprocess.Popen(args,stdout=self.log,stderr=subprocess.STDOUT)
        except (OSError,ValueError) as e:self.error=type(e).__name__
    def request_stop(self):
        if self.stop_requested:return
        self.stop_requested=True
        try:
            if self.process is not None and self.process.poll() is None:self.process.send_signal(signal.SIGINT)
        except OSError as e:self.error=type(e).__name__
    def close(self):
        if self.closed:raise RuntimeError("PROBE_CHILD_ALREADY_CLOSED")
        self.closed=True;self.request_stop()
        rc=None;digest=None;measurement=None
        try:
            if self.process is not None:
                try:rc=self.process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    self.forced=True;self.process.kill();rc=self.process.wait(timeout=3)
            if self.log is not None:self.log.close()
            path=self.root/"perf_native.json"
            if path.is_file():
                data=path.read_bytes()
                r=json.loads(data)
                if (r.get("source_sha")!=self.source or r.get("run_id")!=self.run
                    or r.get("world")!=self.world or r.get("scope")!="PERF_DIAGNOSTIC_ONLY"
                    or r.get("motion_authorization")!="NONE" or r.get("acceptance") is not False):
                    raise ValueError("PROBE_CHILD_RECEIPT_IDENTITY")
                digest=hashlib.sha256(data).hexdigest();measurement=r.get("status")
        except (OSError,ValueError,subprocess.TimeoutExpired) as e:self.error=type(e).__name__
        result=dict(scope="OPTIONAL_PERF_DIAGNOSTIC_NOT_ACCEPTANCE",source_sha=self.source,run_id=self.run,
                    child_exit=rc,forced=self.forced,error=self.error,measurement=measurement,
                    measurement_sha256=digest,motion_authorization="NONE",
                    status="MEASURED_REVIEW_REQUIRED" if rc==0 and not self.forced and self.error is None and measurement=="MEASURED_REVIEW_REQUIRED" else "PERF_DIAGNOSTIC_HOLD")
        (self.root/"perf_native_receipt.json").write_text(json.dumps(result,indent=2)+"\n")
        return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--world",required=True);p.add_argument("--contact",action="append",default=[])
    p.add_argument("--root-pid",required=True,type=int);p.add_argument("--duration",required=True,type=int)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--server-schedstat",action="store_true")
    a=p.parse_args()
    stop=threading.Event()
    def on_stop(*_):stop.set()
    old={sig:signal.signal(sig,on_stop) for sig in (signal.SIGINT,signal.SIGTERM)}
    try:
        with a.out.open("x") as f:
            r=collect(a.world,a.contact,a.root_pid,a.duration,a.source_sha,a.run_id,stop,
                      server_schedstat=a.server_schedstat)
            json.dump(r,f,allow_nan=False,separators=(",",":"));f.write("\n")
    finally:
        for sig,h in old.items():signal.signal(sig,h)
    print("PERF_PROBE_RESULT="+r["status"])
    return 0 if r["status"]=="MEASURED_REVIEW_REQUIRED" else 3

if __name__=="__main__":raise SystemExit(main())
