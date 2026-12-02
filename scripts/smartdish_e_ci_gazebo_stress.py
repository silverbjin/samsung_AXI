#!/usr/bin/env python3
"""DBG38 CI-only actual Gazebo stress. No sensor publishers or modified product safety limits."""
import hashlib,json,math,os,subprocess,sys,tarfile,threading,time
from pathlib import Path
from smartdish_e_ci_worker_group import WorkerGroup
from smartdish_e_product_shutdown_recovery import review_blocked_gate

PROFILES=("recover","block")
EXEC_PROFILES=("baseline",*PROFILES)
def need(ok,code):
    if not ok:raise RuntimeError(code)
def save(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False)+"\n")
def rows(s):return [json.loads(x) for x in s.splitlines() if x]
def resource_jsonl(row):return json.dumps(row,separators=(",",":"),allow_nan=False)+"\n"
def scope():
    need(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
         and Path("/.dockerenv").is_file() and not os.environ.get("WSL_DISTRO_NAME")
         and os.environ.get("GITHUB_WORKSPACE")=="/work"
         and os.environ.get("GZ_PARTITION","").startswith("smartdish_a04_e_")
         and os.environ.get("SMARTDISH_E_STRESS_PROFILE") in EXEC_PROFILES
         and os.environ.get("SMARTDISH_E_SESSION_TOKEN","").startswith("smartdish-e-")
         and len(os.environ.get("GITHUB_SHA",""))==40,"E_STRESS_SCOPE")

def load(root):
    start=time.monotonic();cpu=time.process_time();count=0;buf=b"x"*1048576
    with (root/"load.bin").open("wb") as f,(root/"load.jsonl").open("x",buffering=1) as log:
        while not (root/"stop").exists() and time.monotonic()-start<920:
            for _ in range(24):hashlib.sha256(buf).digest()
            f.seek(0);f.write(buf);f.flush();os.fsync(f.fileno());count+=len(buf)
            log.write(json.dumps(dict(steady_s=time.monotonic(),cpu_s=time.process_time()-cpu,bytes_written=count))+"\n")
        need((root/"stop").exists(),"E_STRESS_LOAD_WATCHDOG")
    (root/"load.bin").unlink()

def clock(root):
    import rclpy
    from rosgraph_msgs.msg import Clock
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    from rclpy.qos import qos_profile_sensor_data
    rclpy.init();node=rclpy.create_node("e_ci_stress_clock_witness")
    # Low-rate passive Linux scheduler evidence, independent of DDS callback work.
    stop_resource=threading.Event()
    resource_errors=[]
    def sample_resource():
        try:
            with (root/"resource.jsonl").open("x",buffering=1) as out:
                while not stop_resource.is_set():
                    def read(path):
                        p=Path(path)
                        return p.read_text().strip() if p.is_file() else None
                    row=dict(steady_ns=time.monotonic_ns(),affinity=sorted(os.sched_getaffinity(0)),
                             lp_num_threads=os.environ.get("LP_NUM_THREADS"),
                             cpu_pressure=read("/proc/pressure/cpu"),
                             cgroup_cpu=read("/sys/fs/cgroup/cpu.stat"),
                             cgroup_cpu_max=read("/sys/fs/cgroup/cpu.max"),
                             cpu_stat=Path("/proc/stat").read_text().splitlines()[0])
                    out.write(resource_jsonl(row))
                    stop_resource.wait(1.)
        except Exception as exc:resource_errors.append(repr(exc))
    resource=threading.Thread(target=sample_resource,name="e-ci-resource-witness")
    resource.start()
    with (root/"clock.jsonl").open("x",buffering=65536) as f, (root/"sensor_dds.jsonl").open("x",buffering=65536) as sensor:
        def cb(m):
            f.write(json.dumps(dict(steady_s=time.monotonic(),sim_ns=m.clock.sec*1000000000+m.clock.nanosec,
                                   publishers=node.count_publishers("/clock")))+"\n")
        sub=node.create_subscription(Clock,"/clock",cb,qos_profile_sensor_data)
        def receive(kind,m):
            at=time.monotonic_ns()
            h=m.header.stamp
            sensor.write(json.dumps(dict(topic=kind,steady_ns=at,sim_ns=h.sec*1000000000+h.nanosec),separators=(",",":"))+"\n")
        odom=node.create_subscription(Odometry,"/odom",lambda m:receive("odom",m),qos_profile_sensor_data)
        scan=node.create_subscription(LaserScan,"/scan",lambda m:receive("scan",m),qos_profile_sensor_data)
        start=time.monotonic()
        try:
            while not (root/"stop").exists() and time.monotonic()-start<940:rclpy.spin_once(node,timeout_sec=.1)
            need((root/"stop").exists(),"E_STRESS_CLOCK_WATCHDOG")
        finally:
            stop_resource.set();resource.join(3.)
            node.destroy_node()
            if rclpy.ok():rclpy.shutdown()
            need(not resource.is_alive() and not resource_errors,"E_STRESS_RESOURCE_WITNESS:"+str(resource_errors))

