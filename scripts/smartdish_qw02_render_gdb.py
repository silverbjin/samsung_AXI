#!/usr/bin/env python3
"""GDB evidence only: all original robot sensors retained, no motion/GUI."""
import json,os,shutil,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
from smartdish_qw02_shutdown_discriminator import sha,call,finish,audit
from smartdish_qw02_auto_sensor_route import idle,PIN,RUN,ROOT
PRIOR=Path.home()/".local/state/smartdish-rtf-stage-evidence/qw02-auto-sensor-20261202T063710Z/state.json"
def main():
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("WSL_DISTRO_NAME"):raise SystemExit("HOST_SCOPE")
    assert idle() and sha(PRIOR)=="9aa6c2e369d9dcb4674de810aadaf5c8b82419cb2a84e400e0d297e788bee4a0"
    st=ROOT/"session/static";original=st/"world.sdf";robot=st/"transfer_robot.sdf"
    assert sha(original)=="ef0618a212275bba8786205825e9beeee83a09ad8392d26f36bd26a1c71a0f7c"
    assert sha(robot)=="450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482"
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    w=ET.parse(original);o=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"];assert len(o)==1 and sha(Path(o[0].get("filename")))=="c46f4a20d9bd0ff4a0124e41b94d091bac6f6764d851266c947a5412eb3ddbef"
    o[0].find("output").text=str(out/"ecm");o[0].find("pose_transport_diagnostics").text="false"
    world=out/"world.sdf";w.write(world,encoding="utf-8",xml_declaration=True)
    env=os.environ.copy();env.update(GZ_PARTITION="qw02_gdb_"+str(os.getpid()),GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",ROS_DOMAIN_ID="179",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",DEBUGINFOD_URLS="")
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
    rc,share=call(["ros2","pkg","prefix","--share","turtlebot3_gazebo"],env)
    if rc or not Path(share.strip()).is_dir():raise RuntimeError("PINNED_OVERLAY")
    env["GZ_SIM_RESOURCE_PATH"]=str(Path(share.strip())/"models")+":"+env.get("GZ_SIM_RESOURCE_PATH","")
    gz=shutil.which("gz");ruby=shutil.which("ruby");gdb=shutil.which("gdb");assert all((gz,ruby,gdb))
    args=[gdb,"-q","-nx","-batch","-ex","set confirm off","-ex","set pagination off","-ex","set debuginfod enabled off","-ex","set disable-randomization off","-ex","handle SIGPIPE nostop noprint pass","-ex","run","-ex","echo QW02_BACKTRACE_BEGIN\\n","-ex","bt 48","-ex","info threads","-ex","thread apply all bt 6","-ex","echo QW02_BACKTRACE_END\\n","--args",ruby,gz,"sim","-r","-s","-v2",str(world),"--force-version","8"]
    r=dict(source_sha=PIN,original_run=RUN,world_sha=sha(world),robot_sha=sha(robot),all_robot_sensors_retained=True,goal_count=0,motion_bridge=False,product_acceptance=False,goal_pass=False,owner_acceptance="HOLD")
    p=None;logpath=out/"gdb.log"
    with logpath.open("w") as log:
        try:
            p=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            for _ in range(30):
                rc,services=call(["gz","service","-l"],env,3)
                if "/world/restaurant/create" in services.splitlines() and "/server_control" in services.splitlines():break
                if p.poll() is not None:raise RuntimeError("GDB_EARLY_EXIT")
                time.sleep(.5)
            else:raise RuntimeError("SERVICES_NOT_READY")
            rc,v=call(["ros2","run","ros_gz_sim","create","-world","restaurant","-name","waffle_pi","-file",str(robot),"-x","-2.60","-y","-2.20","-z","0.02","-Y","0"],env,20)
            (out/"spawn.log").write_text(v)
            if rc:raise RuntimeError("SPAWN")
            time.sleep(8)
            rc,info=call(["gz","service","-i","-s","/server_control"],env);(out/"service_info.txt").write_text(info)
            if rc or "gz.msgs.ServerControl" not in info or "gz.msgs.Boolean" not in info:raise RuntimeError("STOP_TYPE")
            rc,reply=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env)
            r.update(service_rc=rc,service_reply=reply)
            if rc or "data: true" not in reply:raise RuntimeError("STOP_ACK")
            p.wait(timeout=35)
        except Exception as e:r["error"]=repr(e)
        finally:
            if p is not None:r["gdb_rc"],r["cleanup_escalated"]=finish(p)
    log=logpath.read_text(errors="replace")
    r.update(sigsegv="SIGSEGV" in log,backtrace="QW02_BACKTRACE_BEGIN" in log and "QW02_BACKTRACE_END" in log and "#0 " in log,ecm=audit(out/"ecm_ticks.tsv"),no_sim=idle(),gdb_sha256=sha(logpath))
    ticks=out/"ecm_ticks.tsv";r["robot_rows"]=0
    if ticks.exists():
        with ticks.open() as z:
            next(z,None)
            for l in z:
                a=l.rstrip("\n").split("\t")
                if len(a)==38 and a[6]!="0":r["robot_rows"]+=1
        r["ecm_sha256"]=sha(ticks)
    r["decision"]="REVIEW_CRASH_STACK" if r["sigsegv"] and r["backtrace"] and r["robot_rows"]>100 and r["no_sim"] and not r.get("error") else "HOLD_STACK_UNPROVEN"
    (out/"result.json").write_text(json.dumps(r,indent=2)+"\n");print("GDB_RESULT",json.dumps(r),flush=True)
    i=log.find("QW02_BACKTRACE_BEGIN")
    if i>=0:print(log[i:i+9000],flush=True)
    print("GDB_TERMINAL",r["decision"],out,sha(out/"result.json"),flush=True)
if __name__=="__main__":main()
