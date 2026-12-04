import collections,hashlib,json,os,pathlib,socket,struct,subprocess,sys,time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import SafetyInputState
from smartdish_e_arch_tf_inputs import LatestPoseTf,POSE_PREFIX
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
root,out=map(pathlib.Path,sys.argv[1:]);a=root/"session/architecture_shadow"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
sp=a/"raw/raw.spool";lib=root/"contact_projection/libsmartdish_perf_projection.so"
assert sha(sp)=="7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063"
assert sha(lib)=="9fd0c3d9461ef5168394e4730f8f24b597d15973a61af45f66e9eaa5674e648e"
sourcefile=root/"session/static/contact_sources.json";assert sha(sourcefile)=="3407edf4d8023702d99dc2c7060a109d2b6c1951c3e20b7454001fbf53950aa9"
sources=json.loads(sourcefile.read_bytes());rr=json.loads((a/"raw/native_receipt.json").read_bytes())
schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources}
schema.update({"/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry","/tf":"tf2_msgs/msg/TFMessage"})
for n in ("waffle_pi","smartdish_product_dish_00","smartdish_product_dish_01","smartdish_product_dish_02"):schema[POSE_PREFIX+n]="tf2_msgs/msg/TFMessage"
topics=list(schema);types={t:get_message(typ) for t,typ in schema.items()}
lo,hi=183766056124530,183981127891802;selected=[]
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if lo<=at<=hi and t in schema and len(selected)<4096:
   assert typ==schema[t];selected.append((seq,t,b,at))
assert len(selected)==4096 and sha(sp)==rr["spool_sha256"]
expected=collections.Counter(t for _,t,_,_ in selected)
def exact(s,n):
 b=bytearray()
 while len(b)<n:
  q=s.recv(n-len(b));assert q,"EOF";b.extend(q)
 return bytes(b)
def strip_times(x):
 if isinstance(x,dict):return {k:strip_times(v) for k,v in x.items() if k not in ("steady_s","receive_steady_s")}
 if isinstance(x,list):return [strip_times(v) for v in x]
 return x
class Consumer:
 def __init__(self):
  self.state=SafetyInputState();self.state.active=True;self.proj=Projection(lib,sha(lib));self.pose=LatestPoseTf.__new__(LatestPoseTf)
  self.pose.latest={};self.pose.previous={};self.pose.raw_tf={};self.pose.fault_counts={};self.pose.pose_callbacks={};self.pose.unmatched_pose_headers={}
  self.n=0;self.counts=collections.Counter();self.last=0;self.digest=hashlib.sha256();self.cpu=0;self.max_age=0;self.ages=[]
 def accept(self,t,b,at):
  start=time.thread_time_ns();now=time.monotonic_ns();seq,et,eb,origin=selected[self.n]
  assert t==et and b==eb and at>=self.last and 0<=now-at<1_000_000_000,("delivery",self.n,t,et)
  self.last=at;self.ages.append(now-at);self.digest.update(struct.pack("<Q",seq)+t.encode()+b)
  if t in sources:self.state.on_contact(self.proj.decode(b),t,sources[t],origin/1e9)
  else:
   m=deserialize_message(b,types[t])
   if t=="/clock":self.state.on_clock(m,origin/1e9)
   elif t=="/scan":self.state.on_scan(m,origin/1e9)
   elif t=="/odom":self.state.on_odom(m,origin/1e9)
   elif t=="/tf":self.pose.on_tf(m)
   else:self.pose.on_pose(t.removeprefix(POSE_PREFIX),m)
  self.n+=1;self.counts[t]+=1;self.cpu+=time.thread_time_ns()-start
 def receipt(self):
  assert self.n==4096 and self.counts==expected
  state=self.state.snapshot();pose=strip_times(dict(latest=self.pose.latest,previous=self.pose.previous,raw_tf=self.pose.raw_tf,fault_counts=self.pose.fault_counts,pose_callbacks=self.pose.pose_callbacks,unmatched_pose_headers=self.pose.unmatched_pose_headers))
  logical=json.dumps(dict(state=state,pose=pose),sort_keys=True,allow_nan=False,separators=(",",":")).encode()
  return dict(records=self.n,counts=dict(self.counts),input_sha256=self.digest.hexdigest(),state_sha256=hashlib.sha256(logical).hexdigest(),state_faults=state["input_faults"],contact_fault=state["contact"]["fault"],pose_faults=pose["fault_counts"],consumer_cpu_s=self.cpu/1e9,receipt_to_consumer_max_ms=max(self.ages)/1e6,receipt_to_consumer_p99_ms=sorted(self.ages)[int(.99*len(self.ages))]/1e6)
