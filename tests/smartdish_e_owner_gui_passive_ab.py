#!/usr/bin/env python3
"""No-robot WSLg shutdown reproducer. No Nav2, product launch or motion."""
import argparse,hashlib,json,os,signal,subprocess,sys,time,uuid,xml.etree.ElementTree as ET
import yaml
from pathlib import Path
PIN="f3185b76aeff48799aa8ce24219bb2774b199073"
def need(x,m):
    if not x:raise RuntimeError(m)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--original-world",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    need(os.getuid()!=0 and "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower() and os.environ.get("DISPLAY") and os.environ.get("ROS_DOMAIN_ID")=="226" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","SCOPE")
    need(subprocess.check_output(["git","-C",str(a.repo),"rev-parse","HEAD"],text=True).strip()==PIN,"PIN")
    need(sha(a.original_world)=="698c6f29ded1d62cceefa9918814f7c33e96b27363079ee28a62f0afd2027548","WORLD_HASH")
    sys.path.insert(0,str(a.repo/"scripts"))
    from smartdish_e_product_launch_shutdown import stop_launch,audit_children,owned_identities,process_identity
    a.out.mkdir(parents=True,exist_ok=False)
    # Copy original static world, redirect observer output outside original archive.
    tree=ET.parse(a.original_world);world=tree.getroot().find("world");need(world.get("name")=="restaurant" and not world.findall("include") and not any("waffle" in m.get("name","").lower() for m in world.findall("model")),"NO_ROBOT")
    results=[]
    for mode in ("gazebo_only_1","passive_rviz_1","passive_rviz_2","gazebo_only_2"):
        root=a.out/mode;root.mkdir()
        for plugin in world.findall("plugin"):
            if plugin.get("name")=="smartdish::A04Observer":
                output=plugin.find("output");need(output is not None,"OBSERVER_OUTPUT");output.text=str(root/"ecm")
        (root/"ecm").mkdir();f=root/"world.sdf";tree.write(f,encoding="utf-8")
        commands=[["gz","sim","-r","-s","-v2",str(f)]]
        names=["gazebo"]
        commands.append(["/opt/ros/jazzy/lib/ros_gz_bridge/parameter_bridge","/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"]);names.append("parameter_bridge")
        rviz=Path("/opt/ros/jazzy/share/nav2_bringup/rviz/nav2_default_view.rviz")
        if mode.startswith("passive_rviz"):
            cfg=yaml.safe_load(rviz.read_text())
            old=cfg["Panels"];cfg["Panels"]=[x for x in old if x["Class"].startswith("rviz_common/")]
            vm=cfg["Visualization Manager"]
            def passive(rows):
                return [dict(x,Displays=passive(x["Displays"])) if "Displays" in x else x for x in rows if x["Class"].startswith(("rviz_default_plugins/","rviz_common/"))]
            vm["Displays"]=passive(vm["Displays"])
            vm["Tools"]=[x for x in vm["Tools"] if x["Class"] in ("rviz_default_plugins/MoveCamera","rviz_default_plugins/Select","rviz_default_plugins/FocusCamera","rviz_default_plugins/Measure")]
            rviz=root/"passive.rviz";rviz.write_text(yaml.safe_dump(cfg,sort_keys=False))
        commands.append(["gz","sim","-g","-v2"]);names.append("gazebo")
        if mode.startswith("passive_rviz"):commands.append(["rviz2","-d",str(rviz)]);names.append("rviz2")
        launch=root/"fixture.launch.py"
        launch.write_text("from launch import LaunchDescription\nfrom launch.actions import ExecuteProcess\ndef generate_launch_description():\n    return LaunchDescription(["+",".join("ExecuteProcess(cmd="+repr(c)+",name="+repr(n)+",output='screen')" for c,n in zip(commands,names))+"])\n")
        os.environ["GZ_PARTITION"]="smartdish_perf_fixture_"+uuid.uuid4().hex
        os.environ["SMARTDISH_E_SESSION_TOKEN"]="rtf-shutdown-fixture-"+uuid.uuid4().hex
        proc=None;receipt={};pause=None
        with (root/"launch.log").open("w+") as log:
            try:
                proc=subprocess.Popen(["ros2","launch","--noninteractive",str(launch)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                deadline=time.monotonic()+20
                while time.monotonic()<deadline:
                    need(proc.poll() is None,"LAUNCH_EARLY_EXIT")
                    q=subprocess.run(["gz","service","-l"],capture_output=True,text=True,timeout=4)
                    if "/world/restaurant/control" in q.stdout:break
                    time.sleep(.3)
                else:raise RuntimeError("WORLD_NOT_READY")
                time.sleep(8)
                q=subprocess.run(["gz","service","-s","/world/restaurant/control","--reqtype","gz.msgs.WorldControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","pause: true"],capture_output=True,text=True,timeout=6)
                pause=dict(exit=q.returncode,stdout=q.stdout,stderr=q.stderr);need(q.returncode==0 and "true" in q.stdout,"PAUSE")
                time.sleep(1);log.flush();log.seek(0)
                cleanup=stop_launch(proc,log.read(),receipt)
                log.flush();log.seek(0);audit=audit_children(log.read())
                result=dict(mode=mode,source_sha=PIN,rviz_config_sha256=sha(rviz) if mode.startswith("passive_rviz") else None,world_sha256=sha(f),original_world_sha256=sha(a.original_world),scope="NO_ROBOT_GUI_SHUTDOWN_DIAGNOSTIC_NOT_PRODUCT",motion_authorization="NONE",pause=pause,cleanup=cleanup,receipt=receipt,audit=audit)
                (root/"result.json").write_text(json.dumps(result,indent=2));results.append(result)
                print("SHUTDOWN_FIXTURE",json.dumps(dict(mode=mode,cleanup=cleanup,all_writers_exited=receipt["all_writers_exited"],audit=audit)),flush=True)
            finally:
                if proc is not None and proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGINT)
                    try:proc.wait(timeout=20)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                token=os.environ["SMARTDISH_E_SESSION_TOKEN"]
                remaining=owned_identities(token)
                for pid,row in remaining.items():
                    q=process_identity(pid,token)
                    if q and q["start_ticks"]==row["start_ticks"]:os.kill(pid,signal.SIGINT)
                deadline=time.monotonic()+5
                while owned_identities(token) and time.monotonic()<deadline:time.sleep(.05)
                need(not owned_identities(token),"FIXTURE_RESIDUAL")
    (a.out/"summary.json").write_text(json.dumps(results,indent=2))
    print("FIXTURE_SUMMARY_SHA="+sha(a.out/"summary.json"),flush=True)
if __name__=="__main__":main()
