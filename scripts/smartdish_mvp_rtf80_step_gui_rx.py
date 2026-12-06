#!/usr/bin/env python3
"""Paired GUI + receive-only bridge, 1ms vs 2ms. No product runtime or motion."""
import argparse,csv,fcntl,hashlib,json,os,pathlib,signal,statistics,subprocess,sys,time,xml.etree.ElementTree as E
import yaml
from smartdish_mvp_rtf80_step_screen import review,PRIOR,PROBE
from smartdish_mvp_i5_dart_archive_geometry import BASE,require,digest
from smartdish_mvp_i5_dart_fixture import DART,PLUGIN
from smartdish_mvp_i5_gui_stationary import bridge_config,RECEIVE
from smartdish_mvp_i5_contact_subscriber import stop
from smartdish_e_perf_probe import Collector
P02="0e335e9fbf7b7ecb164ec4056cdcf6e567fdc783"
RUN="20261205T231351Z-429"
def stats_receiver(out):
    c=Collector("restaurant",[]);c.subscribe()
    done=False
    def end(*_):
        nonlocal done
        done=True
    signal.signal(signal.SIGINT,end);signal.signal(signal.SIGTERM,end)
    (out/"stats.ready").write_text("READY")
    while not done:time.sleep(.05)
    (out/"native_stats.json").write_text(json.dumps(c.snapshot(),indent=2)+"\n")
def stats_review(arm):
    v=json.loads((arm/"native_stats.json").read_text())
    require(not v["native_stats_truncated"] and v["callback_errors"]==0,"stats integrity")
    rows=[x for x in v["native_stats"] if 8000000000<=x["sim_ns"]<=15500000000 and not x["paused"]]
    require(len(rows)>=20,"stationary native sample coverage")
    a,b=rows[0],rows[-1];ds=b["sim_ns"]-a["sim_ns"];dr=b["real_ns"]-a["real_ns"];dw=b["steady_ns"]-a["steady_ns"]
    require(ds>0 and dr>0 and dw>0,"stats time")
    return dict(samples=len(rows),sim_ns=ds,real_ns=dr,steady_ns=dw,native_rtf=ds/dr,steady_rtf=ds/dw,native_real_to_steady=dr/dw,sha256=digest(arm/"native_stats.json"))
