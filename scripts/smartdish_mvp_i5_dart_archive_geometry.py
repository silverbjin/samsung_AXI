#!/usr/bin/env python3
"""Reconstruct I3 product geometry for stationary DART-only diagnostic.
Never runs a product mission. Only an isolated Gazebo partition. No source modification.
"""
import argparse,csv,hashlib,json,math,os,pathlib,subprocess,tarfile,time,xml.etree.ElementTree as E
from smartdish_mvp_i5_dart_fixture import CPP,DART,PLUGIN,sha,summarize
PIN="5bdaa70b2b133dc02ea644912f817b33e6c02169"
RUN="20261205T004811Z-306026"
ARCHIVE="aef4d6eac912e1fa5083b6b97a317ae5d633c7e0111224fe99f08de3b2fb0746"
OBSERVER="de796421570dda5870531bad8c0fd61caca8129630c8c732bf91849e4265bc4f"
BASE=pathlib.Path.home()/".local/state/smartdish-e-product"/PIN
DISH="session/product_receipts/physical/dc5f03b0f4e3fbd2b7216d3f2dc622dcb23edb0aeed69dc72dcc6719a48e48e4/"
LOAD="session/product_receipts/transfers/4cf3d336299e1b6d8a4854d1973556cd78af4be825b683d1d173c43eac6add53.json"
KEYS=["session/static/world.sdf","session/static/transfer_robot.sdf",LOAD]+[DISH+f"smartdish_product_dish_{i:02}.sdf" for i in range(3)]
def require(ok,why):
 if not ok:raise RuntimeError(why)
def digest(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def inputs():
 p=BASE/"runs"/RUN/"a04-live.tar.gz";require(digest(p)==ARCHIVE,"archive hash")
 found={}
 want={"a04_live/"+k for k in KEYS+["SHA256SUMS"]}
 with tarfile.open(p,"r|gz") as t:
  for m in t:
   if m.name in want:
    require(m.isfile() and m.name not in found and m.size<2_000_000,"archive member")
    found[m.name]=t.extractfile(m).read()
 require(set(found)==want,"archive inputs")
 index={}
 for line in found["a04_live/SHA256SUMS"].decode().splitlines():
  h,k=line.split(maxsplit=1);index[k.removeprefix("./")]=h
 values={k:found["a04_live/"+k] for k in KEYS}
 require(all(hashlib.sha256(v).hexdigest()==index[k] for k,v in values.items()),"archive index")
 return values,{k:index[k] for k in KEYS}
def rpy(q):
 x,y,z,w=q
 return [math.atan2(2*(w*x+y*z),1-2*(x*x+y*y)),math.asin(max(-1,min(1,2*(w*y-z*x)))),math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))]
def scene(values,loaded,out):
 root=E.fromstring(values[KEYS[0]]);world=root.find("world")
 load=json.loads(values[LOAD])["evidence"]["observation"]
 require(load["entity_ids"]==[158,163,168],"original load identity")
 pose=load["samples"][0]["robot_world"]
 robot=E.fromstring(values[KEYS[1]]).find("model")
 robot.set("name","waffle_pi");robot.find("pose").text=" ".join(map(str,pose["xyz"]+rpy(pose["q"])))
 # Rendering disabled only for this isolated physics diagnosis. Keep physical models,
 # joints, collisions, inertials, Contact, pose publishers and detailed ECM.
 removed=[]
 for p in list(world.findall("plugin")):
  if p.get("name")=="gz::sim::systems::Sensors":
   world.remove(p);removed.append(p.get("name"))
  elif p.get("name")=="smartdish::A04Observer":
   binary=pathlib.Path(p.get("filename"))
   require(binary.is_file() and digest(binary)==OBSERVER,"original observer binary")
   p.find("output").text=str(out/"ecm")
   E.SubElement(p,"detail_profile").text="true"
 require(removed==["gz::sim::systems::Sensors"],"diagnostic render isolation")
 require(world.find("physics") is None,"original physics changed")
 # Original implicit 1ms step retained; no change to contact/solver settings.
 world.append(robot)
 if loaded:
  for k in KEYS[3:]:
   model=E.fromstring(values[k]).find("model")
   require(model.findtext("static","false")=="false","dynamic dish")
   world.append(model)
 return E.tostring(root,encoding="utf-8"),pose
