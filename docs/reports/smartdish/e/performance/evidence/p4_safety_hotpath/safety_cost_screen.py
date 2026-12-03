import collections,cProfile,gzip,hashlib,io,json,math,os,pathlib,pstats,sys,time
from smartdish_e_arch_safety_shadow import evaluate
from smartdish_e_arch_safety_inputs import SafetyInputState
from smartdish_e_arch_registration_shadow import exact_pair,RegistrationWindow
from smartdish_e_arch_fault_latch import FaultLatch
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_tf_inputs import LatestPoseTf,POSE_PREFIX
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from copy import deepcopy
from collections import Counter
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);source=sys.argv[3];run=sys.argv[4]
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
manifest={x.split(None,1)[1].lstrip("*").removeprefix("./"):x.split()[0] for x in (root/"SHA256SUMS").read_text().splitlines()}
def verified(rel):
 p=root/rel; h=sha(p);assert manifest[rel]==h,(rel,h);return p,h
a="session/architecture_shadow/"
paths={k:verified(v) for k,v in {
 "history":a+"safety/history.jsonl.gz","writer":a+"safety/writer_receipt.json","spool":a+"raw/raw.spool","raw_receipt":a+"raw/native_receipt.json",
 "geometry":"session/static/geometry.json","sources":"session/static/contact_sources.json","config":a+"safety_config.json","projection":"contact_projection/libsmartdish_perf_projection.so"}.items()}
def js(k):return json.loads(paths[k][0].read_bytes())
wr=js("writer"); rr=js("raw_receipt"); cfg=js("config"); geom=js("geometry"); sources=js("sources")
assert wr["complete"] and wr["dropped"]==0 and rr["complete"] and rr["dropped"]==0 and rr["spool_sha256"]==paths["spool"][1]
assert cfg["source_sha"]==source and cfg["run_id"]==run and cfg["geometry_sha256"]==paths["geometry"][1] and cfg["contact_sources_sha256"]==paths["sources"][1] and cfg["contact_projection"]["library_sha256"]==paths["projection"][1]
assert cfg["contact_projection"]["registration_retry"]=="DISABLED"
lo=183766056124530;hi=183981127891802
rows=[]; h=hashlib.sha256(); n=0
with gzip.open(paths["history"][0],"rb") as f:
 for line in f:
  h.update(line);x=json.loads(line);n+=1
  assert x["health_seq"]==n and x["source_sha"]==source and x["run_id"]==run
  if lo<=round(x["steady_s"]*1e9)<=hi and (x["identity"] or {}).get("leg")=="TO_RETURN":rows.append((x,line))
assert n==wr["written"] and h.hexdigest()==wr["logical_sha256"] and rows
times=collections.defaultdict(lambda:[0,0])
def timed(name,fn,*args,**kwargs):
 t=time.process_time_ns();v=fn(*args,**kwargs);times[name][0]+=time.process_time_ns()-t;times[name][1]+=1;return v
def threadtimed(name,fn,*args,**kwargs):
 t=time.thread_time_ns();v=fn(*args,**kwargs);times[name][0]+=time.thread_time_ns()-t;times[name][1]+=1;return v
extra={"ARCH_REQUIRED_SENSOR_INPUT_HEALTH","ARCH_SAFETY_IDENTITY","ARCH_CONTACT_GRAPH"}
parity=0;lat=FaultLatch();reg=None;reg_match=0;reg_status=Counter();reg_diff=Counter()
for x,line in rows:
 v=timed("evaluate",evaluate,x["inputs"],geom,x["steady_s"])
 expected={k:y for k,y in x["verdict"]["checks"].items() if k not in extra}
 assert v["checks"]==expected,("evaluate parity",x["health_seq"])
 parity+=1
 if reg is None:reg=RegistrationWindow(x["identity"],retry_original_pairs=False)
 got=timed("RegistrationWindow.observe",reg.observe,x["identity"],x["pose_tf"],x["steady_s"])
 if got==x["registration_candidate"]:reg_match+=1
 else:reg_diff[(got["status"],x["registration_candidate"]["status"])]+=1
 reg_status[got["status"]]+=1
 timed("FaultLatch.observe",lat.observe,x)
 timed("FaultLatch.fields",lat.fields)
# Exact recorded state snapshot output (state itself reconstructed outside measured call).
for x,line in rows:
 i=x["inputs"];st=SafetyInputState()
 st.values={name:i[name+"_observation"] for name in ("scan","odom","clock") if i[name+"_observation"] is not None}
 st.faults=i["input_faults"];st.counts=Counter(i["callback_counts"]);c=i["contact"]
 st.contact_seen=c["seen"];st.contact_at=c["at"];st.contact_fault=c["fault"];st.contact_counts=Counter(c["counts"]);st.contact_categories=Counter(c["categories"])
 v=timed("SafetyInputState.snapshot",st.snapshot)
 assert all(v[k]==i[k] for k in v),("state snapshot parity",x["health_seq"])
