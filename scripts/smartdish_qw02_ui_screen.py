#!/usr/bin/env python3
"""QW02-R01/R02: real RecoveryView read-only UI loop screening; no goals or product acceptance."""
import json,os,sys,time,signal,subprocess,threading,shutil,hashlib,xml.etree.ElementTree as E
from pathlib import Path
import yaml
PIN="7e158a1c115da46caaf59174f2ad6b962f623517"
orig=Path.home()/".local/state/smartdish-e-product"/PIN/"runs/20261202T033127Z-22946/a04_live/session/static"
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
assert os.geteuid()!=0 and os.uname().nodename.lower()=="desktop-edhhfag" and os.environ.get("WSL_DISTRO_NAME") and os.environ.get("DISPLAY")
from smartdish_qw02_auto_sensor_route import idle
assert idle(),"OTHER_SIM_PRESENT"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,h in {"world.sdf":"bb3adb4e26cfc9edf246e026ac164af48d8d88fe13fc7a4156b7ad851691ec06","transfer_robot.sdf":"450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482","live_nav2.yaml":"ee4764e0974d2cccc989014a6010a9be29647a87c09da268536ea63f1140def3"}.items():
 assert sha(orig/f)==h,f
st=out/"static";shutil.copytree(orig,st,ignore=shutil.ignore_patterns("__pycache__"))
for f in (st/"launch_overlay").glob("*.py"):f.write_text(f.read_text().replace(str(orig),str(st)))
f=st/"launch_overlay/restaurant.launch.py";s=f.read_text()
anchor="        IncludeLaunchDescription(\n            PythonLaunchDescriptionSource(os.path.join(nav,'launch','rviz_launch.py')),"
assert s.count(anchor)==1
start=s.index(anchor);end=s.index("\n    ])",start)
f.write_text(s[:start]+s[end:])
w=E.parse(st/"world.sdf");p=next(p for p in w.getroot().iter("plugin") if p.get("name")=="smartdish::A04Observer");p.find("output").text=str(out/"ecm");w.write(st/"world.sdf",encoding="utf-8",xml_declaration=True)
f=st/"live_bridge.yaml";b=[x for x in yaml.safe_load(f.read_text()) if x["direction"]=="GZ_TO_ROS"];assert not any(x["ros_topic_name"]=="/cmd_vel" for x in b);f.write_text(yaml.safe_dump(b))
assert all(x["direction"]=="GZ_TO_ROS" for x in b)
children=[];logs=[];rows=[];results=[];stop=threading.Event()
def spawn(args,name,pipe=False):
 f=None if pipe else (out/(name+".log")).open("w")
 if f:logs.append(f)
 p=subprocess.Popen(args,stdout=subprocess.PIPE if pipe else f,stderr=subprocess.DEVNULL if pipe else subprocess.STDOUT,text=True,start_new_session=True);children.append(p);return p
def end(p):
 if p.poll() is None:
  for sig,sec in [(signal.SIGINT,7),(signal.SIGTERM,3),(signal.SIGKILL,2)]:
   try:os.killpg(p.pid,sig);p.wait(timeout=sec);break
   except subprocess.TimeoutExpired:continue
   except ProcessLookupError:break
def stats():
 p=None
 try:
  for _ in range(30):
   if stop.is_set():return
   try:
    if "/world/restaurant/stats" in subprocess.check_output(["gz","topic","-l"],text=True,timeout=3).splitlines():break
   except subprocess.SubprocessError:pass
   time.sleep(.5)
  else:return
  p=spawn(["stdbuf","-oL","gz","topic","-e","-t","/world/restaurant/stats","--json-output"],"stats",True)
  with (out/"stats.jsonl").open("w") as f:
   buf="";dec=json.JSONDecoder()
   for l in p.stdout:
    if stop.is_set():break
    buf+=l
    while buf.strip():
     buf=buf.lstrip()
     try:r,n=dec.raw_decode(buf)
     except ValueError:break
     buf=buf[n:];x={"steady_ns":time.monotonic_ns(),"stats":r};rows.append(x);f.write(json.dumps(x)+"\n");f.flush()
 finally:
  if p:end(p)
def ns(x):return int(x.get("sec",0))*10**9+int(x.get("nsec",0))
def call(args,timeout=8):
 try:
  c=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=timeout);return c.returncode,c.stdout
 except subprocess.TimeoutExpired:return 124,"timeout"
def measure(name,rviz):
 if launch.poll() is not None or (rviz and rviz.poll() is not None):raise RuntimeError("stack exit")
 rc,v=call(["ros2","lifecycle","get","/controller_server"])
 if "active [3]" not in v:raise RuntimeError("controller inactive")
 lo=time.monotonic_ns();time.sleep(12);hi=time.monotonic_ns()
 a=[x for x in rows if lo<=x["steady_ns"]<=hi]
 if len(a)<80 or launch.poll() is not None or (rviz and rviz.poll() is not None):raise RuntimeError("samples or stack exit")
 x,y=a[0],a[-1];ds=ns(y["stats"]["simTime"])-ns(x["stats"]["simTime"]);dr=ns(y["stats"]["realTime"])-ns(x["stats"]["realTime"]);dw=y["steady_ns"]-x["steady_ns"]
 paused=sum(bool(v["stats"].get("paused")) for v in a)
 rewind=sum(ns(v["stats"]["simTime"])<ns(u["stats"]["simTime"]) or ns(v["stats"]["realTime"])<ns(u["stats"]["realTime"]) for u,v in zip(a,a[1:]))
 assert min(ds,dr,dw)>0 and not paused and not rewind
 r=dict(arm=name,samples=len(a),native=ds/dr,steady=ds/dw,sim_s=ds/1e9,wall_s=dw/1e9,paused=paused,rewinds=rewind);results.append(r)
 (out/"results.json").write_text(json.dumps(results,indent=2));print(json.dumps(r),flush=True)
