import collections,hashlib,json,os,pathlib,re,shutil,signal,subprocess,sys,time,uuid,xml.etree.ElementTree as ET
from smartdish_qw02_shutdown_discriminator import finish,audit
r,o=map(pathlib.Path,sys.argv[1:]);st=r/"session/static"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
man={x.split(None,1)[1].lstrip("*").removeprefix("./"):x.split()[0] for x in (r/"SHA256SUMS").read_text().splitlines()}
for f in ("world.sdf","transfer_robot.sdf"):assert sha(st/f)==man["session/static/"+f]
conf=pathlib.Path.home()/".gz/sim/8/gui.config";confhash=sha(conf)
assert confhash=="2b2502d7826d50762b96cda492c8d884b9aa578b9a1365f9a9a8dd887b9c35de"
a=conf.read_text();assert a.count("<width>1000</width>")==1 and a.count("<height>845</height>")==1
b=a.replace("<width>1000</width>","<width>800</width>",1).replace("<height>845</height>","<height>600</height>",1)
(o/"baseline.config").write_text(a);(o/"candidate.config").write_text(b)
# Preserve original world, change only observer output path on derivative.
world=ET.parse(st/"world.sdf");obs=[x for x in world.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"];assert len(obs)==1
plugin=pathlib.Path(obs[0].get("filename"));assert plugin.is_file()
obs[0].find("output").text=str(o/"ecm");world.write(o/"world.sdf",encoding="utf-8",xml_declaration=True)
env=os.environ.copy();env.update(GZ_PARTITION="p4_gui_"+uuid.uuid4().hex,ROS_DOMAIN_ID="231",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
gpu=subprocess.check_output(["glxinfo","-B"],env=env,text=True);assert "D3D12 (NVIDIA GeForce RTX 3060)" in gpu and "Accelerated: yes" in gpu
(o/"gpu.txt").write_text(gpu)
# GUI-only private HOME protects owner GUI preferences; resource paths inherited.
g_env=env.copy();home=o/"gui_home";home.mkdir();g_env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/".config"),XDG_CACHE_HOME=str(home/".cache"))
if "XAUTHORITY" not in g_env and (conf.parents[3]/".Xauthority").is_file():g_env["XAUTHORITY"]=str(conf.parents[3]/".Xauthority")
def call(args,timeout=8):
 q=subprocess.run(args,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout);return q.returncode,q.stdout
def group(pgid):
 ans={}
 for p in pathlib.Path("/proc").iterdir():
  if not p.name.isdigit():continue
  try:
   s=(p/"stat").read_text();v=s[s.rfind(")")+2:].split()
   if int(v[2])==pgid:
    ans[int(p.name)]=(int(v[19]),int(v[11])+int(v[12]),(p/"comm").read_text().strip())
  except (FileNotFoundError,ProcessLookupError,PermissionError,ValueError):pass
 return ans
def cpu(x,y):
 return sum((v[1]-x[k][1])/os.sysconf("SC_CLK_TCK") for k,v in y.items() if k in x and v[0]==x[k][0])
def windows(pgid):
 ids=group(pgid)
 s=subprocess.check_output(["xwininfo","-root","-tree"],env=env,text=True)
 found=[]
 for l in s.splitlines():
  m=re.match(r"\s*(0x[0-9a-f]+)\s+.*",l)
  if not m or not re.search(r"Gazebo|gz sim",l,re.I):continue
  wid=m[1]
  q=subprocess.run(["xprop","-id",wid,"_NET_WM_PID"],env=env,text=True,capture_output=True)
  pid=re.search(r"=\s*(\d+)",q.stdout)
  if not pid or int(pid[1]) not in ids:continue
  v=subprocess.check_output(["xwininfo","-id",wid],env=env,text=True)
  w=re.search(r"Width:\s*(\d+)",v);h=re.search(r"Height:\s*(\d+)",v)
  if w and h and "Map State: IsViewable" in v:found.append(dict(id=wid,pid=int(pid[1]),width=int(w[1]),height=int(h[1]),viewable=True))
 return sorted(found,key=lambda x:-x["width"]*x["height"])
def tail_ecm():
 p=o/"ecm_ticks.tsv"
 with p.open("rb") as f:
  f.seek(max(0,p.stat().st_size-8192));raw=f.read()
 rows=raw.splitlines()
 for row in reversed(rows[:-1] if not raw.endswith(b"\n") else rows):
  z=row.split(b"\t")
  if len(z)==38:
   try:return int(z[0]),int(z[1])
   except ValueError:pass
 raise RuntimeError("ECM_TAIL")
def sensors():
 rc,v=call(["gz","topic","-l"]);assert rc==0
 return sorted(x for x in v.splitlines() if re.search(r"image|scan|imu|contact",x,re.I))
