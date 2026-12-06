#!/usr/bin/env python3
"""Actual 2ms ROS IMU header cadence, archived geometry, no motion or product runtime."""
import argparse,collections,csv,fcntl,hashlib,json,os,pathlib,signal,statistics,subprocess,sys,time,xml.etree.ElementTree as E
import yaml
from smartdish_mvp_i5_dart_archive_geometry import BASE,require,digest
from smartdish_mvp_i5_contact_subscriber import stop
from smartdish_mvp_step2ms_contract import STEP
SCENE="553058e6aadf148f488e2331e87ea8f5ed5ac005baa9a4fbc9a499e593092fea"
BRIDGE="000a6be0596a26e8b9c8d1a118a5ffe45b1286313a55f10cf8666b3caca6d4ed"
def receiver(out):
    import rclpy
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    from sensor_msgs.msg import Imu
    from rosgraph_msgs.msg import Clock
    rclpy.init();n=rclpy.create_node("step2ms_imu_cadence_only")
    f=(out/"stamps.tsv").open("x",buffering=65536);f.write("topic\tstamp_ns\tsteady_ns\n")
    def cb(topic,stamp):
        f.write(f"{topic}\t{stamp.sec*1000000000+stamp.nanosec}\t{time.monotonic_ns()}\n")
    qos=QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT)
    subs=[n.create_subscription(Imu,"/imu",lambda m:cb("imu",m.header.stamp),qos),n.create_subscription(Clock,"/clock",lambda m:cb("clock",m.clock),qos)]
    (out/"receiver.ready").write_text("READY")
    try:
        while rclpy.ok():rclpy.spin_once(n,timeout_sec=.1)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    finally:
        f.close();n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
def review(out):
    with (out/"stamps.tsv").open() as f:rows=list(csv.DictReader(f,delimiter="\t"))
    result={}
    for name,nominal in (("imu",200),("clock",500)):
        v=[int(x["stamp_ns"]) for x in rows if x["topic"]==name and 2_000_000_000<=int(x["stamp_ns"])<=10_000_000_000]
        require(len(v)>2 and v[0]<=2_006_000_000 and v[-1]>=9_994_000_000,"coverage "+name)
        delta=[b-a for a,b in zip(v,v[1:])];freq=(len(v)-1)*1e9/(v[-1]-v[0])
        result[name]=dict(count=len(v),first_ns=v[0],last_ns=v[-1],observed_hz=freq,interval_histogram_ns=dict(collections.Counter(delta)),min_interval_ns=min(delta),max_interval_ns=max(delta),monotonic=all(x>0 for x in delta),cadence_pass=all(x==STEP for x in delta) and abs(freq-nominal)<.01 if name=="clock" else all(4_000_000<=x<=6_000_000 for x in delta) and abs(freq-nominal)<=2)
    return dict(topics=result,stamps_sha256=digest(out/"stamps.tsv"),scope="SUBSCRIBER_TIMESTAMP_CADENCE_NOT_DDS_PUBLISHER_COMPLETENESS",pass_gate=all(x["monotonic"] and x["cadence_pass"] for x in result.values()))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=pathlib.Path);ap.add_argument("--pin");ap.add_argument("--receiver",action="store_true");a=ap.parse_args()
    if a.receiver:return receiver(a.out)
    repo=pathlib.Path(__file__).resolve().parents[1]
    def git(*v):return subprocess.check_output(["git","-C",str(repo),*v],text=True,timeout=10).strip()
    require(git("rev-parse","HEAD")==a.pin and not git("status","--porcelain","--untracked-files=no"),"pin")
    require(os.getuid()!=0 and os.environ.get("WSL_DISTRO_NAME") and not os.environ.get("SMARTDISH_E_OWNER_CONSENT"),"scope")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock";x,y=lock.stat(),os.fstat(9)
    require((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    home=pathlib.Path.home();prior=home/".local/state/smartdish-rtf-stage-evidence/rtf80-step-EqqlPn/result/step2ms/scene.sdf"
    bridge=home/".local/state/smartdish-e-product/0e335e9fbf7b7ecb164ec4056cdcf6e567fdc783/runs/20261205T231351Z-429/a04_live/session/static/live_bridge.yaml"
    require(digest(prior)==SCENE and digest(bridge)==BRIDGE,"prior inputs")
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    root=E.parse(prior).getroot();w=root.find("world")
    require(w.findtext("physics/max_step_size")=="0.002" and w.findtext("physics/dart/collision_detector")=="bullet","step")
    w.find("plugin[@name='smartdish::A04Observer']/output").text=str(out/"ecm")
    f=out/"scene.sdf";f.write_bytes(E.tostring(root))
    cfg=out/"bridge.yaml";rows=[v for v in yaml.safe_load(bridge.read_text()) if v["ros_topic_name"] in ("/imu","/clock")]
    require(len(rows)==2 and all(v["direction"]=="GZ_TO_ROS" for v in rows),"receive only");cfg.write_text(yaml.safe_dump(rows))
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    env=dict(os.environ,GZ_RESOURCE_PATH=str(models),GZ_SIM_RESOURCE_PATH=str(models)+":"+os.environ.get("GZ_SIM_RESOURCE_PATH",""),GZ_PARTITION=f"step2ms_imu_{os.getpid()}",ROS_DOMAIN_ID=str(100+os.getpid()%80),ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
    def start(args,log):
        with (out/log).open("x") as l:return subprocess.Popen(args,env=env,stdout=l,stderr=subprocess.STDOUT,start_new_session=True)
    sub=br=server=None
    try:
        sub=start([sys.executable,__file__,str(out),"--receiver"],"rx.log")
        br=start(["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-p","config_file:="+str(cfg)],"bridge.log")
        for _ in range(100):
            if (out/"receiver.ready").exists() and "/imu" in (out/"bridge.log").read_text(errors="replace"):break
            require(sub.poll() is None and br.poll() is None,"startup");time.sleep(.1)
        else:raise RuntimeError("ready")
        server=start(["gz","sim","-s","-r","--iterations","6000","--physics-engine","gz-physics-dartsim-plugin",str(f)],"server.log")
        limit=time.monotonic()+60
        while server.poll() is None:
            require(time.monotonic()<limit and sub.poll() is None and br.poll() is None,"execution");time.sleep(.1)
        time.sleep(.25)
    finally:
        for q in (server,br,sub):stop(q)
    result=dict(scope="2MS_IMU_CLOCK_ACTUAL_OWNER_NO_PRODUCT_MOTION",source_sha=a.pin,step_ns=STEP,motion_authorized=False,product_acceptance=False,scene_sha256=digest(f),bridge_sha256=digest(cfg),original_scene_sha256=SCENE,original_bridge_sha256=BRIDGE,exit_code=server.returncode)
    try:
        with (out/"ecm_ticks.tsv").open() as f:ecm=list(csv.DictReader(f,delimiter="\t"))
        require(len(ecm)==6000 and all(int(x["iteration"])==i and int(x["dt_ns"])==STEP and int(x["sim_ns"])==i*STEP for i,x in enumerate(ecm,1)),"actual step")
        result["ecm_sha256"]=digest(out/"ecm_ticks.tsv");result["cadence"]=review(out)
        result["status"]="PASS_IMU_CADENCE_SCOPE_ONLY" if result["cadence"]["pass_gate"] else "HOLD_IMU_CADENCE"
    except Exception as exc:result.update(status="HOLD_INCOMPLETE",error=str(exc))
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
if __name__=="__main__":main()
