#!/usr/bin/env python3
"""Actual loaded 2ms WSL2 GUI, paired single vs contact-only split bridge.
No command bridge, no Nav2, no product motion. Independent GZ and ROS observations.
"""
import argparse,collections,csv,fcntl,json,math,os,pathlib,signal,statistics,subprocess,sys,time,xml.etree.ElementTree as E
import yaml
from smartdish_mvp_bridge_split import partition,write_partition,CONTACTS,CORE_NODE,CONTACT_NODE,sha
from smartdish_mvp_i5_dart_archive_geometry import BASE,require
from smartdish_mvp_i5_contact_subscriber import stop
from smartdish_mvp_rtf80_step_gui_rx import stats_receiver,stats_review
SCENE="099fcab107febeae839693252c5cc33491b6e10f83f788a70489ef1140e3f966"
BRIDGE="000a6be0596a26e8b9c8d1a118a5ffe45b1286313a55f10cf8666b3caca6d4ed"
TOPICS=("/clock","/odom","/scan")
LO=4_000_000_000;HI=14_000_000_000
def capture(out,kind):
    done=False
    def end(*_):
        nonlocal done
        done=True
    signal.signal(signal.SIGINT,end);signal.signal(signal.SIGTERM,end)
    with (out/(kind+".tsv")).open("x",buffering=65536) as f:
        f.write("topic\tsim_ns\tsteady_ns\tbytes\n")
        def row(topic,stamp,size=0):
            now=time.monotonic_ns();f.write(f"{topic}\t{stamp}\t{now}\t{size}\n")
        if kind=="gz":
            from gz.transport13 import Node
            from gz.msgs10.clock_pb2 import Clock
            from gz.msgs10.odometry_pb2 import Odometry
            from gz.msgs10.laserscan_pb2 import LaserScan
            n=Node()
            def cb(topic):
                def receive(m):
                    t=m.sim if topic=="/clock" else m.header.stamp
                    row(topic,t.sec*10**9+t.nsec)
                return receive
            callbacks=[cb(t) for t in TOPICS]
            for t,typ,fn in zip(TOPICS,(Clock,Odometry,LaserScan),callbacks):n.subscribe(typ,t,fn)
            (out/"gz.ready").write_text("READY")
            while not done:time.sleep(.025)
            for t in TOPICS:n.unsubscribe(t)
        else:
            import rclpy
            from rclpy.qos import QoSProfile,ReliabilityPolicy
            from rosidl_runtime_py.utilities import get_message
            from rclpy.serialization import deserialize_message
            from smartdish_mvp_i5_dds_boundary import endpoint
            rclpy.init();n=rclpy.create_node("step2ms_bridge_"+kind)
            cfg=yaml.safe_load((out.parent/"rx_bridge.yaml").read_text());subs=[]
            if kind=="ros":
                for x in cfg:
                    t=x["ros_topic_name"]
                    if t not in TOPICS:continue
                    typ=get_message(x["ros_type_name"])
                    def cb(t,typ):
                        def receive(raw):
                            m=deserialize_message(raw,typ);st=m.clock if t=="/clock" else m.header.stamp
                            row(t,st.sec*10**9+st.nanosec,len(raw))
                        return receive
                    subs.append(n.create_subscription(typ,t,cb(t,typ),QoSProfile(depth=100,reliability=ReliabilityPolicy.RELIABLE if t=="/odom" else ReliabilityPolicy.BEST_EFFORT),raw=True))
            else:
                typ=get_message("ros_gz_interfaces/msg/Contacts")
                for t in ("/smartdish/a04/contact/c000","/smartdish/a04/contact/c025"):
                    def cb(t):
                        return lambda raw:row(t,0,len(raw))
                    subs.append(n.create_subscription(typ,t,cb(t),QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT),raw=True))
            (out/(kind+".ready")).write_text("READY")
            try:
                while not done and rclpy.ok():
                    rclpy.spin_once(n,timeout_sec=.02)
                    if kind=="ros" and not (out/"graph.json").exists() and (out/"graph.request").exists():
                        graph={x["ros_topic_name"]:[endpoint(y) for y in n.get_publishers_info_by_topic(x["ros_topic_name"])] for x in cfg}
                        if all(len(v)==1 for v in graph.values()):
                            (out/"graph.json").write_text(json.dumps(graph,indent=2)+"\n")
            except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
            finally:
                n.destroy_node()
                if rclpy.ok():rclpy.shutdown()
def percentile(x,p):
    return sorted(x)[min(len(x)-1,math.ceil(len(x)*p)-1)]
