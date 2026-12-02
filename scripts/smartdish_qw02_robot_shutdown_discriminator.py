#!/usr/bin/env python3
"""QW02 diagnostic only: actual robot + server, observer transport on/off."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
from smartdish_qw02_shutdown_discriminator import sha,call,finish,audit
PIN="9962ca105c3ddb2310d91b2ffc688b0aee8e9869"
RUN="20261202T055219Z-34639"
ROOT=Path.home()/".local/state/smartdish-e-product"/PIN/"runs"/RUN/"a04_live"
def main():
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("WSL_DISTRO_NAME"):raise SystemExit("HOST_SCOPE")
    if any("gz sim" in l or "gz-sim-server" in l or "gz-sim-gui" in l for l in subprocess.check_output(["ps","-eo","comm,args"],text=True).splitlines()):raise SystemExit("OTHER_SIM_PRESENT")
    st=ROOT/"session/static";world=st/"world.sdf";robot=st/"transfer_robot.sdf"
    assert sha(world)=="ef0618a212275bba8786205825e9beeee83a09ad8392d26f36bd26a1c71a0f7c"
    assert sha(robot)=="450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482"
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);results=[]
    for arm in ("POSE_TRANSPORT_ON","POSE_TRANSPORT_OFF"):
        d=out/arm;d.mkdir();w=ET.parse(world);o=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"]
        assert len(o)==1 and sha(Path(o[0].get("filename")))=="c46f4a20d9bd0ff4a0124e41b94d091bac6f6764d851266c947a5412eb3ddbef"
        o[0].find("output").text=str(d/"ecm")
        assert o[0].find("pose_transport_diagnostics").text=="true"
        if arm.endswith("OFF"):o[0].find("pose_transport_diagnostics").text="false"
        f=d/"world.sdf";w.write(f,encoding="utf-8",xml_declaration=True)
        env=os.environ.copy();env.update(GZ_PARTITION="qw02_robot_"+str(os.getpid())+"_"+arm,GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",ROS_DOMAIN_ID="179",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
        for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
        rc,share=call(["ros2","pkg","prefix","--share","turtlebot3_gazebo"],env)
        (d/"resource_lookup.txt").write_text(share)
        if rc or not Path(share.strip()).is_dir():raise RuntimeError("PINNED_TURTLEBOT3_INSTALL_NOT_SOURCED")
        env["GZ_SIM_RESOURCE_PATH"]=str(Path(share.strip())/"models")+":"+env.get("GZ_SIM_RESOURCE_PATH","")
        r=dict(arm=arm,source_sha=PIN,original_run=RUN,world_sha=sha(f),robot_sha=sha(robot),goal_count=0,motion_bridge=False,product_acceptance=False)
        p=None
        with (d/"server.log").open("w") as log:
            try:
                p=subprocess.Popen(["gz","sim","-r","-s","-v2",str(f),"--force-version","8"],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                for _ in range(20):
                    rc,services=call(["gz","service","-l"],env,3)
                    if "/world/restaurant/create" in services.splitlines() and "/server_control" in services.splitlines():break
                    if p.poll() is not None:raise RuntimeError("EARLY_SERVER_EXIT")
                    time.sleep(.5)
                else:raise RuntimeError("SERVICES_NOT_READY")
                rc,v=call(["ros2","run","ros_gz_sim","create","-world","restaurant","-name","waffle_pi","-file",str(robot),"-x","-2.60","-y","-2.20","-z","0.02","-Y","0"],env,20)
                (d/"spawn.log").write_text(v)
                if rc:raise RuntimeError("SPAWN_FAILED")
                time.sleep(8)
                rc,info=call(["gz","service","-i","-s","/server_control"],env)
                (d/"service_info.txt").write_text(info)
                if rc or "gz.msgs.ServerControl" not in info or "gz.msgs.Boolean" not in info:raise RuntimeError("STOP_TYPE")
                rc,reply=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env)
                r.update(service_rc=rc,service_reply=reply)
                if rc or "data: true" not in reply:raise RuntimeError("STOP_ACK")
                p.wait(timeout=12)
            except Exception as e:r["error"]=repr(e)
            finally:
                if p is not None:r["server_rc"],r["cleanup_escalated"]=finish(p)
        logtext=(d/"server.log").read_text(errors="replace")
        r.update(crash=any(x in logtext.lower() for x in ("segmentation fault","core dumped","aborted")),ecm=audit(d/"ecm_ticks.tsv"))
        robot_rows=0;transport_rows=0
        ticks=d/"ecm_ticks.tsv"
        if ticks.exists():
            with ticks.open() as z:
                next(z,None)
                for l in z:
                    a=l.rstrip("\n").split("\t")
                    if len(a)==38 and a[6]!="0":robot_rows+=1
        pose=d/"ecm_pose_transport.tsv"
        if pose.exists():
            with pose.open() as z:transport_rows=max(0,sum(1 for _ in z)-1)
        r.update(robot_rows=robot_rows,pose_transport_rows=transport_rows)
        r["diagnostic_clean"]=not r.get("error") and r.get("server_rc")==0 and not r["crash"] and not r["cleanup_escalated"] and robot_rows>100 and not r["ecm"]["bad"] and not r["ecm"]["gaps"] and (transport_rows>0 if arm.endswith("ON") else not pose.exists())
        results.append(r);(out/"results.json").write_text(json.dumps(results,indent=2)+"\n");print(json.dumps(r),flush=True)
        if any("gz sim" in l or "gz-sim-server" in l or "gz-sim-gui" in l for l in subprocess.check_output(["ps","-eo","comm,args"],text=True).splitlines()):raise SystemExit("RESIDUAL_SIM_STOP")
    print("QW02_ROBOT_ONLY_DIAGNOSTIC",out,flush=True)
if __name__=="__main__":main()
