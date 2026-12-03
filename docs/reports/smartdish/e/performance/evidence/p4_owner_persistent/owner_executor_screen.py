import collections,hashlib,json,os,pathlib,sys,time
from types import SimpleNamespace
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
from smartdish_a04_motion import Witness
from smartdish_robot.product_runtime import ProductRuntime
from smartdish_robot.product_physics import PhysicalOperations,POSE_PREFIX,ROBOT,DISH_NAMES
root,out=map(pathlib.Path,sys.argv[1:]);a=root/"session/architecture_shadow"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
sp=a/"raw/raw.spool";src=root/"session/static/contact_sources.json";geom=root/"session/static/geometry.json"
assert sha(sp)=="7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063"
assert sha(src)=="3407edf4d8023702d99dc2c7060a109d2b6c1951c3e20b7454001fbf53950aa9"
assert sha(geom)=="5c2411cb0ac0c16c99ab3ba6cf303ecf442ae03a40365a26ab76acbc4308e909"
sources=json.loads(src.read_bytes());geometry=json.loads(geom.read_bytes());rr=json.loads((a/"raw/native_receipt.json").read_bytes())
schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources}
schema.update({"/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry"})
for n in (ROBOT,*DISH_NAMES):schema[POSE_PREFIX+n]="tf2_msgs/msg/TFMessage"
types={t:get_message(typ) for t,typ in schema.items()};selected=[]
lo,hi=183766056124530,183981127891802
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if lo<=at<=hi and t in schema and len(selected)<8192:
   assert typ==schema[t];selected.append((seq,t,b,at))