def review(arm,split):
    def read(k):
        with (arm/(k+".tsv")).open() as f:return list(csv.DictReader(f,delimiter="\t"))
    g=read("gz");r=read("ros");contacts=read("contact")
    graph=json.loads((arm/"graph.json").read_text())
    cfg=yaml.safe_load((arm.parent/"rx_bridge.yaml").read_text())
    require(set(graph)=={x["ros_topic_name"] for x in cfg},"graph topics")
    qos={}
    for x in cfg:
        t=x["ros_topic_name"];v=graph[t]
        require(len(v)==1 and v[0]["node"]==(CONTACT_NODE if split and t in CONTACTS else CORE_NODE) and v[0]["topic_type"]==x["ros_type_name"],"endpoint "+t)
        qos[t]=v[0]["qos"]
    out={}
    for t,period in zip(TOPICS,(2_000_000,20_000_000,100_000_000)):
        def subset(rows):return [(int(x["sim_ns"]),int(x["steady_ns"])) for x in rows if x["topic"]==t and LO<=int(x["sim_ns"])<=HI]
        a,b=subset(g),subset(r);require(len(a)>2 and len(b)>2,"coverage "+t)
        require(all(y[0]>x[0] for x,y in zip(a,a[1:])) and all(y[0]>x[0] for x,y in zip(b,b[1:])),"stamp order "+t)
        ga=dict(a);rb=dict(b);common=sorted(ga.keys()&rb.keys())
        require(len(common)>2,"joined "+t)
        delay=[(rb[k]-ga[k])/1e6 for k in common]
        gg=[(y[1]-x[1])/1e6 for x,y in zip(a,a[1:])]
        rg=[(y[1]-x[1])/1e6 for x,y in zip(b,b[1:])]
        expected=(HI-LO)//period+1
        out[t]=dict(gz_count=len(a),ros_count=len(b),expected_lattice_count=expected,matched=len(common),gz_only=len(ga.keys()-rb.keys()),ros_only=len(rb.keys()-ga.keys()),gz_gap_max_ms=max(gg),ros_gap_max_ms=max(rg),ros_gap_p99_ms=percentile(rg,.99),signed_observer_delay_p99_ms=percentile(delay,.99),signed_observer_delay_max_ms=max(delay),signed_observer_delay_min_ms=min(delay),stamp_delta_max_ns=max(y[0]-x[0] for x,y in zip(b,b[1:])),ros_under_300ms=max(rg)<300,observed_coverage=len(b)==expected and len(a)==expected and len(common)==expected)
    c={t:dict(count=sum(x["topic"]==t for x in contacts),bytes=sum(int(x["bytes"]) for x in contacts if x["topic"]==t)) for t in ("/smartdish/a04/contact/c000","/smartdish/a04/contact/c025")}
    require(all(x["count"]>0 for x in c.values()),"contact coverage")
    with (arm/"ecm_ticks.tsv").open() as f:ecm=list(csv.DictReader(f,delimiter="\t"))
    require(len(ecm)==8000 and all(int(x["iteration"])==i and int(x["sim_ns"])==i*2000000 and int(x["dt_ns"])==2000000 for i,x in enumerate(ecm,1)),"actual step")
    return dict(topics=out,contacts=c,native=stats_review(arm),qos=qos,raw_sha256={n:sha(arm/n) for n in ("gz.tsv","ros.tsv","contact.tsv","graph.json","ecm_ticks.tsv","native_stats.json")},scope="TWO_INDEPENDENT_OBSERVERS_NOT_EXACT_PUBLISH_LATENCY")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=pathlib.Path);ap.add_argument("--pin");ap.add_argument("--capture",choices=["gz","ros","contact","stats"]);a=ap.parse_args()
    if a.capture:return stats_receiver(a.out) if a.capture=="stats" else capture(a.out,a.capture)
    repo=pathlib.Path(__file__).resolve().parents[1]
    def git(*x):return subprocess.check_output(["git","-C",str(repo),*x],text=True,timeout=10).strip()
    require(git("rev-parse","HEAD")==a.pin and not git("status","--porcelain","--untracked-files=no"),"pin")
    require(os.getuid()!=0 and os.environ.get("WSL_DISTRO_NAME") and os.environ.get("DISPLAY") and not os.environ.get("SMARTDISH_E_OWNER_CONSENT"),"scope")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock";x,y=lock.stat(),os.fstat(9)
    require((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    home=pathlib.Path.home();scene=home/".local/state/smartdish-rtf-stage-evidence/rtf80-step-gui-vEdPZ4/result/B_2ms/scene.sdf"
    bridge=home/".local/state/smartdish-e-product/b67d5fe3726b37566d1a4faf6f637b686a412f0e/runs/20261206T132702Z-434/a04_live/session/static/live_bridge.yaml"
    require(sha(scene)==SCENE and sha(bridge)==BRIDGE,"prior archive inputs")
    rows=yaml.safe_load(bridge.read_text());partition(rows)
    rx=[x for x in rows if x["direction"]=="GZ_TO_ROS"];partition(rx,rx_only=True)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    cfg=out/"rx_bridge.yaml";cfg.write_text(yaml.safe_dump(rx,sort_keys=False))
    split_receipt=write_partition(cfg,out,rx_only=True)
    env=os.environ.copy()
    for k in ("LD_PRELOAD","LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
    env.update(GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",QT_QPA_PLATFORM="xcb")
    renderer=subprocess.check_output(["glxinfo","-B"],env=env,text=True,timeout=15);require("D3D12 (NVIDIA" in renderer,"renderer")
    (out/"renderer.log").write_text(renderer)
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    result=dict(scope="ACTUAL_2MS_LOADED_GUI_PAIRED_BRIDGE_RECEIVE_ONLY",source_sha=a.pin,scene_sha256=SCENE,original_bridge_sha256=BRIDGE,partition=split_receipt,arms=[],motion_authorized=False,product_acceptance=False)
    for idx,name in enumerate(("A_single","B_split")):
        arm=out/name;arm.mkdir();root=E.parse(scene).getroot();w=root.find("world");w.find("plugin[@name='smartdish::A04Observer']/output").text=str(arm/"ecm")
        f=arm/"scene.sdf";f.write_bytes(E.tostring(root))
        e=env|dict(GZ_SIM_RESOURCE_PATH=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH",""),GZ_PARTITION=f"step2ms_bridge_{os.getpid()}_{idx}",ROS_DOMAIN_ID=str(100+(os.getpid()+idx)%80),ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
        children=[];server=None
        def start(args,log):
            with (arm/log).open("x") as l:
                q=subprocess.Popen(args,env=e,stdout=l,stderr=subprocess.STDOUT,start_new_session=True)
            children.append(q);return q
        try:
            for k in ("gz","ros","contact","stats"):start([sys.executable,__file__,str(arm),"--capture",k],k+".log")
            bridges=[(cfg,CORE_NODE)] if idx==0 else [(out/"bridge_core.yaml",CORE_NODE),(out/"bridge_contact.yaml",CONTACT_NODE)]
            for config,node in bridges:start(["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-r","__node:="+node,"-p","config_file:="+str(config)],node+".log")
            for _ in range(150):
                if all((arm/(k+".ready")).exists() for k in ("gz","ros","contact","stats")) and all("Creating" in (arm/(node+".log")).read_text(errors="replace") for _,node in bridges):break
                require(all(q.poll() is None for q in children),"startup process")
                time.sleep(.1)
            else:raise RuntimeError("readiness")
            (arm/"graph.request").touch()
            for _ in range(150):
                if (arm/"graph.json").exists():break
                require(all(q.poll() is None for q in children),"graph process");time.sleep(.1)
            else:raise RuntimeError("endpoint graph")
            gui=start(["gz","sim","-g","-v3"],"gui.log");time.sleep(1)
            server=start(["gz","sim","-s","-r","-v3","--iterations","8000","--physics-engine","gz-physics-dartsim-plugin",str(f)],"server.log")
            until=time.monotonic()+75
            while server.poll() is None:
                require(time.monotonic()<until and all(q.poll() is None for q in children if q is not server),"live process");time.sleep(.2)
            time.sleep(.3)
        finally:
            for q in reversed(children):stop(q)
        row=dict(arm=name,server_exit=server.returncode,scene_sha256=sha(f),process_exits=[q.returncode for q in children])
        try:row.update(review=review(arm,idx==1),status="SCREEN_REVIEW_REQUIRED")
        except Exception as exc:row.update(status="HOLD",error=repr(exc))
        result["arms"].append(row);(out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    if all(x["status"]=="SCREEN_REVIEW_REQUIRED" for x in result["arms"]):
        aa,bb=[x["review"] for x in result["arms"]]
        require(aa["qos"]==bb["qos"],"QoS parity")
        result["qos_parity"]=True
        result["delta_native_pp"]=100*(bb["native"]["native_rtf"]-aa["native"]["native_rtf"])
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="arms"}))
    for row in result["arms"]:
        v=row.get("review",{});print(json.dumps({k:v2 for k,v2 in row.items() if k!="review"}|{k:v[k] for k in ("topics","contacts","native") if k in v}))
if __name__=="__main__":main()