server=None;gui=None;arms=[];result=dict(scope="GUI_VIEWPORT_ONLY_NO_MOTION_SCREEN",source_sha="7ad6a887ebcc5717909bbda1ab20af732fc7d6c6",run_id="20261203T065106Z-300006",source_world_sha256=sha(st/"world.sdf"),source_robot_sha256=sha(st/"transfer_robot.sdf"),observer_sha256=sha(plugin),baseline_gui_sha256=confhash,candidate_gui_sha256=sha(o/"candidate.config"),requested_sizes=[[1000,845],[800,600]],product_acceptance=False,motion_authorization="NONE")
try:
 with (o/"server.log").open("w") as f:server=subprocess.Popen(["gz","sim","-r","-s","-v2",str(o/"world.sdf"),"--force-version","8"],env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
 end=time.monotonic()+25
 while True:
  assert server.poll() is None and time.monotonic()<end,"SERVER_READY"
  rc,svc=call(["gz","service","-l"],5)
  if rc==0 and "/world/restaurant/create" in svc.splitlines() and (o/"ecm_ticks.tsv").exists():break
  time.sleep(.5)
 # Stationary robot with original model and product sensor definitions. No motion bridge or action.
 req='sdf_filename: "'+str(st/"transfer_robot.sdf")+'" name: "waffle_pi" pose {position {x: -2.60 y: -2.20 z: 0.02}}'
 rc,v=call(["gz","service","-s","/world/restaurant/create","--reqtype","gz.msgs.EntityFactory","--reptype","gz.msgs.Boolean","--timeout","5000","--req",req]);result["spawn_reply"]=v
 assert rc==0 and "data: true" in v,"SPAWN"
 time.sleep(4)
 result["sensor_topics"]=sensors();print("SENSOR_TOPICS",result["sensor_topics"],flush=True)
 assert any("scan" in x for x in result["sensor_topics"]) and sum("image" in x for x in result["sensor_topics"])>=2,"SENSOR_TOPICS"
 # Actual source robot topics: preserve the same server throughout. One sample for each camera/scan.
 candidates=[x for x in result["sensor_topics"] if "image" in x or ("scan" in x and "points" not in x)]
 for t in candidates:
  q=subprocess.run(["gz","topic","-e","-t",t,"-n","1"],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
  assert q.returncode==0,("SENSOR_SAMPLE",t)
 result["sampled_sensor_topics"]=candidates
 for i,mode in enumerate("ABBA",1):
  d=o/f"arm{i}_{mode}";d.mkdir()
  cfg=d/"gui.config";shutil.copyfile(o/("baseline.config" if mode=="A" else "candidate.config"),cfg)
  requested=(1000,845) if mode=="A" else (800,600)
  with (d/"gui.log").open("w") as f:gui=subprocess.Popen(["gz","sim","-g","-v2","--gui-config",str(cfg),"--force-version","8"],env=g_env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  end=time.monotonic()+25;win=[]
  while time.monotonic()<end:
   assert gui.poll() is None,"GUI_EARLY_EXIT"
   win=windows(gui.pid)
   if win and win[0]["width"]>=300 and win[0]["height"]>=300:break
   time.sleep(.5)
  assert win,"GUI_WINDOW_NOT_PROVEN"
  time.sleep(3)
  start_win=windows(gui.pid)[0]
  s0=group(server.pid);g0=group(gui.pid);t0=time.monotonic_ns();sim0,it0=tail_ecm()
  time.sleep(12)
  sim1,it1=tail_ecm();t1=time.monotonic_ns();s1=group(server.pid);g1=group(gui.pid);end_win=windows(gui.pid)[0]
  assert gui.poll() is None and server.poll() is None and sim1>sim0 and it1>it0
  assert start_win["width"]==end_win["width"] and start_win["height"]==end_win["height"],"WINDOW_DRIFT"
  wall=(t1-t0)/1e9;gc=cpu(g0,g1);sc=cpu(s0,s1)
  row=dict(arm=f"arm{i}_{mode}",mode=mode,requested_size=requested,actual_window=start_win,wall_s=wall,sim_s=(sim1-sim0)/1e9,iterations=it1-it0,rtf=(sim1-sim0)/(t1-t0),gui_cpu_s=gc,server_cpu_s=sc,gui_cores=gc/wall,server_cores=sc/wall,gui_pids=g1,server_pids=s1)
  gui_rc,escalated=finish(gui);gui=None
  row.update(gui_exit_code=gui_rc,gui_cleanup_escalated=escalated,gui_remaining=group(list(g1)[0]) if False else {})
  arms.append(row);(d/"receipt.json").write_text(json.dumps(row,indent=2)+"\n");print("ARM",json.dumps(row),flush=True)
  assert not escalated,"GUI_CLEANUP_ESCALATED"
  # GUI-only stop must not stop server.
  assert server.poll() is None,"SERVER_STOPPED_BY_GUI"
  time.sleep(1)
 result["arms"]=arms
 result["sensor_topics_unchanged"]=sensors()==result["sensor_topics"]
except BaseException as exc:
 result["error"]=repr(exc);raise
finally:
 if gui:result["failed_gui_cleanup"]=finish(gui)
 if server:
  try:
   rc,v=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],6);result["server_stop_reply"]=v
   if rc==0 and "true" in v.lower():
    try:server.wait(timeout=10)
    except subprocess.TimeoutExpired:pass
  except Exception as exc:result["server_stop_error"]=repr(exc)
  result["server_exit_code"],result["server_cleanup_escalated"]=finish(server)
  result["server_remaining"]=group(server.pid)
 result["arms"]=arms
 result["original_gui_unchanged"]=sha(conf)==confhash
 result["original_world_robot_unchanged"]=all(sha(st/f)==man["session/static/"+f] for f in ("world.sdf","transfer_robot.sdf"))
 result["ecm"]=audit(o/"ecm_ticks.tsv")
 result["limitations"]=["Single continuously running server, stationary robot, no Nav2/RViz/Owner Runtime or payload transfer. GUI window dimensions are X11 outer client window, not exact rendered viewport. ECM tail flush quantization; RTF approximate screen, not native product RTF. Same server and sensors; no inference of product improvement. GUI HOME isolated. No changes to original configuration or source."]
 p=o/"result.json";p.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print("RESULT_SHA256",sha(p),flush=True);print(json.dumps(result),flush=True)