def run():
    scope()
    from smartdish_e_product_session import main
    import smartdish_e_product_final_stop as gate
    profile=os.environ["SMARTDISH_E_STRESS_PROFILE"]
    out=Path(sys.argv[sys.argv.index("--out")+1])
    root=out.parent/"stress";root.mkdir(parents=True,exist_ok=False)
    group=WorkerGroup(root);children=group.children;delays=[];gate_calls=0
    def child(kind):
        return group.start(kind,[sys.executable,__file__,"--worker",kind,str(root)])
    import smartdish_e_product_launch_shutdown as launch
    original=gate.capture_final_stop
    original_stop=launch.stop_launch
    def stop_launch(proc,launch_log,receipt,**kw):
        # No process is excluded from exact-token audit. Join auxiliary readers/load
        # BEFORE the existing launch writer audit snapshots all owned processes.
        try:group.stop("BEFORE_LAUNCH_SHUTDOWN")
        finally:result=original_stop(proc,launch_log,receipt,**kw)
        return result
    def sleep(seconds):
        begin=time.monotonic();time.sleep(seconds);end=time.monotonic()
        delays.append(dict(start_s=begin,end_s=end,requested_s=seconds))
        save(root/"delays.json",delays)
    def wrapped(phys,guard,receipt,raw,**kw):
        nonlocal gate_calls
        gate_calls+=1;need(gate_calls==1,"E_STRESS_DUPLICATE_GATE")
        if profile=="baseline":return original(phys,guard,receipt,raw,**kw)
        child("load")
        until=time.monotonic()+2.
        while time.monotonic()<until and not (root/"load.jsonl").exists():time.sleep(.01)
        need(children["load"].poll() is None,"E_STRESS_LOAD_EARLY_EXIT")
        if profile=="recover":sleep(.55)
        def delayed_guard():
            if profile=="block":sleep(.45)
            guard()
        return original(phys,delayed_guard,receipt,raw,**kw)
    child("clock");gate.capture_final_stop=wrapped;launch.stop_launch=stop_launch
    try:main()
    finally:
        gate.capture_final_stop=original;launch.stop_launch=original_stop
        joined=group.stop("FINALLY")
        save(root/"receipt.json",dict(profile=profile,source_sha=os.environ["GITHUB_SHA"],
             run_id=os.environ["GITHUB_RUN_ID"],attempt=os.environ["GITHUB_RUN_ATTEMPT"],
             gate_calls=gate_calls,children=joined["children"],worker_join=joined))
        need(not joined["forced"] and all(v==0 for v in joined["children"].values()),"E_STRESS_CHILD_EXIT")

