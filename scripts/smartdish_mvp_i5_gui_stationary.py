#!/usr/bin/env python3
"""I5 archived geometry GUI + original render sensors + receive-only bridge.
No Nav2, product runtime, transfer calls, motion authority or product acceptance.
Measure per-step main thread budget with matched CPU/RAW entry deltas.
"""
import argparse,csv,fcntl,hashlib,json,os,pathlib,re,signal,statistics,subprocess,sys,time,xml.etree.ElementTree as E
import yaml
from smartdish_mvp_i5_dart_archive_geometry import BASE,PIN,RUN,ARCHIVE,KEYS,inputs,scene,require,digest
from smartdish_mvp_i5_gz_system_boundary import source as system_source,review as system_review,ROOT
from smartdish_mvp_i5_dart_fixture import DART
from smartdish_mvp_i5_contact_subscriber import stop
SCOPE="I5_GUI_RENDER_RX_BRIDGE_STATIONARY_NOT_FULL_OWNER"
LEDGER="docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
DETAIL="GUI_STATIONARY_FULL_SERVER_RESIDUAL_AND_SAFE_OPTIMIZATION_ADMISSION"
RECEIVE={"/clock","/odom","/scan","/imu","/joint_states","/tf","/smartdish/a04/contact/c000","/smartdish/a04/contact/c025","/smartdish/product/gz_pose/waffle_pi","/smartdish/product/gz_pose/smartdish_product_dish_00","/smartdish/product/gz_pose/smartdish_product_dish_01","/smartdish/product/gz_pose/smartdish_product_dish_02","/smartdish/tray/image_raw"}
def probe():
    src=system_source()
    a="U before=s.seq,w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);"
    require(src.count(a)==1,"callback boundary")
    src=src.replace(a,"U raw_entry=now(CLOCK_MONOTONIC_RAW),before=s.seq,w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);")
    src=src.replace(r"world_calls\n",r"world_calls\traw_entry_ns\tcpu_entry_ns\traw_elapsed_ns\n")
    src=src.replace(r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\n",r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\n")
    src=src.replace("(unsigned long long)(s.seq-before))<0","(unsigned long long)(s.seq-before),(unsigned long long)raw_entry,(unsigned long long)c,(unsigned long long)(now(CLOCK_MONOTONIC_RAW)-raw_entry))<0")
    return src
def restored_scene(values,loaded,arm):
    data,_=scene(values,loaded,arm);root=E.fromstring(data);w=root.find("world")
    original=E.fromstring(values[KEYS[0]]).find("world")
    sensor=[p for p in original.findall("plugin") if p.get("name")=="gz::sim::systems::Sensors"]
    require(len(sensor)==1,"render sensor contract")
    # Restore exact original plugin ordering, leave all models/sensors unchanged.
    for p in list(w.findall("plugin")):w.remove(p)
    for p in original.findall("plugin"):
        if p.get("name")=="smartdish::A04Observer":p.find("output").text=str(arm/"ecm")
        w.append(p)
    return E.tostring(root,encoding="utf-8")
def bridge_config(original):
    rows=yaml.safe_load(original.read_text());rx=[x for x in rows if x["direction"]=="GZ_TO_ROS"]
    removed=[x["ros_topic_name"] for x in rows if x["direction"]!="GZ_TO_ROS"]
    require(set(removed)=={"/cmd_vel","/smartdish/tray/trigger"} and len(rx)==44,"bridge contract")
    require(RECEIVE<={x["ros_topic_name"] for x in rx},"receiver scope")
    return rx,removed
def receiver(out):
    import rclpy
    from rosidl_runtime_py.utilities import get_message
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    from rclpy.serialization import deserialize_message
    cfg=yaml.safe_load((out.parent/"rx_bridge.yaml").read_text())
    rclpy.init();n=rclpy.create_node("i5_gui_read_only_receiver")
    f=(out/"rx.tsv").open("w",buffering=65536);f.write("topic\traw_ns\tbytes\tsim_ns\tlinear_x\tangular_z\n")
    def callback(t,typ):
        def cb(raw):
            sim=v=w=""
            if t in ("/clock","/odom","/scan"):
                m=deserialize_message(raw,typ)
                stamp=m.clock if t=="/clock" else m.header.stamp
                sim=stamp.sec*1000000000+stamp.nanosec
                if t=="/odom":v=m.twist.twist.linear.x;w=m.twist.twist.angular.z
            f.write(f"{t}\t{time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)}\t{len(raw)}\t{sim}\t{v}\t{w}\n")
        return cb
    subs=[]
    for x in cfg:
        t=x["ros_topic_name"]
        if t in RECEIVE:
            typ=get_message(x["ros_type_name"])
            subs.append(n.create_subscription(typ,t,callback(t,typ),QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT),raw=True))
    (out/"receiver.ready").write_text("READY")
    try:
        while rclpy.ok():rclpy.spin_once(n,timeout_sec=.1)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    finally:
        f.close();n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
