import collections,hashlib,json,pathlib,os,socket,subprocess,sys,threading,time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import SafetyInputState
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
from ingress_reader import Reader
root,out,binary=map(pathlib.Path,sys.argv[1:])
assert os.environ.get("ROS_DOMAIN_ID")=="231" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
a=root/"session/architecture_shadow";sp=a/"raw/raw.spool";lib=root/"contact_projection/libsmartdish_perf_projection.so";src=root/"session/static/contact_sources.json"
assert sha(sp)=="7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063"
assert sha(lib)=="9fd0c3d9461ef5168394e4730f8f24b597d15973a61af45f66e9eaa5674e648e"
assert sha(src)=="3407edf4d8023702d99dc2c7060a109d2b6c1951c3e20b7454001fbf53950aa9"
sources=json.loads(src.read_bytes());rr=json.loads((a/"raw/native_receipt.json").read_bytes())
schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources};schema.update({"/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry"})
topics=list(schema);types={t:get_message(v) for t,v in schema.items()};selected=[]
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if 183766056124530<=at<=183981127891802 and t in schema:
   assert typ==schema[t];selected.append((t,b,at))
   if len(selected)==4096:break
assert len(selected)==4096
expected=collections.defaultdict(list)
for t,b,_ in selected:expected[t].append(hashlib.sha256(b).hexdigest())
def norm(v):
 if isinstance(v,dict):return {k:norm(x) for k,x in v.items() if k not in ("at","scan_at","odom_at")}
 if isinstance(v,list):return [norm(x) for x in v]
 return v
rclpy.init();results=[]
try:
 for mode in ("A_python","B_native"):
  d=out/mode;d.mkdir();prefix="/p4_contract/"+mode
  pub=rclpy.create_node("p4_pub_"+mode);sub=None;ex=None;child=None;s=None;thread=None;log=None
  state=SafetyInputState();state.active=True;projection=Projection(lib,sha(lib));hashes=collections.defaultdict(list);errors=[];cpu=[0];count=[0];done=threading.Event();last=[0]
  def accept(t,b,at):
   if t in sources:state.on_contact(projection.decode(b),t,sources[t],at/1e9)
   else:getattr(state,"on_"+t[1:])(deserialize_message(b,types[t]),at/1e9)
   hashes[t].append(hashlib.sha256(b).hexdigest());count[0]+=1;last[0]=time.monotonic_ns()
  def worker():
   c=time.thread_time_ns()
   try:
    if mode=="A_python":
     while not done.is_set() and count[0]<len(selected):ex.spin_once(timeout_sec=.02)
    else:
     rd=Reader(123456789,topics,accept,state.fault)
     while not done.is_set() and count[0]<len(selected):
      b=s.recv(65536)
      if not b:break
      rd.feed(b,time.monotonic_ns())
     rd.finish(len(selected),child.wait(timeout=3))
   except Exception as e:errors.append(repr(e))
   finally:cpu[0]=(time.thread_time_ns()-c)/1e9
  try:
   pubs={t:pub.create_publisher(types[t],prefix+t,qos_profile_sensor_data) for t in topics}
   if mode=="A_python":
    sub=rclpy.create_node("p4_sensor_python")
    subs=[sub.create_subscription(types[t],prefix+t,lambda b,t=t:accept(t,b,time.monotonic_ns()),qos_profile_sensor_data,raw=True) for t in topics]
    ex=PersistentSafetyExecutor(sub)
   else:
    s,p=socket.socketpair();s.settimeout(2)
    args=[str(binary),str(p.fileno()),str(len(selected)),str(d/"ready"),str(d/"native.json"),"123456789"]
    for t in topics:args.extend([prefix+t,schema[t]])
    log=(d/"native.log").open("wb");child=subprocess.Popen(args,pass_fds=(p.fileno(),),stdout=log,stderr=log);p.close()
    end=time.monotonic()+10
    while not (d/"ready").exists():assert child.poll() is None and time.monotonic()<end;time.sleep(.02)
   end=time.monotonic()+10
   while not all(p.get_subscription_count()==1 for p in pubs.values()):assert time.monotonic()<end;time.sleep(.02)
   if s:s.sendall(b"S");assert s.recv(1)==b"R";time.sleep(.25)
   assert pub.count_publishers("/cmd_vel")==0
   thread=threading.Thread(target=worker);thread.start()
   w=time.monotonic_ns();origin=selected[0][2];sent=0
   for t,b,at in selected:
    delay=(w+at-origin-time.monotonic_ns())/1e9
    if delay>0:time.sleep(delay)
    pubs[t].publish(b);sent+=1
    if errors:break
   thread.join(timeout=4);done.set();thread.join(timeout=3)
   assert not thread.is_alive()
   native=json.loads((d/"native.json").read_text()) if child and (d/"native.json").exists() else None
   row=dict(mode=mode,sent=sent,received=count[0],per_topic_exact=dict(hashes)==dict(expected),errors=errors,reader_cpu_s=cpu[0],native=native,total_consumer_cpu_s=cpu[0]+(native["process_cpu_ns"]/1e9 if native and "process_cpu_ns" in native else 0),wall_to_last_accept_s=(last[0]-w)/1e9,state_sha256=hashlib.sha256(json.dumps(norm(state.snapshot()),sort_keys=True,allow_nan=False).encode()).hexdigest(),input_faults=state.snapshot()["input_faults"],contact_fault=state.snapshot()["contact"]["fault"])
   results.append(row);(d/"receipt.json").write_text(json.dumps(row,indent=2)+"\n");print(json.dumps(row),flush=True)
  finally:
   done.set()
   if s:s.close()
   if child and child.poll() is None:child.terminate();child.wait(timeout=4)
   if thread and thread.is_alive():thread.join(timeout=2)
   if log:log.close()
   if ex:ex.close()
   if sub:sub.destroy_node()
   pub.destroy_node()
finally:rclpy.shutdown()
a,b=results
complete=all(x["sent"]==x["received"]==len(selected) and x["per_topic_exact"] and not x["errors"] and not x["input_faults"] and not x["contact_fault"] for x in results) and a["state_sha256"]==b["state_sha256"]
res=dict(scope="ISOLATED_PACED_SENSOR_CONTACT_NOT_PRODUCT",source_records=len(selected),topic_count=len(topics),arms=results,complete=complete,cpu_reduction_pct=100*(1-b["total_consumer_cpu_s"]/a["total_consumer_cpu_s"]) if complete else None,product_acceptance=False,motion=False)
(out/"result.json").write_text(json.dumps(res,indent=2)+"\n");print(json.dumps(res),flush=True)
