import collections,cProfile,hashlib,json,os,pathlib,pstats,sys,time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import SafetyInputState
from smartdish_e_arch_tf_inputs import LatestPoseTf,POSE_PREFIX
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
root,out=map(pathlib.Path,sys.argv[1:]);a=root/"session/architecture_shadow";prior=json.loads((out/"result.json").read_bytes())
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
sp=a/"raw/raw.spool";lib=root/"contact_projection/libsmartdish_perf_projection.so"
assert sha(sp)==prior["hashes"]["spool"] and sha(lib)==prior["hashes"]["projection"]
sources=json.loads((root/"session/static/contact_sources.json").read_bytes())
assert sha(root/"session/static/contact_sources.json")==prior["hashes"]["sources"]
rr=json.loads((a/"raw/native_receipt.json").read_bytes())
lo=183766056124530;hi=183981127891802
schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources}
schema.update({"/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry","/tf":"tf2_msgs/msg/TFMessage"})
for x in ("waffle_pi","smartdish_product_dish_00","smartdish_product_dish_01","smartdish_product_dish_02"):schema[POSE_PREFIX+x]="tf2_msgs/msg/TFMessage"
selected=[]
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if lo<=at<=hi and t in schema:
   assert typ==schema[t]
   if len(selected)<4096:selected.append((seq,t,b,at))
assert len(selected)==4096
rclpy.init()
pub=rclpy.create_node("p4_archive_source");sub=rclpy.create_node("p4_executor_probe")
ex=None
try:
 assert not sub.get_publishers_info_by_topic("/cmd_vel")
 state=SafetyInputState();proj=Projection(lib,prior["hashes"]["projection"])
 pose=LatestPoseTf.__new__(LatestPoseTf)
 pose.latest={};pose.previous={};pose.raw_tf={};pose.fault_counts={};pose.pose_callbacks={};pose.unmatched_pose_headers={}
 counts=collections.Counter();callback_ns=0
 pubs={};subs=[]
 def callback(m,t):
  global callback_ns
  z=time.thread_time_ns()
  at=time.monotonic()
  if t in sources:state.on_contact(proj.decode(m),t,sources[t],at)
  elif t=="/clock":state.on_clock(m,at)
  elif t=="/scan":state.on_scan(m,at)
  elif t=="/odom":state.on_odom(m,at)
  elif t=="/tf":pose.on_tf(m)
  else:pose.on_pose(t.removeprefix(POSE_PREFIX),m)
  counts[t]+=1;callback_ns+=time.thread_time_ns()-z
 for t,typ in schema.items():
  msg=get_message(typ);name="/p4_cost_isolated"+t
  pubs[t]=pub.create_publisher(msg,name,qos_profile_sensor_data)
  subs.append(sub.create_subscription(msg,name,lambda m,t=t:callback(m,t),qos_profile_sensor_data,raw=t in sources))
 ex=PersistentSafetyExecutor(sub)
 end=time.monotonic()+10
 while not all(p.get_subscription_count()==1 for p in pubs.values()):
  assert time.monotonic()<end,"MATCH_TIMEOUT";time.sleep(.02)
 # one outstanding record at a time, deterministic no-loss microbench; no product schedule.
 def arm(profile=False):
  global callback_ns
  counts.clear();callback_ns=0;spin=0;spin_ns=0;send_ns=0
  pr=cProfile.Profile(timer=time.thread_time) if profile else None
  w=time.monotonic_ns();c=time.thread_time_ns()
  if pr:pr.enable()
  for seq,t,b,at in selected:
   before=counts[t]
   z=time.thread_time_ns();pubs[t].publish(b);send_ns+=time.thread_time_ns()-z
   deadline=time.monotonic()+1
   while counts[t]==before:
    assert time.monotonic()<deadline,("DDS_DELIVERY_TIMEOUT",seq,t)
    z=time.thread_time_ns();ex.spin_once(timeout_sec=.02);spin_ns+=time.thread_time_ns()-z;spin+=1
   assert counts[t]==before+1
  if pr:pr.disable()
  assert counts==collections.Counter(t for _,t,_,_ in selected)
  result=dict(profiled=profile,records=len(selected),spin_calls=spin,thread_cpu_s=(time.thread_time_ns()-c)/1e9,wall_s=(time.monotonic_ns()-w)/1e9,spin_inclusive_cpu_s=spin_ns/1e9,callback_cpu_s=callback_ns/1e9,spin_excluding_callback_cpu_s=(spin_ns-callback_ns)/1e9,publish_cpu_s=send_ns/1e9,counts=dict(counts))
  if pr:
   result["top"]=[dict(file=os.path.basename(k[0]),line=k[1],function=k[2],calls=v[1],self_cpu_s=v[2],inclusive_cpu_s=v[3]) for k,v in sorted(pstats.Stats(pr).stats.items(),key=lambda kv:-kv[1][3])[:30]]
  return result
 # State counters from warm-up irrelevant to timing, but reset state and projection between arms.
 results=[]
 for profile in (False,False,True):
  state=SafetyInputState();proj=Projection(lib,prior["hashes"]["projection"])
  pose.latest={};pose.previous={};pose.raw_tf={};pose.fault_counts={};pose.pose_callbacks={};pose.unmatched_pose_headers={}
  results.append(arm(profile))
 result=dict(scope="ISOLATED_DDS_SERIAL_DELIVERY_NOT_PRODUCT_PROFILE",source_sha=prior["source_sha"],run_id=prior["run_id"],subscriptions=len(subs),publisher_count=len(pubs),selected_seq_first=selected[0][0],selected_seq_last=selected[-1][0],arms=results,namespace="/p4_cost_isolated",domain=231,motion_authorization="NONE",product_acceptance=False,limitations=["One outstanding message, no product rate, no concurrent publisher contention, no TF listener buffer duplicate subscriptions, no lifecycle service or timer. Captured CDR input, not live Safety Shadow delivery schedule.","Main thread CPU measured, includes instrumentation and callback; profile arm separate. Not a whole-system RTF estimate."])
 p=out/"dds_executor_result.json";p.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print("RESULT_SHA256",sha(p));print(json.dumps(result))
finally:
 if ex:ex.close()
 sub.destroy_node();pub.destroy_node();rclpy.shutdown()