def rx_review(arm):
    with (arm/"rx.tsv").open() as f:rows=list(csv.DictReader(f,delimiter="\t"))
    out={}
    for t in sorted(RECEIVE):
        rr=[r for r in rows if r["topic"]==t];stamps=[int(r["sim_ns"]) for r in rr if r["sim_ns"]]
        sel=[s for s in stamps if 8000000000<=s<=15500000000]
        out[t]=dict(count=len(rr),settled_stamp_count=len(sel),observed_sim_hz=(len(sel)-1)*1e9/(sel[-1]-sel[0]) if len(sel)>1 and sel[-1]>sel[0] else None,reversed=sum(b<a for a,b in zip(stamps,stamps[1:])),duplicates=sum(b==a for a,b in zip(stamps,stamps[1:])))
        if t in ("/clock","/odom","/scan"):require(len(sel)>1 and out[t]["reversed"]==0,"sensor coverage "+t)
        if t=="/odom":
            out[t]["max_abs_linear"]=max(abs(float(x["linear_x"])) for x in rr)
            out[t]["max_abs_angular"]=max(abs(float(x["angular_z"])) for x in rr)
            require(out[t]["max_abs_linear"]<.02 and out[t]["max_abs_angular"]<.05,"stationary odom")
    require(out["/smartdish/tray/image_raw"]["count"]==0,"unexpected camera")
    return dict(topics=out,sha256=digest(arm/"rx.tsv"),scope="OBSERVED_RX_NOT_PUBLISHER_COMPLETENESS")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=pathlib.Path);ap.add_argument("--pin");ap.add_argument("--stats",action="store_true");a=ap.parse_args()
    if a.stats:return stats_receiver(a.out)
    repo=pathlib.Path(__file__).resolve().parents[1]
    def git(*v):return subprocess.check_output(["git","-C",str(repo),*v],text=True,timeout=10).strip()
    require(git("rev-parse","HEAD")==a.pin and not git("status","--porcelain","--untracked-files=no"),"pin")
    require(os.getuid()!=0 and os.environ.get("WSL_DISTRO_NAME") and os.environ.get("DISPLAY") and not os.environ.get("SMARTDISH_E_OWNER_CONSENT"),"scope")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock";x,y=lock.stat(),os.fstat(9)
    require((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    old=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/i5-collision-screen-ZACLC5/result"
    require(digest(old/"independent_review.json")==PRIOR and digest(old/"probe.so")==PROBE,"prior")
    require(digest(old/"bullet/scene.sdf")=="ae4b891785b2c3db03c9a49456383b6fda8fb0a8283c7eb215c924e0c216390b","scene")
    source=pathlib.Path.home()/".local/state/smartdish-e-product"/P02/"runs"/RUN/"a04_live"
    index={n.removeprefix("./"):h for h,n in (l.split(maxsplit=1) for l in (source/"SHA256SUMS").read_text().splitlines())}
    bridge=source/"session/static/live_bridge.yaml";world=source/"session/static/world.sdf"
    for f in (bridge,world):require(digest(f)==index[f.relative_to(source).as_posix()],"P02 archive input")
    rx,removed=bridge_config(bridge)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);cfg=out/"rx_bridge.yaml";cfg.write_text(yaml.safe_dump(rx))
    env=os.environ.copy()
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE","LD_PRELOAD"):env.pop(k,None)
    env.update(GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",QT_QPA_PLATFORM="xcb")
    renderer=subprocess.check_output(["glxinfo","-B"],env=env,text=True,timeout=15);require("D3D12 (NVIDIA" in renderer and "direct rendering: Yes" in renderer,"renderer")
    (out/"renderer.log").write_text(renderer)
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    result=dict(scope="PAIRED_GUI_RX_ONLY_STATIONARY_NOT_PRODUCT",source_sha=a.pin,p02_bridge_sha256=digest(bridge),p02_world_sha256=digest(world),probe_sha256=PROBE,prior_review_sha256=PRIOR,renderer_sha256=digest(out/"renderer.log"),rx_bridge_sha256=digest(cfg),removed_command_topics=removed,arms=[],motion_authorized=False,product_acceptance=False,owner_acceptance="HOLD")
    norm=[]
    for name,dt in (("A_1ms",1000000),("B_2ms",2000000)):
        arm=out/name;arm.mkdir();root=E.parse(old/"bullet/scene.sdf").getroot();w=root.find("world")
        sensor=E.parse(world).find("./world/plugin[@name='gz::sim::systems::Sensors']");require(sensor is not None,"render sensor")
        require(w.find("plugin[@name='gz::sim::systems::Sensors']") is None,"sensor duplicate")
        w.insert(list(w).index(w.find("plugin[@name='gz::sim::systems::SceneBroadcaster']"))+1,sensor)
        w.find("physics/max_step_size").text="0.001" if dt==1000000 else "0.002"
        for q in w.findall("plugin"):
            if q.get("name")=="smartdish::A04Observer":q.find("output").text=str(arm/"ecm")
        f=arm/"scene.sdf";f.write_bytes(E.tostring(root))
        w.find("physics/max_step_size").text="NORMALIZED"
        w.find("plugin[@name='smartdish::A04Observer']/output").text="NORMALIZED"
        norm.append(hashlib.sha256(E.tostring(root)).hexdigest())
        e=env|dict(GZ_SIM_RESOURCE_PATH=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH",""),GZ_PARTITION=f"rtf80_step_gui_{os.getpid()}_{name}",ROS_DOMAIN_ID=str(100+os.getpid()%80),ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
        gui=bridge_child=sub=server=stats=None
        def start(args,log,env):
            with (arm/log).open("x") as l:return subprocess.Popen(args,env=env,stdout=l,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            sub=start([sys.executable,str(repo/"scripts/smartdish_mvp_i5_gui_stationary.py"),str(arm),"--receiver"],"rx.log",e)
            stats=start([sys.executable,__file__,str(arm),"--stats"],"stats.log",e)
            bridge_child=start(["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-p","config_file:="+str(cfg)],"bridge.log",e)
            for _ in range(100):
                if (arm/"receiver.ready").exists() and (arm/"stats.ready").exists() and "c027" in (arm/"bridge.log").read_text(errors="replace"):break
                require(all(x.poll() is None for x in (sub,stats,bridge_child)),"receiver startup")
                time.sleep(.1)
            else:raise RuntimeError("readiness timeout")
            gui=start(["gz","sim","-g","-v3"],"gui.log",e);time.sleep(1)
            require(gui.poll() is None,"GUI startup")
            pe=e|dict(LD_PRELOAD=str(old/"probe.so"),I5_DART=DART,I5_TRACE=str(arm/"trace"))
            server=start(["gz","sim","-s","-r","-v3","--iterations",str(16000000000//dt),"--physics-engine","gz-physics-dartsim-plugin",str(f)],"launch.log",pe)
            deadline=time.monotonic()+100
            while server.poll() is None:
                require(time.monotonic()<deadline and all(x.poll() is None for x in (gui,sub,stats,bridge_child)),"live process or timeout")
                time.sleep(.2)
            time.sleep(.3)
        finally:
            for x in (server,gui,bridge_child,sub,stats):stop(x)
        row=dict(arm=name,dt_ns=dt,exit_code=server.returncode,scene_sha256=digest(f),launch_sha256=digest(arm/"launch.log"))
        try:
            row.update(physics=review(arm,dt,16000000000),native=stats_review(arm),rx=rx_review(arm),status="SCREEN_REVIEW_REQUIRED")
        except Exception as exc:row.update(status="HOLD",error=str(exc))
        result["arms"].append(row);(out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    require(len(set(norm))==1,"scene mismatch");result["normalized_scene_sha256"]=norm[0]
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
if __name__=="__main__":main()
