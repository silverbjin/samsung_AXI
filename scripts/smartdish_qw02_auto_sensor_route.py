#!/usr/bin/env python3
"""QW02 finite decision-driven no-goal diagnostics, not a product configuration."""
import json,os,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
from smartdish_qw02_shutdown_discriminator import sha,call,finish,audit
PIN="9962ca105c3ddb2310d91b2ffc688b0aee8e9869"
RUN="20261202T055219Z-34639"
ROOT=Path.home()/".local/state/smartdish-e-product"/PIN/"runs"/RUN/"a04_live"
PRIOR=Path.home()/".local/state/smartdish-rtf-stage-evidence/qw02-robot-overlay-20261202T063004Z/results.json"
PRIOR_SHA="8cc4dc5b3b197b3f8afb7b083678bc6b56c8733298dc84ad61bbbd750f3f9d9c"
CAM=("camera","smartdish_tray_rgb")
LIDAR=("hls_lfcd_lds",)
FACTORS={"CAMERAS_OFF":CAM,"CAMERA_ONLY_OFF":(CAM[0],),"TRAY_RGB_ONLY_OFF":(CAM[1],),"RENDER_SENSORS_OFF":CAM+LIDAR,"LIDAR_ONLY_OFF":LIDAR}
def route(history):
    """At most four distinct arms; no blind retries; admission errors hold."""
    if not history:return "CAMERAS_OFF"
    last=history[-1]
    if not last["admitted"]:return "HOLD_ADMISSION"
    by={r["arm"]:r for r in history}
    if "CAMERAS_OFF" not in by:return "HOLD_ROUTE"
    if by["CAMERAS_OFF"]["clean"]:
        if "CAMERA_ONLY_OFF" not in by:return "CAMERA_ONLY_OFF"
        if "TRAY_RGB_ONLY_OFF" not in by:return "TRAY_RGB_ONLY_OFF"
        return "REVIEW_CAMERA_CONTRAST"
    if "RENDER_SENSORS_OFF" not in by:return "RENDER_SENSORS_OFF"
    if by["RENDER_SENSORS_OFF"]["clean"]:
        if "LIDAR_ONLY_OFF" not in by:return "LIDAR_ONLY_OFF"
        return "REVIEW_RENDER_CONTRAST"
    return "REVIEW_NON_RENDER_CRASH"
def idle():
    return not any("gz sim" in l or "gz-sim-server" in l or "gz-sim-gui" in l for l in subprocess.check_output(["ps","-eo","comm,args"],text=True).splitlines())
def arm_run(arm,d,st):
    d.mkdir();assert idle(),"OTHER_SIM_PRESENT"
    w=ET.parse(st/"world.sdf");o=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"]
    assert len(o)==1 and sha(Path(o[0].get("filename")))=="c46f4a20d9bd0ff4a0124e41b94d091bac6f6764d851266c947a5412eb3ddbef"
    o[0].find("output").text=str(d/"ecm");o[0].find("pose_transport_diagnostics").text="false"
    world=d/"world.sdf";w.write(world,encoding="utf-8",xml_declaration=True)
    rob=ET.parse(st/"transfer_robot.sdf");removed=[]
    for parent in rob.getroot().iter():
        for child in list(parent):
            if child.tag=="sensor" and child.get("name") in FACTORS[arm]:
                removed.append(child.get("name"));parent.remove(child)
    assert sorted(removed)==sorted(FACTORS[arm])
    robot=d/"robot.sdf";rob.write(robot,encoding="utf-8",xml_declaration=True)
    env=os.environ.copy();env.update(GZ_PARTITION="qw02_auto_"+str(os.getpid())+"_"+arm,GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",ROS_DOMAIN_ID="179",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
    rc,share=call(["ros2","pkg","prefix","--share","turtlebot3_gazebo"],env)
    (d/"resource_lookup.txt").write_text(share)
    if rc or not Path(share.strip()).is_dir():raise RuntimeError("PINNED_OVERLAY")
    env["GZ_SIM_RESOURCE_PATH"]=str(Path(share.strip())/"models")+":"+env.get("GZ_SIM_RESOURCE_PATH","")
    r=dict(arm=arm,removed=removed,source_sha=PIN,original_run=RUN,world_sha=sha(world),robot_sha=sha(robot),goal_count=0,motion_bridge=False,product_acceptance=False,admitted=False)
    p=None
    with (d/"server.log").open("w") as log:
        try:
            p=subprocess.Popen(["gz","sim","-r","-s","-v2",str(world),"--force-version","8"],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            for _ in range(20):
                rc,services=call(["gz","service","-l"],env,3)
                if "/world/restaurant/create" in services.splitlines() and "/server_control" in services.splitlines():break
                if p.poll() is not None:raise RuntimeError("EARLY_EXIT")
                time.sleep(.5)
            else:raise RuntimeError("SERVICES_NOT_READY")
            rc,v=call(["ros2","run","ros_gz_sim","create","-world","restaurant","-name","waffle_pi","-file",str(robot),"-x","-2.60","-y","-2.20","-z","0.02","-Y","0"],env,20)
            (d/"spawn.log").write_text(v)
            if rc:raise RuntimeError("SPAWN")
            time.sleep(8)
            rc,info=call(["gz","service","-i","-s","/server_control"],env);(d/"service_info.txt").write_text(info)
            if rc or "gz.msgs.ServerControl" not in info or "gz.msgs.Boolean" not in info:raise RuntimeError("STOP_TYPE")
            rc,reply=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env)
            r.update(service_rc=rc,service_reply=reply)
            if rc or "data: true" not in reply:raise RuntimeError("STOP_ACK")
            p.wait(timeout=12)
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
    r["log_sha256"]=sha(d/"server.log")
    r["admitted"]=not r.get("error") and r["robot_rows"]>100 and idle() and not r.get("cleanup_escalated",True) and r["ecm"]["gaps"]==0
    r["clean"]=r["admitted"] and r["server_rc"]==0 and r["ecm"]["bad"]==0 and not any(x in (d/"server.log").read_text(errors="replace").lower() for x in ("segmentation fault","core dumped","aborted"))
    return r
def main():
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("WSL_DISTRO_NAME"):raise SystemExit("HOST_SCOPE")
    assert sha(PRIOR)==PRIOR_SHA
    prior=json.loads(PRIOR.read_text())
    assert len(prior)==2 and all(r["server_rc"]==-11 and r["robot_rows"]>100 for r in prior)
    st=ROOT/"session/static";assert sha(st/"world.sdf")=="ef0618a212275bba8786205825e9beeee83a09ad8392d26f36bd26a1c71a0f7c" and sha(st/"transfer_robot.sdf")=="450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482"
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);history=[]
    def save(next_step):
        data=dict(schema=1,source_sha=PIN,original_run=RUN,prior_sha256=PRIOR_SHA,history=history,next=next_step,goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE",product_acceptance=False)
        p=out/"state.tmp";p.write_text(json.dumps(data,indent=2)+"\n");p.replace(out/"state.json")
    while True:
        next_step=route(history);save(next_step)
        if next_step not in FACTORS:break
        assert len(history)<4 and next_step not in [r["arm"] for r in history]
        print("AUTO_DISPATCH",next_step,flush=True)
        try:r=arm_run(next_step,out/next_step,st)
        except Exception as e:r=dict(arm=next_step,admitted=False,clean=False,error=repr(e))
        history.append(r);save(route(history));print("AUTO_JOIN",json.dumps(r),flush=True)
    print("AUTO_TERMINAL",next_step,str(out),sha(out/"state.json"),flush=True)
if __name__=="__main__":main()
