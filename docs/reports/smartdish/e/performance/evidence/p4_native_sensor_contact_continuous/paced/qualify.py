import collections,hashlib,json,pathlib,os,sys,time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import SafetyInputState
from continuous_ingress import ContinuousIngress
from ingress_reader import IngressFault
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
types={t:get_message(v) for t,v in schema.items()};selected=[]
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if 183766056124530<=at<=183981127891802 and t in schema:
   assert typ==schema[t];selected.append((t,b,at))
   if len(selected)==512:break
assert len(selected)==512
prefix="/p4_contract/continuous";topics={prefix+t:v for t,v in schema.items()}
state=SafetyInputState();state.active=True;projection=Projection(lib,sha(lib))
expected=collections.defaultdict(list);actual=collections.defaultdict(list)
for t,b,_ in selected:expected[t].append(hashlib.sha256(b).hexdigest())
def accept(full,b,at):
 t=full[len(prefix):]
 if t in sources:state.on_contact(projection.decode(b),t,sources[t],at/1e9)
 else:getattr(state,"on_"+t[1:])(deserialize_message(b,types[t]),at/1e9)
 actual[t].append(hashlib.sha256(b).hexdigest())
rclpy.init();node=rclpy.create_node("p4_continuous_qualifier");ing=None
try:
 pubs={t:node.create_publisher(types[t],prefix+t,qos_profile_sensor_data) for t in schema}
 d=out/"nominal";d.mkdir();ing=ContinuousIngress(binary,topics,234567891,d,accept,state.fault)
 end=time.monotonic()+10
 while not (d/"ready").exists() or not all(p.get_subscription_count()==1 for p in pubs.values()):
  assert ing.child.poll() is None and time.monotonic()<end;time.sleep(.02)
 ing.start();assert node.count_publishers("/cmd_vel")==0
 time.sleep(.25)
 origin=selected[0][2];w=time.monotonic_ns()
 for t,b,at in selected:
  until=w+at-origin
  while time.monotonic_ns()<until:
   ing.drain();time.sleep(min(.0002,max(0,(until-time.monotonic_ns())/1e9)))
  pubs[t].publish(b);ing.drain()
 end=time.monotonic()+3
 while ing.reader.sequence<len(selected):
  ing.drain()
  if time.monotonic()>=end:
   (out/"partial.json").write_text(json.dumps(dict(expected=len(selected),accepted=ing.reader.sequence,fault=ing.reader.fault)))
   raise RuntimeError("PACED_RECEIPT_TIMEOUT")
  time.sleep(.001)
 ing.close(len(selected));ing=None
 assert dict(actual)==dict(expected)
 snap=state.snapshot();assert not snap["input_faults"] and not snap["contact"]["fault"]
 native=json.loads((d/"native.json").read_text());assert native["committed"]==512 and native["status"]=="COMPLETE"
 # Actual child termination must latch a transport fault without any incoming frame.
 d2=out/"child_exit";d2.mkdir();fault_state=SafetyInputState()
 ing=ContinuousIngress(binary,topics,234567892,d2,lambda *_:None,fault_state.fault)
 end=time.monotonic()+10
 while not (d2/"ready").exists():
  assert ing.child.poll() is None and time.monotonic()<end;time.sleep(.02)
 ing.start();ing.child.terminate();ing.child.wait(timeout=3)
 try:ing.drain();raise AssertionError("missing child fault")
 except IngressFault:pass
 assert "ARCH_NATIVE_INGRESS_CHILD_EXIT" in fault_state.snapshot()["input_faults"]
 ing.abort();ing=None
 result=dict(scope="CONTINUOUS_NO_MOTION_ISOLATED",records=512,topics=len(topics),per_topic_exact=True,native=native,child_exit_fault=fault_state.snapshot()["input_faults"],product_acceptance=False,motion=False)
 (out/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
finally:
 if ing:ing.abort()
 node.destroy_node();rclpy.shutdown()