def review_ecm(out,loaded,steps):
 ticks=out/"ecm_ticks.tsv";pairs=out/"ecm_pairs.tsv"
 with ticks.open() as f:rows=list(csv.DictReader(f,delimiter="\t"))
 with pairs.open() as f:ident=list(csv.DictReader(f,delimiter="\t"))
 require(len(rows)==steps,"ECM row count")
 require(all(None not in r and all(v is not None for v in r.values()) for r in rows),"ECM truncated")
 require(all(int(r["iteration"])==i and int(r["dt_ns"])==1000000 and int(r["sim_ns"])==i*1000000 for i,r in enumerate(rows,1)),"ECM steps")
 ds=[f"smartdish_product_dish_{i:02}" for i in range(3)]
 support={d:set() for d in ds}
 for p in ident:
  names=p["name1"]+" "+p["name2"]
  if "waffle_pi::smartdish_product_tray::platform_collision" in names:
   for d in ds:
    if d+"::" in names:support[d].add(":".join(map(str,sorted([int(p["id1"]),int(p["id2"])]))))
 settled=rows[steps//2:]; counts={d:0 for d in ds};relative={d:[] for d in ds}
 for r in settled:
  require(int(r["waffle_pi_id"])>0,"missing robot")
  current=set(r["pairs"].split(";"))
  for d in ds:
   require((int(r[d+"_id"])>0)==loaded,"dish presence")
   if loaded:
    counts[d]+=bool(current&support[d])
    relative[d].append(math.hypot(float(r[d+"_x"])-float(r["waffle_pi_x"]),float(r[d+"_y"])-float(r["waffle_pi_y"])))
 drift=math.hypot(float(settled[-1]["waffle_pi_x"])-float(settled[0]["waffle_pi_x"]),float(settled[-1]["waffle_pi_y"])-float(settled[0]["waffle_pi_y"]))
 require(drift<0.02,"stationary drift")
 # No physical support assumption: require every dish has direct tray pair every measured step.
 if loaded:
  require(all(v==len(settled) for v in counts.values()),("tray support",counts,len(settled)))
 return {"rows":len(rows),"support_counts":counts,"robot_xy_drift_m":drift,"relative_xy_max_m":{d:max(v) if v else None for d,v in relative.items()},"ticks_sha256":digest(ticks),"pairs_sha256":digest(pairs)}
def main():
 ap=argparse.ArgumentParser();ap.add_argument("output",type=pathlib.Path);ap.add_argument("--steps",type=int,default=2000);ap.add_argument("--arms",nargs="+",choices=["B1_loaded","A1_empty","A2_empty","B2_loaded"],default=["B1_loaded","A1_empty","A2_empty","B2_loaded"]);a=ap.parse_args()
 require(1000<=a.steps<=10000,"steps");out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
 values,index=inputs()
 src=out/"probe.cpp";src.write_text(CPP);lib=out/"probe.so"
 subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared",str(src),"-ldl","-o",str(lib)],check=True)
 result={"scope":"ARCHIVE_GEOMETRY_STATIONARY_HEADLESS_NO_ROS_NOT_PRODUCT","original_pin":PIN,"original_run":RUN,"original_archive":ARCHIVE,"indexed_inputs":index,"script_sha256":digest(pathlib.Path(__file__)),"probe_sha256":digest(lib),"dart_sha256":digest(pathlib.Path(DART)),"plugin_sha256":digest(pathlib.Path(PLUGIN)),"steps":a.steps,"arms":[]}
 models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
 meshes=["meshes/bases/waffle_pi_base.stl","meshes/sensors/lds.stl","meshes/wheels/left_tire.stl","meshes/wheels/right_tire.stl"]
 result["resource_hashes"]={m:digest(models/"turtlebot3_common"/m) for m in meshes}
 require(len(set(a.arms))==len(a.arms),"duplicate arm")
 for name in a.arms:
  loaded=name.endswith("_loaded")
  arm=out/name;arm.mkdir();data,pose=scene(values,loaded,arm);sdf=arm/"scene.sdf";sdf.write_bytes(data)
  env=os.environ.copy();env["GZ_SIM_RESOURCE_PATH"]=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH","");env.update(GZ_PARTITION="i5_geometry_"+str(os.getpid())+"_"+name,LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(arm/"trace"))
  t=time.monotonic()
  with (arm/"launch.log").open("w") as log:
   p=subprocess.run(["gz","sim","-s","-r","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(sdf)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=65)
  r={"arm":name,"loaded":loaded,"exit_code":p.returncode,"process_wall_s":time.monotonic()-t,"scene_sha256":digest(sdf),"launch_sha256":digest(arm/"launch.log"),"initial_pose":pose}
  (arm/"terminal.json").write_text(json.dumps(r,indent=2))
  require(p.returncode==0,("gazebo exit",r))
  r.update(summarize(sorted(arm.glob("trace.*.csv")),a.steps))
  try:r["ecm"]=review_ecm(arm,loaded,a.steps)
  except Exception as exc:
   r["ecm_gate"]="HOLD";r["first_fault"]=str(exc)
   r["ecm_raw_sha256"]={p.name:digest(p) for p in arm.glob("ecm_*.tsv")}
   result["arms"].append(r);(out/"receipt.json").write_text(json.dumps(result,indent=2));raise
  r["ecm_gate"]="PASS_DIAGNOSTIC_ONLY"
  result["arms"].append(r);(out/"receipt.json").write_text(json.dumps(result,indent=2))
 print(json.dumps(result))
if __name__=="__main__":main()