def review_complete_prefix(arm,steps,loaded):
    r=system_review(arm,steps,loaded)
    p=next(arm.glob("trace.physics.*.tsv"))
    with p.open() as f:rows=[{k:int(v) for k,v in x.items()} for x in csv.DictReader(f,delimiter="\t")]
    require(len(rows)==steps and len({x["tid"] for x in rows})==1,"main thread coverage")
    ss=rows[steps//2:]
    pairs=list(zip(ss,ss[1:]))
    cpu=[b["cpu_entry_ns"]-a["cpu_entry_ns"] for a,b in pairs]
    wall=[b["raw_entry_ns"]-a["raw_entry_ns"] for a,b in pairs]
    require(all(x>0 for x in cpu+wall),"entry clocks")
    require(all(x>=a["cpu_ns"] for x,(a,b) in zip(cpu,pairs)),"CPU inclusion")
    r["main_cpu_us"]=statistics.mean(cpu)/1000
    r["main_raw_interval_us"]=statistics.mean(wall)/1000
    r["physics_cpu_matched_us"]=statistics.mean(a["cpu_ns"] for a,b in pairs)/1000
    r["main_outside_physics_cpu_us"]=r["main_cpu_us"]-r["physics_cpu_matched_us"]
    r["native_raw_rtf"]=1000/r["main_raw_interval_us"]
    r["cpu_gt_raw_intervals"]=sum(c>w for c,w in zip(cpu,wall))
    r["raw_trace_sha256"]=digest(p)
    with (arm/"rx.tsv").open() as f:rx=list(csv.DictReader(f,delimiter="\t"))
    counts={t:sum(x["topic"]==t for x in rx) for t in sorted(RECEIVE)}
    r["received"]=counts
    r["rx_sha256"]=digest(arm/"rx.tsv")
    for t in ("/clock","/odom","/scan","/imu","/smartdish/product/gz_pose/waffle_pi"):
        require(counts[t]>0,"missing sensor "+t)
    odom=[x for x in rx if x["topic"]=="/odom"]
    r["max_abs_odom_linear"]=max(abs(float(x["linear_x"])) for x in odom)
    r["max_abs_odom_angular"]=max(abs(float(x["angular_z"])) for x in odom)
    r["odom_stationary_observed"]=r["max_abs_odom_linear"]<.02 and r["max_abs_odom_angular"]<.05
    r["tray_camera_triggered_frames"]=counts["/smartdish/tray/image_raw"]
    require(r["tray_camera_triggered_frames"]==0,"unexpected trigger image")
    return r
def review(arm,steps,loaded):
    # The Owner policy excludes Gazebo teardown from the diagnostic gate only.
    # A complete ECM series is mandatory; never fabricate missing trace tails.
    import shutil
    from smartdish_mvp_i5_dart_archive_geometry import review_ecm
    with (arm/"ecm_ticks.tsv").open() as f:ecm=list(csv.DictReader(f,delimiter="\t"))
    require(len(ecm)==steps and all(None not in r and all(v is not None for v in r.values()) and int(r["iteration"])==i and int(r["sim_ns"])==i*1000000 for i,r in enumerate(ecm,1)),"complete ECM before teardown")
    try:review_ecm(arm,loaded,steps)
    except RuntimeError as exc:require(loaded and "tray support" in str(exc),"ECM physical fault "+str(exc))
    cut=steps-200
    require(cut>=7800,"bounded prefix")
    derived=arm/"review_prefix";derived.mkdir(exist_ok=False)
    tails={};raw_hash={}
    names=list(arm.glob("trace.*.csv"))+list(arm.glob("trace.*.tsv"))+[arm/"ecm_ticks.tsv"]
    for p in names:
        sep="," if p.suffix==".csv" else "\t"
        with p.open() as f:
            rd=csv.DictReader(f,delimiter=sep);keys=rd.fieldnames;rows=list(rd)
        require(len(rows)>=cut and all(None not in r and all(v is not None for v in r.values()) for r in rows[:cut]),"complete trace prefix "+p.name)
        field="seq" if "seq" in keys else "iteration"
        require(all(int(r[field])==i for i,r in enumerate(rows[:cut],1)),"prefix continuity "+p.name)
        with (derived/p.name).open("w") as f:
            wr=csv.DictWriter(f,keys,delimiter=sep);wr.writeheader();wr.writerows(rows[:cut])
        tails[p.name]={"raw_rows":len(rows),"used":cut,"incomplete_rows":sum(None in r or any(v is None for v in r.values()) for r in rows)}
        raw_hash[p.name]=digest(p)
    for name in ("ecm_pairs.tsv","ecm_pose_transport.tsv","rx.tsv"):
        shutil.copyfile(arm/name,derived/name);raw_hash[name]=digest(arm/name)
    r=review_complete_prefix(derived,cut,loaded)
    require(r["odom_stationary_observed"],"nonstationary odometry")
    r["raw_full_sha256"]=raw_hash;r["prefix_rows"]=cut;r["raw_trace_tails"]=tails
    r["full_ecm_rows"]=steps;r["trace_tail_policy"]="HOLD_RAW_TAIL_USE_ONLY_COMPLETE_PREFIX"
    return r
def admission(args):
    repo=pathlib.Path.home()/"samsung_AXI"
    pin=os.environ.get("I5_SOURCE_PIN","");release=os.environ.get("I5_GUI_RELEASE_PIN","")
    require(bool(re.fullmatch("[0-9a-f]{40}",pin)) and bool(re.fullmatch("[0-9a-f]{40}",release)),"admission pins")
    def git(*a):return subprocess.check_output(["git","-C",str(repo),*a],timeout=15)
    require(git("rev-parse",release+"^").decode().strip()==pin,"release parent")
    require(git("diff","--name-only",pin,release).decode().splitlines()==[LEDGER],"release diff")
    require(git("show",pin+":scripts/"+pathlib.Path(__file__).name)==pathlib.Path(__file__).read_bytes(),"source bytes")
    state=json.loads(git("show",release+":"+LEDGER))
    c=state["next"]["claim"]
    require(state["next"]["status"]=="MVP_I5_GUI_RX_DIAGNOSTIC_CLAIMED" and state["next"]["job"] is None and c["scope"]==SCOPE and c["source_sha"]==pin and c["steps"]==args.steps and c["arms"]==args.arms and c["motion_authorized"] is False and c["product_acceptance"] is False and c["owner_acceptance"]=="HOLD","ledger admission")
    require(state["owner_acceptance"]=="HOLD" and state["goal_pass"] is False,"owner HOLD")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
    a,b=lock.stat(),os.fstat(9)
    require(lock.is_file() and not lock.is_symlink() and (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino),"lock identity")
    fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return c
def main():
    ap=argparse.ArgumentParser();ap.add_argument("output",type=pathlib.Path);ap.add_argument("--steps",type=int,default=10000);ap.add_argument("--receiver",action="store_true");ap.add_argument("--arms",nargs="+",choices=["A_empty","B_loaded"],default=["A_empty","B_loaded"]);a=ap.parse_args()
    if a.receiver:return receiver(a.output)
    require(8000<=a.steps<=30000 and len(set(a.arms))==len(a.arms),"bounded arms")
    require(os.geteuid()!=0 and os.uname().nodename.lower()=="desktop-edhhfag" and bool(os.environ.get("DISPLAY")) and bool(os.environ.get("WSL_DISTRO_NAME")),"owner host")
    claim=admission(a)
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy()
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE","LD_PRELOAD"):env.pop(k,None)
    env.update(GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",QT_QPA_PLATFORM="xcb")
    renderer=subprocess.check_output(["glxinfo","-B"],env=env,text=True,timeout=15)
    require("D3D12 (NVIDIA" in renderer and "direct rendering: Yes" in renderer,"renderer")
    (out/"renderer.log").write_text(renderer)
    values,index=inputs();cpp=out/"probe.cpp";cpp.write_text(probe());lib=out/"probe.so"
    subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared","-Wformat=2","-Werror=format","-I"+ROOT+"/include/gz/sim8",str(cpp),"-ldl","-o",str(lib)],check=True)
    original=BASE/"runs"/RUN/"a04_live/session/static/live_bridge.yaml"
    idx=dict((k.removeprefix("./"),h) for h,k in (x.split(maxsplit=1) for x in (original.parents[2]/"SHA256SUMS").read_text().splitlines()))
    require(digest(original)==idx["session/static/live_bridge.yaml"],"bridge archive index")
    rx,removed=bridge_config(original);cfg=out/"rx_bridge.yaml";cfg.write_text(yaml.safe_dump(rx))
    result={"scope":SCOPE,"claim":claim,"release_sha":os.environ["I5_GUI_RELEASE_PIN"],"source_sha":os.environ["I5_SOURCE_PIN"],"original_pin":PIN,"original_run":RUN,"original_archive":ARCHIVE,"indexed_inputs":index,"bridge_sha256":digest(cfg),"original_bridge_sha256":digest(original),"excluded_command_topics":removed,"probe_sha256":digest(lib),"renderer_sha256":digest(out/"renderer.log"),"steps":a.steps,"arms":[],"motion_authorized":False,"full_owner_runtime":False,"formal_baab":"HOLD_INCOMPLETE","product_acceptance":False,"owner_acceptance":"HOLD"}
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models";norm={}
    for name in a.arms:
        loaded=name=="B_loaded";arm=out/name;arm.mkdir()
        data=restored_scene(values,loaded,arm);sdf=arm/"scene.sdf";sdf.write_bytes(data)
        root=E.fromstring(data);w=root.find("world")
        for p in w.findall("plugin"):
            if p.get("name")=="smartdish::A04Observer":p.find("output").text="NORMALIZED"
        for m in list(w.findall("model")):
            if m.get("name","").startswith("smartdish_product_dish_"):w.remove(m)
        norm[name]=hashlib.sha256(E.tostring(root)).hexdigest()
        e=env|dict(GZ_SIM_RESOURCE_PATH=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH",""),GZ_PARTITION=f"i5_gui_{os.getpid()}_{name}",ROS_DOMAIN_ID=str(100+os.getpid()%80),ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
        gui=bridge=sub=server=None
        try:
            with (arm/"rx.log").open("w") as f:sub=subprocess.Popen([sys.executable,__file__,str(arm),"--receiver"],env=e,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            with (arm/"bridge.log").open("w") as f:bridge=subprocess.Popen(["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-p","config_file:="+str(cfg)],env=e,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            for _ in range(100):
                if (arm/"receiver.ready").exists() and "c027" in (arm/"bridge.log").read_text(errors="replace"):break
                require(sub.poll() is None and bridge.poll() is None,"bridge startup");time.sleep(.1)
            else:raise RuntimeError("bridge readiness timeout")
            with (arm/"gui.log").open("w") as f:gui=subprocess.Popen(["gz","sim","-g","-v3"],env=e,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            time.sleep(1)
            require(gui.poll() is None,"GUI early exit")
            pe=e|dict(LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(arm/"trace"))
            with (arm/"server.log").open("w") as f:
                server=subprocess.Popen(["gz","sim","-s","-r","-v3","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(sdf)],env=pe,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
                deadline=time.monotonic()+100
                while server.poll() is None:
                    require(time.monotonic()<deadline,"bounded server timeout")
                    require(gui.poll() is None and bridge.poll() is None and sub.poll() is None,"live process early exit")
                    time.sleep(.2)
            (arm/"server_exit.json").write_text(json.dumps(dict(returncode=server.returncode,scope="GAZEBO_SERVER_EXIT_DIAGNOSTIC_ONLY_IF_COMPLETE_ECM"),indent=2))
            time.sleep(.5)
        finally:
            for p in (server,gui,bridge,sub):stop(p)
        # system reviewer expects launch.log; preserve actual server log bytes.
        (arm/"launch.log").write_bytes((arm/"server.log").read_bytes())
        row={"arm":name,"loaded":loaded,"exit_code":server.returncode,"scene_sha256":digest(sdf),"launch_sha256":digest(arm/"launch.log"),"gui_log_sha256":digest(arm/"gui.log"),"bridge_log_sha256":digest(arm/"bridge.log"),"gui_process_alive_during_server":True,"teardown_policy":"OWNER_20261205_GAZEBO_TEARDOWN_DIAGNOSTIC_ONLY","server_exit_sha256":digest(arm/"server_exit.json")}
        (arm/"terminal.json").write_text(json.dumps(row,indent=2))
        row.update(review(arm,a.steps,loaded));result["arms"].append(row);(out/"receipt.json").write_text(json.dumps(result,indent=2))
    require(len(set(norm.values()))==1,"normalized scene drift");result["normalized_scene_sha256"]=next(iter(norm.values()))
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