assert len(selected)==8192 and sha(sp)==rr["spool_sha256"]
expected=collections.Counter(t for _,t,_,_ in selected)
os.environ.pop("SMARTDISH_E_PERF_POSE_BRACKET",None)
rclpy.init();arms=[]
try:
 for idx,mode in enumerate("ABBA",1):
  d=out/f"arm{idx}_{mode}";d.mkdir()
  prefix=f"/p4_owner_exec/arm{idx}_{mode}"
  pub=rclpy.create_node(f"p4_owner_pub_{idx}");node=rclpy.create_node(f"p4_owner_sub_{idx}");ex=None;w=None
  counts=collections.Counter();callback_ns=[0];seen=[];pubs={}
  class ScopedNode:
   def create_subscription(self,typ,topic,cb,qos):
    def callback(msg):
     z=time.thread_time_ns();cb(msg);callback_ns[0]+=time.thread_time_ns()-z
     counts[topic]+=1;seen.append(topic)
    return node.create_subscription(typ,prefix+topic,callback,qos)
   def destroy_subscription(self,s):return node.destroy_subscription(s)
  proxy=ScopedNode()
  rt=ProductRuntime.__new__(ProductRuntime);rt.clock=collections.deque(maxlen=4096);rt.clock_fault=False;rt.odom_xy=None;rt.odom_n=0;rt.odom_at=None;rt.scan_n=0;rt.scan_at=None;rt.motion=None
  try:
   assert not pub.get_publishers_info_by_topic("/cmd_vel")
   for t in schema:pubs[t]=pub.create_publisher(types[t],prefix+t,qos_profile_sensor_data)
   w=Witness(proxy,d,None,geometry,sources,None,{},rt.clock);w.phase="TO_RETURN";w.active=True
   subs=[proxy.create_subscription(types[t],t,cb,qos_profile_sensor_data) for t,cb in (("/clock",rt.on_clock),("/odom",rt.on_odom),("/scan",rt.on_scan))]
   end=time.monotonic()+10
   while not all(p.get_subscription_count()==1 for p in pubs.values()):
    assert time.monotonic()<end,"MATCH_TIMEOUT";time.sleep(.02)
   if mode=="B":ex=PersistentSafetyExecutor(node)
   global_ex=rclpy.get_global_executor()
   assert node in ex.executor.get_nodes() if ex else node not in global_ex.get_nodes()
   spin_cpu=0;send_cpu=0;spins=0;start=time.monotonic_ns();proc0=time.process_time_ns()
   for seq,t,b,at in selected:
    before=len(seen);z=time.thread_time_ns();pubs[t].publish(b);send_cpu+=time.thread_time_ns()-z
    deadline=time.monotonic()+1
    while len(seen)==before:
     assert time.monotonic()<deadline,("DELIVERY_TIMEOUT",seq,t)
     z=time.thread_time_ns()
     if ex:ex.spin_once(timeout_sec=.05)
     else:rclpy.spin_once(node,timeout_sec=.05)
     spin_cpu+=time.thread_time_ns()-z;spins+=1
    assert len(seen)==before+1 and seen[-1]==t
   proc=(time.process_time_ns()-proc0)/1e9;wall=(time.monotonic_ns()-start)/1e9
   assert counts==expected and seen==[x[1] for x in selected]
   if ex:assert node in ex.executor.get_nodes() and node not in global_ex.get_nodes()
   else:assert node not in global_ex.get_nodes()
   raw={k:{key:v for key,v in val.items() if key!="steady_s"} for k,val in w.raw.items()}
   bad=w.bad
   wr=w.close();w=None
   logical=dict(raw=raw,witness=wr,contact_sha256=sha(d/"contacts.jsonl"),clock=list(rt.clock),clock_fault=rt.clock_fault,odom_xy=rt.odom_xy,odom_n=rt.odom_n,scan_n=rt.scan_n,bad=bad)
   h=hashlib.sha256(json.dumps(logical,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()
   if ex:
    ex.close();assert node not in ex.executor.get_nodes();ex.close()
    try:ex.spin_once(timeout_sec=0)
    except RuntimeError as e:assert str(e)=="ARCH_SAFETY_EXECUTOR_CLOSED"
    else:raise AssertionError("closed spin admitted")
   row=dict(arm=f"arm{idx}_{mode}",mode=mode,records=len(seen),counts=dict(counts),spins=spins,spin_cpu_s=spin_cpu/1e9,callback_cpu_s=callback_ns[0]/1e9,publisher_cpu_s=send_cpu/1e9,process_cpu_s=proc,wall_s=wall,state_sha256=h,contact_sha256=logical["contact_sha256"],contact_rows=sum(1 for _ in (d/"contacts.jsonl").open()),witness_bad=bad,clock_fault=rt.clock_fault,node_detached=True)
   (d/"receipt.json").write_text(json.dumps(row,sort_keys=True,indent=2)+"\n");arms.append(row);print("ARM",json.dumps(row),flush=True)
  finally:
   if w:w.close()
   if ex:ex.close()
   node.destroy_node();pub.destroy_node()
 assert len({x["state_sha256"] for x in arms})==1
 # Actual ROS ownership conflict: a temporary second executor can steal a node.
 # Isolated no-subscription node; never use two spin threads.
 node=rclpy.create_node("p4_owner_ownership_probe")
 ex=PersistentSafetyExecutor(node)
 try:
  g=rclpy.get_global_executor()
  assert node in ex.executor.get_nodes()
  rclpy.spin_once(node,timeout_sec=0)
  ownership=dict(persistent_membership_after_legacy_spin=node in ex.executor.get_nodes(),global_membership_after_legacy_spin=node in g.get_nodes(),node_executor_is_persistent=node.executor is ex.executor)
 finally:ex.close();node.destroy_node()
 result=dict(scope="ACTUAL_OWNER_TYPED_CALLBACK_PERSISTENT_EXECUTOR_ABBA_NOT_PRODUCT",source_sha=rr["source_sha"],run_id=rr["run_id"],archive_spool_sha256=sha(sp),source_rows=rr["written"],records_per_arm=len(selected),subscriptions=len(schema),first_seq=selected[0][0],last_seq=selected[-1][0],arms=arms,normalized_state_equal=True,ownership_probe=ownership,product_acceptance=False,motion_authorization="NONE",limitations=["Actual Witness typed Contact/Pose callbacks and ProductRuntime on_clock/on_odom/on_scan; no full ProductRuntime construction, physical attach, nav action, timer/service, duplicated product subscriptions, TF ingress or active safety loop. No raw byte comparison after typed decode. Sequential one outstanding CDR, not full live pacing. Actual callback monotonic receive times excluded from deterministic state digest. Process CPU includes sender and DDS threads. No actual RTF inference."])
 p=out/"result.json";p.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print("RESULT_SHA256",sha(p));print("OWNERSHIP",ownership)
finally:rclpy.shutdown()