rclpy.init();arms=[json.loads((out/"first_python_valid_receipt.json").read_bytes())]
try:
 for idx,mode in list(enumerate("ABBA",1))[1:]:
  name=f"arm{idx}_{mode}";dir=out/name;dir.mkdir()
  pub=rclpy.create_node("p4_native_cost_pub_"+str(idx));sub=None;ex=None;child=None;parent=None;log=None
  c=Consumer();pubs={};subs=[]
  namespace="/p4_native_cost/"+name
  try:
   assert not pub.get_publishers_info_by_topic("/cmd_vel")
   for t in topics:pubs[t]=pub.create_publisher(types[t],namespace+t,qos_profile_sensor_data)
   if mode=="A":
    sub=rclpy.create_node("p4_python_cost_sub_"+str(idx))
    for t in topics:subs.append(sub.create_subscription(types[t],namespace+t,lambda b,t=t:c.accept(t,b,time.monotonic_ns()),qos_profile_sensor_data,raw=True))
    ex=PersistentSafetyExecutor(sub)
   else:
    parent,peer=socket.socketpair();parent.settimeout(2)
    args=[str(out/"build/p4_native_ingress"),str(peer.fileno()),"4096",str(dir/"ready"),str(dir/"native.json")]
    for t in topics:args.extend([namespace+t,schema[t]])
    log=(dir/"native.log").open("wb");child=subprocess.Popen(args,pass_fds=(peer.fileno(),),stdout=log,stderr=log);peer.close()
    end=time.monotonic()+10
    while not (dir/"ready").exists():assert child.poll() is None and time.monotonic()<end,"native ready";time.sleep(.02)
   end=time.monotonic()+10
   while not all(p.get_subscription_count()==1 for p in pubs.values()):assert time.monotonic()<end,"DDS match";time.sleep(.02)
   if parent:
    parent.sendall(b"S");assert exact(parent,1)==b"R";time.sleep(.25)
   spin_ns=0;send_ns=0;recv_ns=0;spins=0;w=time.monotonic_ns()
   for seq,t,b,at in selected:
    before=c.n;z=time.thread_time_ns();pubs[t].publish(b);send_ns+=time.thread_time_ns()-z
    if mode=="A":
     deadline=time.monotonic()+1
     while c.n==before:
      assert time.monotonic()<deadline,"python delivery timeout"
      z=time.thread_time_ns();ex.spin_once(timeout_sec=.02);spin_ns+=time.thread_time_ns()-z;spins+=1
    else:
     z=time.thread_time_ns()
     try:ix,n,received,length=struct.unpack("<IQQI",exact(parent,24))
     except TimeoutError:raise RuntimeError(("NATIVE_DELIVERY_TIMEOUT",before,seq,t))
     assert 0<=ix<len(topics) and n==before+1 and 4<=length<=2000000
     raw=exact(parent,length);recv_ns+=time.thread_time_ns()-z;c.accept(topics[ix],raw,received)
    assert c.n==before+1
   wall=(time.monotonic_ns()-w)/1e9
   rec=c.receipt()
   if child:
    assert child.wait(timeout=10)==0
    native=json.loads((dir/"native.json").read_bytes());assert native["received"]==4096
    cost=native["thread_cpu_ns"]/1e9+recv_ns/1e9+rec["consumer_cpu_s"]
   else:native=None;cost=spin_ns/1e9
   row=dict(arm=name,mode=mode,receiver_plus_consumer_main_cpu_s=cost,python_spin_cpu_s=spin_ns/1e9,python_spin_calls=spins,python_bridge_receive_cpu_s=recv_ns/1e9,publisher_cpu_s=send_ns/1e9,wall_s=wall,native=native,**rec)
   arms.append(row);print("ARM",json.dumps(row),flush=True)
  finally:
   if parent:parent.close()
   if child and child.poll() is None:
    child.terminate()
    try:child.wait(timeout=5)
    except subprocess.TimeoutExpired:child.kill();child.wait(timeout=3)
   if log:log.close()
   if ex:ex.close()
   if sub:sub.destroy_node()
   pub.destroy_node()
 assert len({r["input_sha256"] for r in arms})==1 and len({r["state_sha256"] for r in arms})==1
 result=dict(scope="ACTUAL_ISOLATED_DDS_RAW_INGRESS_ABBA_NOT_PRODUCT",source_sha=rr["source_sha"],run_id=rr["run_id"],archive_spool_sha256=sha(sp),native_binary_sha256=sha(out/"build/p4_native_ingress"),native_source_sha256=sha(out/"native_ingress.cpp"),records_per_arm=len(selected),subscriptions=len(topics),first_seq=selected[0][0],last_seq=selected[-1][0],arms=arms,raw_bytes_and_order_equal=True,normalized_callback_state_equal=True,product_acceptance=False,motion_authorization="NONE",limitations=["A uses raw subscriptions for all topics, deserializes non-Contact in callback rather than rclpy typed take; B uses same downstream Python functions via bounded one-outstanding Unix stream. Original source timestamp used for deterministic state; actual receipt monotonic checked separately. Pose receive times excluded from equality. No actual full snapshot/registration/TF buffer/CM/lifecycle/timer or QoS fault-event parity. Single message pacing not product load. CPU is receiver main thread plus bridge consumer, excludes DDS background and sender. No live RTF extrapolation."])
 p=out/"result.json";p.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print("RESULT_SHA256",sha(p))
finally:rclpy.shutdown()