# Existing writer operations, no queue or pacing; output logical bytes verified.
digest=hashlib.sha256();dest=out/"writer_replay.gz"
with dest.open("xb") as base:
 with gzip.GzipFile(fileobj=base,mode="wb",compresslevel=1,mtime=0) as z:
  for x,line in rows:
   b=timed("writer.json_encode",lambda r:(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n").encode(),x)
   assert b==line
   timed("writer.gzip_write",z.write,b);timed("writer.digest_update",digest.update,b)
  timed("writer.gzip_flush",z.flush)
 base.flush();os.fsync(base.fileno())
with gzip.open(dest,"rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==digest.hexdigest()
dest.unlink()
# Raw recorder replay, NOT exact Safety Shadow subscription delivery. Native library from original run.
projection=Projection(paths["projection"][0],paths["projection"][1]);state=SafetyInputState()
pose=LatestPoseTf.__new__(LatestPoseTf)
pose.latest={};pose.previous={};pose.raw_tf={};pose.fault_counts={};pose.pose_callbacks={};pose.unmatched_pose_headers={}
types={};selected=Counter();all_rows=0
with paths["spool"][0].open("rb") as f:
 for seq,topic,typ,raw,at in records(f,rr["written"]):
  all_rows+=1
  if not lo<=at<=hi:continue
  if topic in sources:
   m=timed("Projection.decode",projection.decode,raw);timed("SafetyInputState.on_contact",state.on_contact,m,topic,sources[topic],at/1e9)
  elif topic in ("/clock","/scan","/odom","/tf") or topic.startswith(POSE_PREFIX):
   if typ not in types:types[typ]=get_message(typ)
   m=timed("deserialize:"+topic,deserialize_message,raw,types[typ])
   if topic=="/clock":timed("SafetyInputState.on_clock",state.on_clock,m,at/1e9)
   elif topic=="/scan":timed("SafetyInputState.on_scan",state.on_scan,m,at/1e9)
   elif topic=="/odom":timed("SafetyInputState.on_odom",state.on_odom,m,at/1e9)
   elif topic=="/tf":timed("LatestPoseTf.on_tf",pose.on_tf,m)
   else:timed("LatestPoseTf.on_pose",pose.on_pose,topic.removeprefix(POSE_PREFIX),m)
  else:continue
  selected[topic]+=1
assert all_rows==rr["written"] and sha(paths["spool"][0])==rr["spool_sha256"]
# Separate instrumented call hierarchy, not added to uninstrumented CPU time.
pr=cProfile.Profile(timer=time.process_time);pr.enable()
for x,line in rows:evaluate(x["inputs"],geom,x["steady_s"])
pr.disable();ps=pstats.Stats(pr)
top=[]
for (file,ln,fn),(cc,nc,tt,ct,callers) in sorted(ps.stats.items(),key=lambda kv:-kv[1][3])[:20]:
 top.append(dict(file=os.path.basename(file),line=ln,function=fn,calls=nc,self_cpu_s=tt,inclusive_cpu_s=ct))
res=dict(scope="OFFLINE_ACTUAL_EVIDENCE_FUNCTION_COST_NOT_LIVE_PROFILE",source_sha=source,run_id=run,hashes={k:v[1] for k,v in paths.items()},history_rows=n,loaded_snapshot_rows=len(rows),evaluation_parity=parity,state_snapshot_parity=len(rows),writer_logical_parity=len(rows),writer_logical_sha256=digest.hexdigest(),registration_exact_match=reg_match,registration_mismatch={str(k):v for k,v in reg_diff.items()},registration_status=dict(reg_status),raw_spool_rows=all_rows,raw_selected_counts=dict(selected),timing={k:dict(cpu_s=v[0]/1e9,calls=v[1],mean_us=v[0]/v[1]/1000) for k,v in times.items()},evaluate_profile_top=top,limitations=["Original history inputs, exact evaluator result check; state reconstructed from logged inputs; registration replay starts at loaded window, not seeded live handoff.","Raw recorder subscription differs from safety subscription. Sequential offline callback replay; on_pose/on_tf use replay monotonic timestamps; state not compared to live.","No DDS executor waitset, real graph lookup, live TF buffer probe, socket, concurrent queue, or thread contention measured. CPU times not whole-system RTF."],product_acceptance=False,motion_authorization="NONE")
p=out/"result.json";p.write_text(json.dumps(res,indent=2,sort_keys=True,allow_nan=False)+"\n");print("RESULT_SHA256",sha(p));print(json.dumps(res,allow_nan=False))
