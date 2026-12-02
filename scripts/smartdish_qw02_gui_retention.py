#!/usr/bin/env python3
"""No-goal GUI/Nav2 teardown comparison, no product acceptance or motion."""
import hashlib,json,os,shutil,signal,subprocess,sys,time,uuid
import xml.etree.ElementTree as ET
from pathlib import Path
import yaml
PIN="9962ca105c3ddb2310d91b2ffc688b0aee8e9869"
RUN="20261202T055219Z-34639"
ROOT=Path.home()/".local/state/smartdish-e-product"/PIN
ORIG=ROOT/"runs"/RUN/"a04_live"
WORK=Path.home()/"samsung_AXI_e_product_recovery"/PIN
sys.path.insert(0,str(WORK/"scripts"))
from smartdish_e_product_launch_shutdown import stop_launch,audit_children,owned_identities
from smartdish_qw02_shutdown_discriminator import audit,call,sha
CORE=Path("/usr/lib/wsl/lib/libd3d12core.so")
PRIOR=Path.home()/".local/state/smartdish-rtf-stage-evidence/qw02-d3d12-retention-20261202T064626Z/results.json"
def main():
    assert sha(CORE)=="a4104a2022932d8e6c714f103ebd89db1c5bdbf36fe92151c88d3d93d4e3894d"
    assert sha(PRIOR)=="28dbb824b099bbf30c5c2264089981174d87c356456336f4f687a96ba5078ade"
    assert all(r["clean"] for r in json.loads(PRIOR.read_text()))
    assert not os.environ.get("LD_PRELOAD"),"AMBIENT_PRELOAD"
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("WSL_DISTRO_NAME") or not os.environ.get("DISPLAY"):raise SystemExit("HOST_SCOPE")
    if subprocess.check_output(["git","-C",str(WORK),"rev-parse","HEAD"],text=True).strip()!=PIN:raise SystemExit("PIN_DRIFT")
    if any("gz sim" in l or "gz-sim-server" in l or "gz-sim-gui" in l for l in subprocess.check_output(["ps","-eo","comm,args"],text=True).splitlines()):raise SystemExit("OTHER_SIM_PRESENT")
    # Verify all indexed original static assets before copying. Never write to original.
    for l in (ORIG/"SHA256SUMS").read_text().splitlines():
        h,n=l.split(maxsplit=1);n=n.removeprefix("./")
        if n.startswith("session/static/"):assert sha(ORIG/n)==h,n
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);results=[]
    arms=("LAUNCH_OWNED","SERVER_CONTROL") if len(sys.argv)==2 else (sys.argv[2],)
    if len(sys.argv)>3 or any(a not in ("LAUNCH_OWNED","SERVER_CONTROL") for a in arms):raise SystemExit("ARM_SCOPE")
    for arm in arms:
        idx=("LAUNCH_OWNED","SERVER_CONTROL").index(arm)
        d=out/arm;d.mkdir();st=d/"static";original=ORIG/"session/static"
        shutil.copytree(original,st,ignore=shutil.ignore_patterns("__pycache__"))
        for f in (st/"launch_overlay").glob("*.py"):f.write_text(f.read_text().replace(str(original),str(st)))
        world_source=WORK/"src/restaurant_bringup/launch/world.launch.py"
        original_world=world_source.read_text()
        expected="        IncludeLaunchDescription(\n            PythonLaunchDescriptionSource(os.path.join(gz_sim, 'launch', 'gz_sim.launch.py')),\n            launch_arguments={'gz_args': ['-r -s -v2 ', LaunchConfiguration('world_file')], 'on_exit_shutdown': 'true'}.items()),"
        replacement="        GroupAction(scoped=True, actions=[\n            SetEnvironmentVariable(name='LD_PRELOAD', value='/usr/lib/wsl/lib/libd3d12core.so'),\n            IncludeLaunchDescription(\n                PythonLaunchDescriptionSource(os.path.join(gz_sim, 'launch', 'gz_sim.launch.py')),\n                launch_arguments={'gz_args': ['-r -s -v2 ', LaunchConfiguration('world_file')], 'on_exit_shutdown': 'true'}.items()),\n        ]),"
        assert original_world.count(expected)==1
        candidate=st/"launch_overlay/world.scoped.py";candidate.write_text(original_world.replace(expected,replacement))
        restaurant=st/"launch_overlay/restaurant.launch.py";s=restaurant.read_text()
        anchor="os.path.join(here,'launch','world.launch.py')";assert s.count(anchor)==1
        restaurant.write_text(s.replace(anchor,repr(str(candidate))))
        w=ET.parse(st/"world.sdf");obs=[p for p in w.getroot().iter("plugin") if p.get("name")=="smartdish::A04Observer"];assert len(obs)==1 and sha(Path(obs[0].get("filename")))=="c46f4a20d9bd0ff4a0124e41b94d091bac6f6764d851266c947a5412eb3ddbef"
        obs[0].find("output").text=str(d/"ecm");w.write(st/"world.sdf",encoding="utf-8",xml_declaration=True)
        f=st/"live_bridge.yaml";b=[x for x in yaml.safe_load(f.read_text()) if x["direction"]=="GZ_TO_ROS"];assert b and not any("cmd_vel" in x["ros_topic_name"] for x in b);f.write_text(yaml.safe_dump(b))
        assert yaml.safe_load((st/"launch_overlay/passive.rviz").read_text())["Visualization Manager"]["Global Options"]["Frame Rate"]==10
        token="qw02_"+uuid.uuid4().hex;os.environ["SMARTDISH_E_SESSION_TOKEN"]=token
        env=os.environ.copy();env.update(ROS_DOMAIN_ID=str(180+idx),GZ_PARTITION=token,ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",RESTAURANT_ROOT=str(WORK),TURTLEBOT3_MODEL="waffle_pi",GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA")
        for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
        r=dict(arm=arm,source_sha=PIN,original_run=RUN,goal_count=0,motion_bridge=False,gui=True,product_acceptance=False,lifecycle={})
        logpath=d/"launch.log";p=None;shutdown={}
        with logpath.open("w") as log:
            try:
                p=subprocess.Popen(["ros2","launch","--noninteractive",str(st/"launch_overlay/restaurant.launch.py"),"gui:=true","robot_sdf:="+str(st/"transfer_robot.sdf"),"world_file:="+str(st/"world.sdf"),"bridge_config:="+str(f),"map:="+str(st/"localization.yaml"),"params_file:="+str(st/"live_nav2.yaml"),"s6_stagger_nav_start:=true"],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                deadline=time.monotonic()+65
                while time.monotonic()<deadline:
                    if p.poll() is not None:raise RuntimeError("EARLY_LAUNCH_EXIT")
                    rc,v=call(["ros2","lifecycle","get","--no-daemon","/amcl"],env,5)
                    if "active [3]" in v:break
                    time.sleep(1)
                else:raise RuntimeError("AMCL_INACTIVE")
                def lifecycle(name,cmd):
                    rc,v=call(["ros2","service","call","/"+name+"/manage_nodes","nav2_msgs/srv/ManageLifecycleNodes","{command: "+str(cmd)+"}"],env,20)
                    (d/(name+"_"+str(cmd)+".txt")).write_text(v)
                    return rc==0 and "success=True" in v
                if not lifecycle("lifecycle_manager_navigation",0):raise RuntimeError("NAV_START")
                # The actual manager ACK and activation log were green; the CLI
                # discovery query produced a false negative. Use the exact typed
                # GetState service, retain raw response, bounded read-only check.
                rc,v=call(["ros2","service","call","/controller_server/get_state","lifecycle_msgs/srv/GetState","{}"],env,10)
                (d/"controller_get_state.txt").write_text(v)
                if rc or not __import__("re").search(r"id=3,\s*label=['\"]active['\"]",v):raise RuntimeError("NAV_GET_STATE_NOT_ACTIVE")
                # Verify the preload only on the Gazebo server, not GUI or Nav2.
                r["server_preload_mapped"]=False;r["nonserver_preload"]=[]
                for ident in owned_identities(token).values():
                    try:
                        proc=Path("/proc")/str(ident["pid"])
                        cmd=proc.joinpath("cmdline").read_bytes().replace(b"\\0",b" ").decode(errors="replace")
                        en=proc.joinpath("environ").read_bytes().split(b"\\0")
                        preload=b"LD_PRELOAD="+str(CORE).encode()
                        if preload in en:
                            if "gz sim -r -s" in cmd or "gz-sim-server" in cmd:
                                maps=proc.joinpath("maps").read_text()
                                if str(CORE) in maps:r["server_preload_mapped"]=True
                            else:r["nonserver_preload"].append(cmd[:300])
                    except (FileNotFoundError,ProcessLookupError,PermissionError):pass
                if not r["server_preload_mapped"] or r["nonserver_preload"]:raise RuntimeError("PRELOAD_SCOPE_NOT_PROVEN")
                time.sleep(5)
                for name in ("lifecycle_manager_navigation","lifecycle_manager_localization","a04_clearance_lifecycle"):
                    r["lifecycle"][name]=lifecycle(name,4)
                if not all(r["lifecycle"].values()):raise RuntimeError("LIFECYCLE_SHUTDOWN_ACK")
                if arm=="SERVER_CONTROL":
                    rc,info=call(["gz","service","-i","-s","/server_control"],env,5);(d/"service_info.txt").write_text(info)
                    if rc or "gz.msgs.ServerControl" not in info or "gz.msgs.Boolean" not in info:raise RuntimeError("SERVER_CONTROL_TYPE_UNPROVEN")
                    rc,reply=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env,5);r.update(service_rc=rc,service_reply=reply)
                    if rc or "data: true" not in reply:raise RuntimeError("SERVER_CONTROL_ACK")
                    try:p.wait(timeout=15)
                    except subprocess.TimeoutExpired:raise RuntimeError("LAUNCH_EXIT_AFTER_SERVER_CONTROL_TIMEOUT")
                else:r["launch_stop"]=stop_launch(p,logpath.read_text(errors="replace"),shutdown)
            except Exception as e:r["error"]=repr(e)
            finally:
                if p is not None and p.poll() is None:r["fallback_stop"]=stop_launch(p,logpath.read_text(errors="replace"),shutdown)
                end=time.monotonic()+8
                while owned_identities(token) and time.monotonic()<end:time.sleep(.1)
                remains=list(owned_identities(token).values());r["remaining_before_cleanup"]=remains
                # Exact-token, PID-epoch bounded emergency cleanup, never global.
                for x in remains:
                    if owned_identities(token).get(x["pid"])==x:
                        try:os.kill(x["pid"],signal.SIGKILL)
                        except ProcessLookupError:pass
                r["launch_rc"]=p.poll() if p else None
        (d/"shutdown.json").write_text(json.dumps(shutdown,indent=2))
        r["children"]=audit_children(logpath.read_text(errors="replace"))
        r["ecm"]=audit(d/"ecm_ticks.tsv")
        r["diagnostic_clean"]=r.get("server_preload_mapped") and not r.get("nonserver_preload") and not r.get("error") and r["launch_rc"]==0 and not r["remaining_before_cleanup"] and r["children"]["pass"] and r["ecm"]["rows"]>0 and not r["ecm"]["bad"] and not r["ecm"]["gaps"]
        results.append(r);(out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
        print(json.dumps({k:v for k,v in r.items() if k!="children"}),flush=True)
        print("CHILD_AUDIT",r["children"]["pass"],r["children"]["faults"],flush=True)
        if remains:break
    print("QW02_GUI_NO_GOAL_DIAGNOSTIC_ONLY",out,flush=True)
if __name__=="__main__":main()
