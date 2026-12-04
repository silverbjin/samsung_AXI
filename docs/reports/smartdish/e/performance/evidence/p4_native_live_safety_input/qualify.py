import collections,hashlib,json,pathlib,os,sys,time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import LiveSafetyInputs,SafetyInputState
root,out,binary=map(pathlib.Path,sys.argv[1:])
assert os.environ.get("ROS_DOMAIN_ID")=="231" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
a=root/"session/architecture_shadow";sp=a/"raw/raw.spool";lib=root/"contact_projection/libsmartdish_perf_projection.so";src=root/"session/static/contact_sources.json"
assert sha(sp)=="7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063"
assert sha(lib)=="9fd0c3d9461ef5168394e4730f8f24b597d15973a61af45f66e9eaa5674e648e"
assert sha(src)=="3407edf4d8023702d99dc2c7060a109d2b6c1951c3e20b7454001fbf53950aa9"
sources=json.loads(src.read_bytes());rr=json.loads((a/"raw/native_receipt.json").read_bytes());geom=json.loads((root/"session/static/geometry.json").read_bytes())
schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources};schema.update({"/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry"})
types={t:get_message(v) for t,v in schema.items()};selected=[]
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if 183766056124530<=at<=183981127891802 and t in schema:
   assert typ==schema[t];selected.append((t,b,at))
   if len(selected)==512:break
assert len(selected)==512
def norm(v):
 if isinstance(v,dict):return {k:norm(x) for k,x in v.items() if k not in ("at","scan_at","odom_at")}
 if isinstance(v,list):return [norm(x) for x in v]
 return v
def digest(v):return hashlib.sha256(json.dumps(norm(v),sort_keys=True,allow_nan=False).encode()).hexdigest()
prefix="/p4_contract/live_safety_input";projection=Projection(lib,sha(lib))
ref=SafetyInputState();ref.active=True
for t,b,at in selected:
 if t in sources:ref.on_contact(projection.decode(b),t,sources[t],at/1e9)
 else:getattr(ref,"on_"+t[1:])(deserialize_message(b,types[t]),at/1e9)
rclpy.init();pub=rclpy.create_node("p4_live_input_pub");node=rclpy.create_node("p4_live_input_observer");observer=None
try:
 pubs={t:pub.create_publisher(types[t],prefix+t,qos_profile_sensor_data) for t in schema}
 observer=LiveSafetyInputs(node,geom,sources,"9ef9548c0f2c4377b1433a0b5b1de7911f800923","isolated-input-qualification",contact_projection=projection,native_diagnostic=dict(binary=binary,out=out,session=234567893,prefix=prefix))
 observer.state.active=True
 ing=observer.native_input
 end=time.monotonic()+10
 while not (out/"ready").exists() or not all(p.get_subscription_count()==1 for p in pubs.values()):
  assert ing.child.poll() is None and time.monotonic()<end;time.sleep(.02)
 ing.start();time.sleep(.25)
 assert observer.subs==[] and len(observer.pose.subs)==5
 assert node.count_publishers("/cmd_vel")==0 and node.count_publishers("/cmd_vel_smoothed")==0
 w=time.monotonic_ns();origin=selected[0][2]
 for t,b,at in selected:
  until=w+at-origin
  while time.monotonic_ns()<until:
   observer.drain_native();time.sleep(min(.0002,max(0,(until-time.monotonic_ns())/1e9)))
  pubs[t].publish(b);observer.drain_native()
 end=time.monotonic()+3
 while ing.reader.sequence<len(selected):
  observer.drain_native()
  if time.monotonic()>=end:
   (out/"partial.json").write_text(json.dumps(dict(accepted=ing.reader.sequence,fault=ing.reader.fault)))
   raise RuntimeError("PACED_RECEIPT_TIMEOUT")
  time.sleep(.001)
 assert digest(ref.snapshot())==digest(observer.state.snapshot())
 nominal=observer.snapshot()
 assert nominal["verdict"]["checks"]["ARCH_REQUIRED_SENSOR_INPUT_HEALTH"]["status"]=="PASS"
 ing.child.terminate();ing.child.wait(timeout=3);observer.drain_native()
 fault=observer.snapshot()
 assert fault["verdict"]["checks"]["ARCH_REQUIRED_SENSOR_INPUT_HEALTH"]["status"]=="FAIL"
 assert "ARCH_NATIVE_INGRESS_CHILD_EXIT" in fault["inputs"]["input_faults"]
 result=dict(scope="ACTUAL_LIVE_SAFETY_INPUT_CLASS_ISOLATED_NO_MOTION",records=512,topics=len(schema),normalized_state_sha256=digest(ref.snapshot()),state_equal=True,python_sensor_contact_subscriptions=len(observer.subs),python_pose_raw_tf_subscriptions=len(observer.pose.subs),nominal_sensor_health=nominal["verdict"]["checks"]["ARCH_REQUIRED_SENSOR_INPUT_HEALTH"],child_fault_health=fault["verdict"]["checks"]["ARCH_REQUIRED_SENSOR_INPUT_HEALTH"],full_product_verdict=nominal["verdict"]["status"],product_acceptance=False,motion=False)
 (out/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
finally:
 if observer and observer.native_input:observer.native_input.abort()
 node.destroy_node();pub.destroy_node();rclpy.shutdown()
