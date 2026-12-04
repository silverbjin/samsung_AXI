import collections,hashlib,json,pathlib,os,sys,time,threading
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import SafetyInputState
from continuous_ingress import ContinuousIngress
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
root,out,binary=map(pathlib.Path,sys.argv[1:])
assert os.environ.get("ROS_DOMAIN_ID")=="231" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
a=root/"session/architecture_shadow";sp=a/"raw/raw.spool";lib=root/"contact_projection/libsmartdish_perf_projection.so";src=root/"session/static/contact_sources.json"
assert sha(sp)=="410d13091c6e3ca607246bb5363947f0be324be019a08c0465d6df48107b7a9e"
assert sha(lib)=="9fd0c3d9461ef5168394e4730f8f24b597d15973a61af45f66e9eaa5674e648e"
assert sha(src)=="3407edf4d8023702d99dc2c7060a109d2b6c1951c3e20b7454001fbf53950aa9"
rr=json.loads((a/"raw/native_receipt.json").read_text());assert rr["written"]==24007 and rr["complete"] and not rr["dropped"]
sources=json.loads(src.read_text());schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources};schema.update({"/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry"})
types={t:get_message(v) for t,v in schema.items()};selected=[]
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if 1068250939209<=at<=1083236231659 and t in schema:
   assert typ==schema[t];selected.append((t,b,at))
assert len(selected)==14823
hybrid=os.environ.get("SMARTDISH_P4_DIAGNOSTIC_PYTHON_CLOCK")=="1"
prefix="/p4_contract/route_fault";topics={prefix+t:v for t,v in schema.items() if not hybrid or t!="/clock"}
state=SafetyInputState();state.active=True;projection=Projection(lib,sha(lib));expected=collections.defaultdict(list);actual=collections.defaultdict(list)
for t,b,_ in selected:expected[t].append(hashlib.sha256(b).hexdigest())
def accept(full,b,at):
 t=full[len(prefix):]
 if t in sources:state.on_contact(projection.decode(b),t,sources[t],at/1e9)
 else:getattr(state,"on_"+t[1:])(deserialize_message(b,types[t]),at/1e9)
 actual[t].append(hashlib.sha256(b).hexdigest())
rclpy.init();node=rclpy.create_node("p4_targeted_source_replay");ing=None;sent=collections.Counter();errors=[];stop=threading.Event();thread=None;clock_node=None;ex=None
try:
 pubs={t:node.create_publisher(types[t],prefix+t,qos_profile_sensor_data) for t in schema}
 if hybrid:
  clock_node=rclpy.create_node("p4_hybrid_clock")
  clock_sub=clock_node.create_subscription(types["/clock"],prefix+"/clock",lambda raw:accept(prefix+"/clock",raw,time.monotonic_ns()),qos_profile_sensor_data,raw=True)
  ex=PersistentSafetyExecutor(clock_node)
 ing=ContinuousIngress(binary,topics,234567894,out,accept,state.fault)
 end=time.monotonic()+10
 while not (out/"ready").exists() or not all(p.get_subscription_count()==1 for p in pubs.values()):
  assert ing.child.poll() is None and time.monotonic()<end;time.sleep(.02)
 ing.start();time.sleep(.25);assert node.count_publishers("/cmd_vel")==0
 def publish():
  w=time.monotonic_ns();origin=selected[0][2]
  try:
   for t,b,at in selected:
    if stop.is_set():break
    delay=(w+at-origin-time.monotonic_ns())/1e9
    if delay>0:time.sleep(delay)
    pubs[t].publish(b);sent[t]+=1
  except Exception as e:errors.append(repr(e))
 thread=threading.Thread(target=publish);thread.start();end=time.monotonic()+25
 try:
  while thread.is_alive() or sum(len(x) for x in actual.values())<sum(sent.values()):
   if ex:ex.spin_once(timeout_sec=0)
   ing.drain()
   if time.monotonic()>end:raise TimeoutError("REPLAY_RECEIPT_TIMEOUT")
   time.sleep(.001)
  ing.close(len(selected)-len(expected["/clock"]) if hybrid else len(selected))
 except Exception as e:
  errors.append(repr(e))
  if ing.reader.fault is None and ing.child.poll() is None:
   try:ing.close(None)
   except Exception as close_error:errors.append(repr(close_error))
 finally:
  stop.set();thread.join(3)
  native=json.loads((out/"native.json").read_text()) if (out/"native.json").exists() else None
  result=dict(scope="ISOLATED_ORIGINAL_FAILED_ROUTE_WINDOW_NOT_PRODUCT",source_records=len(selected),sent=dict(sent),accepted={t:len(x) for t,x in actual.items()},per_topic_exact=dict(actual)==dict(expected),native=native,native_log=(out/"native.log").read_text(),errors=errors,input_faults=state.snapshot()["input_faults"],pump_high_water=ing.pump.high_water if ing.pump else None,diagnostic_batch=os.environ.get("SMARTDISH_P4_DIAGNOSTIC_BATCH")=="1",python_clock=hybrid,product_acceptance=False,motion=False)
  (out/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
finally:
 if ing:ing.abort()
 if ex:ex.close()
 if clock_node:clock_node.destroy_node()
 node.destroy_node();rclpy.shutdown()
if errors or not result["per_topic_exact"]:raise SystemExit(2)
