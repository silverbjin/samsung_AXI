import collections,gzip,hashlib,json,math,pathlib,sys,time
import rclpy
from rclpy.serialization import deserialize_message
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer
from rclpy.duration import Duration
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_tf_inputs import LatestPoseTf
from smartdish_e_arch_safety_inputs import LiveSafetyInputs
from smartdish_e_product_cm_lease import CmLease
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
root,out=map(pathlib.Path,sys.argv[1:]);a=root/"session/architecture_shadow"
prior=json.loads((out/"result.json").read_bytes())
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
sp=a/"raw/raw.spool"; hist=a/"safety/history.jsonl.gz"
assert sha(sp)==prior["hashes"]["spool"] and sha(hist)==prior["hashes"]["history"]
lo,hi=183766056124530,183981127891802
rows=[]
with gzip.open(hist,"rt") as f:
 for l in f:
  x=json.loads(l)
  if lo<=round(x["steady_s"]*1e9)<=hi and (x["identity"] or {}).get("leg")=="TO_RETURN":rows.append(x)
assert len(rows)==prior["loaded_snapshot_rows"]
rclpy.init()
node=rclpy.create_node("p4_read_only_graph_cost_screen")
try:
 assert not node.get_publishers_info_by_topic("/cmd_vel")
 obs=LiveSafetyInputs.__new__(LiveSafetyInputs);obs.node=node
 obs.sources=json.loads((root/"session/static/contact_sources.json").read_bytes());obs.cm_lease=CmLease(lambda _:None)
 graph_times=[]
 for _ in range(2):
  t=time.process_time_ns();w=time.monotonic_ns()
  for x in rows:
   g=obs.graph()
   assert not g["cmd_vel"] and not g["cmd_vel_smoothed"] and g["clock_publishers"]==0 and not any(g["contact_publishers"].values())
  graph_times.append(dict(cpu_s=(time.process_time_ns()-t)/1e9,wall_s=(time.monotonic_ns()-w)/1e9))
 # actual rclpy executor with zero subscribers; bounded empty spin test, NOT live cost.
 ex=PersistentSafetyExecutor(node)
 try:
  t=time.process_time_ns();w=time.monotonic_ns()
  for _ in range(1000):ex.spin_once(timeout_sec=0.0)
  empty_spin=dict(calls=1000,cpu_s=(time.process_time_ns()-t)/1e9,wall_s=(time.monotonic_ns()-w)/1e9)
 finally:ex.close()
 # actual original /tf and /tf_static CDR, fed in recorder receipt order.
 # Buffer is local, never publishes, never uses future data relative to selected snapshot receipt.
 pose=LatestPoseTf.__new__(LatestPoseTf);pose.buffer=Buffer(cache_time=Duration(seconds=10))
 rr=json.loads((a/"raw/native_receipt.json").read_bytes());idx=0;tf_count=collections.Counter();pairs=collections.Counter();ns=0;calls=0;errors=collections.Counter()
 def probe(x):
  global ns,calls
  current=x["pose_tf"]["current"]
  if not current:return
  t=time.process_time_ns();p=pose.probe(current["query_sim_ns"]);ns+=time.process_time_ns()-t;calls+=1
  pairs[(str(current["complete"]),str(p["complete"]))]+=1
 with sp.open("rb") as f:
  for seq,topic,typ,raw,at in records(f,rr["written"]):
   while idx<len(rows) and round(rows[idx]["steady_s"]*1e9)<at:
    probe(rows[idx]);idx+=1
   if topic not in ("/tf","/tf_static") or at>hi:continue
   msg=deserialize_message(raw,TFMessage)
   for tr in msg.transforms:
    try:
     if topic=="/tf_static":pose.buffer.set_transform_static(tr,"archive")
     else:pose.buffer.set_transform(tr,"archive")
     tf_count[topic]+=1
    except Exception as exc:errors[type(exc).__name__]+=1
 while idx<len(rows):probe(rows[idx]);idx+=1
 assert calls==len(rows) and sha(sp)==prior["hashes"]["spool"]
 result=dict(scope="ISOLATED_REAL_ROS_GRAPH_AND_ARCHIVED_TF_PROBE_NOT_LIVE_PROFILE",source_sha=prior["source_sha"],run_id=prior["run_id"],graph=dict(calls_per_arm=len(rows),publisher_queries_per_call=31,arms=graph_times,scope="EMPTY_LOCALHOST_GRAPH_NO_PRODUCT_ENTITIES"),empty_executor=empty_spin,tf=dict(probe_calls=calls,cpu_s=ns/1e9,mean_us=ns/calls/1000,transform_insert_counts=dict(tf_count),insert_errors=dict(errors),completeness_pairs={str(k):v for k,v in pairs.items()},scope="ORIGINAL_RECORDER_CDR_RECEIPT_ORDER_NOT_ORIGINAL_SHADOW_BUFFER"),product_acceptance=False,motion_authorization="NONE")
 p=out/"tf_graph_result.json";p.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print("RESULT_SHA256",sha(p));print(json.dumps(result))
finally:
 node.destroy_node();rclpy.shutdown()
