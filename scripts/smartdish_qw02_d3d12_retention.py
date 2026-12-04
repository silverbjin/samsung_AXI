#!/usr/bin/env python3
"""No-goal qualification of server-only libd3d12core retention, not a product fix."""
import base64,json,os,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
from smartdish_qw02_shutdown_discriminator import sha,call,finish,audit
from smartdish_qw02_auto_sensor_route import idle,PIN,RUN,ROOT
CORE=Path("/usr/lib/wsl/lib/libd3d12core.so")
CORE_SHA="a4104a2022932d8e6c714f103ebd89db1c5bdbf36fe92151c88d3d93d4e3894d"
GDB=Path.home()/".local/state/smartdish-rtf-stage-evidence/qw02-render-gdb-20261202T064240Z/result.json"
TOPICS={"/scan":"scan","/camera/image_raw":"image","/smartdish/tray/image_raw":"image"}
def sample(topic,kind,env,d):
    rc,v=call(["gz","topic","-e","-t",topic,"-n","1","--json-output"],env,10)
    f=d/(topic.strip("/").replace("/","_")+".json");f.write_text(v)
    if rc:raise RuntimeError("SAMPLE_EXIT_"+topic)
    x=json.loads(v)
    if kind=="image":
        assert x.get("width")==640 and x.get("height")==480,topic
        data=base64.b64decode(x["data"],validate=True);assert len(data)==921600,topic
        summary=dict(width=x["width"],height=x["height"],bytes=len(data))
    else:
        assert len(x["ranges"])==360,topic
        summary=dict(ranges=len(x["ranges"]))
    return dict(topic=topic,sha256=sha(f),**summary)
def arm(d,st):
    d.mkdir();assert idle(),"OTHER_SIM"
    w=ET.parse(st/"world.sdf");o=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"]
    assert len(o)==1 and sha(Path(o[0].get("filename")))=="c46f4a20d9bd0ff4a0124e41b94d091bac6f6764d851266c947a5412eb3ddbef"
    o[0].find("output").text=str(d/"ecm");o[0].find("pose_transport_diagnostics").text="false"
    world=d/"world.sdf";w.write(world,encoding="utf-8",xml_declaration=True)
    robot=st/"transfer_robot.sdf"
    env=os.environ.copy();assert not env.get("LD_PRELOAD"),"AMBIENT_PRELOAD"
    env.update(GZ_PARTITION="qw02_core_"+str(os.getpid())+"_"+d.name,GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",ROS_DOMAIN_ID="179",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
    rc,share=call(["ros2","pkg","prefix","--share","turtlebot3_gazebo"],env);assert rc==0 and Path(share.strip()).is_dir()
    env["GZ_SIM_RESOURCE_PATH"]=str(Path(share.strip())/"models")+":"+env.get("GZ_SIM_RESOURCE_PATH","")
    server_env=dict(env,LD_PRELOAD=str(CORE))
    r=dict(arm=d.name,source_sha=PIN,original_run=RUN,world_sha=sha(world),robot_sha=sha(robot),core_sha256=CORE_SHA,server_only_preload=True,goal_count=0,motion_bridge=False,product_acceptance=False,all_sensors_retained=True,samples=[])
    p=None
    with (d/"server.log").open("w") as log:
        try:
            p=subprocess.Popen(["gz","sim","-r","-s","-v2",str(world),"--force-version","8"],env=server_env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            for _ in range(20):
                rc,services=call(["gz","service","-l"],env,3)
                if "/world/restaurant/create" in services.splitlines() and "/server_control" in services.splitlines():break
                if p.poll() is not None:raise RuntimeError("EARLY_SERVER_EXIT")
                time.sleep(.5)
            else:raise RuntimeError("SERVICES_NOT_READY")
            rc,v=call(["ros2","run","ros_gz_sim","create","-world","restaurant","-name","waffle_pi","-file",str(robot),"-x","-2.60","-y","-2.20","-z","0.02","-Y","0"],env,20)
            (d/"spawn.log").write_text(v)
            if rc:raise RuntimeError("SPAWN")
            for _ in range(12):
                rc,v=call(["gz","topic","-l"],env,3)
                if rc==0 and set(TOPICS)<=set(v.splitlines()):break
                time.sleep(.5)
            else:raise RuntimeError("REQUIRED_TOPICS_NOT_READY")
            (d/"topics.txt").write_text(v)
            for topic,kind in TOPICS.items():r["samples"].append(sample(topic,kind,env,d))
            maps=Path("/proc")/str(p.pid)/"maps";v=maps.read_text();(d/"server.maps").write_text(v)
            r["d3d12_mapped"]=str(CORE) in v and "libd3d12.so" in v and "libgallium" in v
            if not r["d3d12_mapped"]:raise RuntimeError("D3D12_MAP_UNPROVEN")
            time.sleep(3)
            rc,info=call(["gz","service","-i","-s","/server_control"],env);(d/"service_info.txt").write_text(info)
            if rc or "gz.msgs.ServerControl" not in info or "gz.msgs.Boolean" not in info:raise RuntimeError("STOP_TYPE")
            rc,reply=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env);r.update(service_rc=rc,service_reply=reply)
            if rc or "data: true" not in reply:raise RuntimeError("STOP_ACK")
            p.wait(timeout=15)
        except Exception as e:r["error"]=repr(e)
        finally:
            if p is not None:r["server_rc"],r["cleanup_escalated"]=finish(p)
    r["ecm"]=audit(d/"ecm_ticks.tsv");r["robot_rows"]=0
    ticks=d/"ecm_ticks.tsv"
    if ticks.exists():
        with ticks.open() as f:
            next(f,None)
            for l in f:
                a=l.rstrip("\n").split("\t")
                if len(a)==38 and a[6]!="0":r["robot_rows"]+=1
        r["ecm_sha256"]=sha(ticks)
    log=(d/"server.log").read_text(errors="replace");r["log_sha256"]=sha(d/"server.log")
    r["clean"]=not r.get("error") and r.get("server_rc")==0 and not r.get("cleanup_escalated") and r["robot_rows"]>100 and len(r["samples"])==3 and r.get("d3d12_mapped") and r["ecm"]["bad"]==0 and r["ecm"]["gaps"]==0 and idle() and not any(x in log.lower() for x in ("segmentation fault","core dumped","aborted"))
    return r
def main():
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("WSL_DISTRO_NAME"):raise SystemExit("HOST_SCOPE")
    assert sha(CORE)==CORE_SHA and sha(GDB)=="cac59b55208e1ae79ec61b583eefcefbf083b36639f31dba73a0d585f4eef57c"
    st=ROOT/"session/static";assert sha(st/"world.sdf")=="ef0618a212275bba8786205825e9beeee83a09ad8392d26f36bd26a1c71a0f7c" and sha(st/"transfer_robot.sdf")=="450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482"
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);rows=[]
    for name in ("RETAIN_A","RETAIN_B"):
        print("AUTO_DISPATCH",name,flush=True)
        try:r=arm(out/name,st)
        except Exception as e:r=dict(arm=name,clean=False,error=repr(e))
        rows.append(r);(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n");print("AUTO_JOIN",json.dumps(r),flush=True)
        if not r["clean"]:break
    decision="HEADLESS_SENSOR_PRESERVING_CANDIDATE" if len(rows)==2 and all(r["clean"] for r in rows) else "HOLD_CANDIDATE"
    print("AUTO_TERMINAL",decision,out,sha(out/"results.json"),flush=True)
if __name__=="__main__":main()