def review(tar_path,sidecar,profile,source,run_id,attempt):
    need(profile in PROFILES,"E_STRESS_PROFILE")
    need(hashlib.sha256(Path(tar_path).read_bytes()).hexdigest()==Path(sidecar).read_text().split()[0],"E_STRESS_TAR_HASH")
    with tarfile.open(tar_path,"r:gz") as t:
        members=t.getmembers();need(all(m.isdir() or m.isfile() for m in members),"E_STRESS_TAR_TYPE")
        names=[m.name for m in members if m.isfile()]
        need(len(names)==len(set(names)) and all(n.startswith("a04_live/") and ".." not in Path(n).parts for n in names),"E_STRESS_TAR_PATH")
        def read(n):return t.extractfile("a04_live/"+n).read()
        idx={}
        for line in read("SHA256SUMS").decode().splitlines():
            h,n=line.split("  ",1);n=n.removeprefix("./");need(n not in idx,"E_STRESS_DUP_INDEX");idx[n]=h
        need(set(idx)=={n.removeprefix("a04_live/") for n in names}-{"SHA256SUMS"},"E_STRESS_INDEX_SET")
        for n,h in idx.items():need(hashlib.sha256(read(n)).hexdigest()==h,"E_STRESS_INDEX_HASH:"+n)
        def js(n):return json.loads(read(n))
        r=js("stress/receipt.json");e=js("session/evidence.json");sup=js("supervisor.json")
        g=js("session/final_post_plan_odom.json");d=g["receipt"];delay=js("stress/delays.json")
        need(r["profile"]==profile and r["source_sha"]==source==e["source_sha"]==g["source_sha"] and str(r["run_id"])==str(run_id)==str(e["run_id"])==str(g["run_id"]) and str(r["attempt"])==str(attempt),"E_STRESS_ID")
        need(r["gate_calls"]==1 and r["children"]=={"clock":0,"load":0},"E_STRESS_WORKERS")
        join=r["worker_join"];writer=e["launch_writer_shutdown"]
        need(join["boundary"]=="BEFORE_LAUNCH_SHUTDOWN" and join["children"]==r["children"] and not join["forced"] and join["started_s"]<=join["ended_s"]<=writer["started_s"] and not set(join["pids"].values()) & {x["pid"] for x in writer["initial_processes"]},"E_STRESS_WORKER_JOIN")
        resource=rows(read("stress/resource.jsonl"))
        need(len(resource)>=3 and all(x["lp_num_threads"]=="2" and x["affinity"] for x in resource)
             and all(b["steady_ns"]>a["steady_ns"] for a,b in zip(resource,resource[1:])),"E_STRESS_RESOURCE_WITNESS")
        sensor=rows(read("stress/sensor_dds.jsonl"))
        need({x["topic"] for x in sensor}=={"odom","scan"} and all(b["steady_ns"]>=a["steady_ns"] for a,b in zip(sensor,sensor[1:])),"E_STRESS_INDEPENDENT_DDS")
        need(delay and all(x["end_s"]-x["start_s"]>=x["requested_s"] for x in delay),"E_STRESS_DELAY")
        need(sup["reason"] is None and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"] and not sup["cleanup"]["forced_pids"],"E_STRESS_SUPERVISOR")
        need(len(e["lifecycle_shutdown"])==3 and all(v=="ACK" for v in e["lifecycle_shutdown"].values()),"E_STRESS_LIFECYCLE")
        need(e["quiescence"]["paused"] and e["quiescence"]["clock_quiescent"] and e["cleanup"]["exit"]==0 and not e["cleanup"]["forced"] and e["launch_writer_shutdown"]["all_writers_exited"] and e["launch_child_review"]["pass"],"E_STRESS_SHUTDOWN")
        loadrows=rows(read("stress/load.jsonl"))
        begin=delay[0]["start_s"];end=d["final"]["steady_s"]
        within=[x for x in loadrows if begin<=x["steady_s"]<=end]
        need(len(within)>=2 and within[-1]["cpu_s"]-within[0]["cpu_s"]>.1 and within[-1]["bytes_written"]-within[0]["bytes_written"]>=1048576,"E_STRESS_LOAD_NOT_OBSERVED")
        clocks=[x for x in rows(read("stress/clock.jsonl")) if begin<=x["steady_s"]<=end]
        need(len(clocks)>=3 and all(x["publishers"]==1 for x in clocks) and all(b["steady_s"]>a["steady_s"] and b["sim_ns"]>=a["sim_ns"] for a,b in zip(clocks,clocks[1:])),"E_STRESS_CLOCK")
        wall=clocks[-1]["steady_s"]-clocks[0]["steady_s"];sim=(clocks[-1]["sim_ns"]-clocks[0]["sim_ns"])/1e9
        need(wall>=.8 and sim>0 and max(b["steady_s"]-a["steady_s"] for a,b in zip(clocks,clocks[1:]))<=.4,"E_STRESS_CLOCK_COVERAGE")
        rtf=sim/wall
        need(0<rtf<=.8,"E_STRESS_LOW_RTF_NOT_OBSERVED")
        unique=[x for x in g["callbacks"] if not x["duplicate"]]
        gaps=[b["received_at"]-a["received_at"] for a,b in zip(unique,unique[1:])]
        if profile=="recover":
            need(len(delay)==1 and delay[0]["requested_s"]==.55 and "STALE_ODOM" in d["initial_reasons"] and d["outcome"]=="VERIFIED","E_STRESS_RECOVERY_NOT_OBSERVED")
            need(sup["process_exit"]==0 and e["verdict"]=="E_SINGLE_WORLD_CI_DOUBLE_L2_PASS" and len(e["moving"]["legs"])==3 and all(x["status"]=="SUCCEEDED" for x in e["moving"]["legs"]),"E_STRESS_MISSION")
        else:
            blocked=review_blocked_gate(g,sensor,delay)
            gaps=blocked["product_gaps_s"]
            need(sup["process_exit"]==1 and e["verdict"]=="FAIL" and "FINAL_STOP_NOT_PROVEN" in e["first_error"] and not e.get("motion_authorized") and e["navigate_to_pose_goals_sent"]==0 and e["stationary"]["cmd_nonzero_count"]==0,"E_STRESS_FAIL_CLOSED")
        return dict(verdict="E_ACTUAL_GAZEBO_STRESS_CASE_PASS",profile=profile,source_sha=source,run_id=str(run_id),attempt=str(attempt),files=len(idx),rtf=rtf,clock_samples=len(clocks),delay_count=len(delay),max_gate_gap_s=max(gaps,default=0),gate_outcome=d["outcome"],cpu_s=within[-1]["cpu_s"]-within[0]["cpu_s"],bytes_written=within[-1]["bytes_written"]-within[0]["bytes_written"],mission=e["verdict"],blocked_gate=blocked if profile=="block" else None)

if __name__=="__main__":
    if sys.argv[1:2]==["--worker"]:
        scope();{"load":load,"clock":clock}[sys.argv[2]](Path(sys.argv[3]))
    elif sys.argv[1:2]==["--review"]:
        print(json.dumps(review(*sys.argv[2:]),indent=2))
    else:run()