def rviz_start(name,light=False):
 cfg=st/"launch_overlay/passive.rviz"
 if light:
  cfg=st/"launch_overlay/light_10fps.rviz"
  v=yaml.safe_load((st/"launch_overlay/passive.rviz").read_text())
  assert v["Visualization Manager"]["Global Options"]["Frame Rate"]==30
  v["Visualization Manager"]["Global Options"]["Frame Rate"]=10
  cfg.write_text(yaml.safe_dump(v,sort_keys=False))
 return spawn(["ros2","run","rviz2","rviz2","-d",str(cfg),"--ros-args","-p","use_sim_time:=true"],name)
def ui_start(name,mode):
 return spawn([sys.executable,str(Path(__file__).with_name("smartdish_qw02_ui_readonly.py")),mode,str(out/(name+".json"))],name)
t=threading.Thread(target=stats,daemon=True);decision="HOLD_INCOMPLETE"
try:
 launch=spawn(["ros2","launch",str(st/"launch_overlay/restaurant.launch.py"),"gui:=true","robot_sdf:="+str(st/"transfer_robot.sdf"),"world_file:="+str(st/"world.sdf"),"bridge_config:="+str(st/"live_bridge.yaml"),"map:="+str(st/"localization.yaml"),"params_file:="+str(st/"live_nav2.yaml"),"s6_stagger_nav_start:=true"],"launch")
 t.start();deadline=time.monotonic()+65
 while time.monotonic()<deadline:
  if launch.poll() is not None:raise RuntimeError("launch exit")
  rc,v=call(["ros2","lifecycle","get","/amcl"],5)
  if "active [3]" in v:break
  time.sleep(2)
 else:raise RuntimeError("AMCL not active")
 rc,v=call(["ros2","service","call","/lifecycle_manager_navigation/manage_nodes","nav2_msgs/srv/ManageLifecycleNodes","{command: 0}"],20)
 (out/"nav_lifecycle.txt").write_text(v)
 if "success=True" not in v:raise RuntimeError("navigation startup")
 fixed=rviz_start("rviz_fixed",True);time.sleep(20)
 measure("A1_UI_OFF",fixed)
 u=ui_start("ui_b","BASELINE");time.sleep(8);measure("B1_UI_ON",u);measure("B2_UI_ON",u);end(u)
 time.sleep(5);measure("A2_UI_OFF",fixed)
 # Follow with one-factor persistent executor comparison, same UI loop.
 u=ui_start("ui_c","PERSISTENT");time.sleep(8);measure("C1_UI_PERSISTENT",u);measure("C2_UI_PERSISTENT",u);end(u)
 u=ui_start("ui_b2","BASELINE");time.sleep(8);measure("B3_UI_ON",u);end(u)
 by={r["arm"]:r["native"] for r in results}
 a1,b1,b2,a2,c1,c2,b3=[by[k] for k in ("A1_UI_OFF","B1_UI_ON","B2_UI_ON","A2_UI_OFF","C1_UI_PERSISTENT","C2_UI_PERSISTENT","B3_UI_ON")]
 drift=max(abs(a1-a2),abs(b1-b2),abs(b1-b3),abs(b2-b3),abs(c1-c2));effect=(a1+a2-b1-b2)/2
 decision="UI_SCREENING_COMPLETE" if drift<=.03 else "HOLD_DRIFT"
 (out/"decision.json").write_text(json.dumps(dict(decision=decision,source_sha=PIN,drift=drift,ui_off_minus_on=effect,persistent_minus_original=(c1+c2)/2-(b1+b2+b3)/3,scope="NO_GOAL_IDLE_UI_FIXTURE",product_acceptance=False),indent=2));print(decision,drift,effect,flush=True)
except Exception as e:
 (out/"error.txt").write_text(repr(e));print("DIAGNOSTIC_HOLD",repr(e),flush=True)
finally:
 stop.set()
 for p in reversed(children):end(p)
 t.join(timeout=5)
 for f in logs:f.close()
 residual=[]
 partition=("GZ_PARTITION="+os.environ["GZ_PARTITION"]).encode()
 for p in Path("/proc").glob("[0-9]*"):
  if int(p.name) in (os.getpid(),os.getppid()):continue
  try:
   if partition in (p/"environ").read_bytes().split(b"\0"):residual.append(int(p.name))
  except OSError:pass
 if residual:decision="HOLD_RESIDUAL_NO_NEXT_SIMULATION"
 (out/"terminal.json").write_text(json.dumps(dict(decision=decision,children=[(p.pid,p.returncode) for p in children],scoped_residual_detected=residual,goal_count=0,motion_bridge=False,product_acceptance=False),indent=2))
