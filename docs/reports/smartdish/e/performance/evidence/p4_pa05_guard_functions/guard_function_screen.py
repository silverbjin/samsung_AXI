import collections, hashlib, json, pathlib, statistics, time, os
import rclpy
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import String
from smartdish_a04_no_goal import endpoints
from smartdish_qw_to_return_p3_runtime import guard_inputs
from smartdish_e_product_cm_lease import CmLease
from smartdish_e_rtf80_tf_ingress import IsolatedTFIngress
from smartdish_e_rtf06_product_ingress import check
from tf2_ros import Buffer
import sys
source,out=map(pathlib.Path,sys.argv[1:])
assert os.environ.get("ROS_DOMAIN_ID")=="231" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and os.getuid()!=0
with source.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()=="2ba9620f249e597856c285794dad663f3d2c1359f1eb2245ec9c35ca3f39ba42"
rows=[]
with source.open() as f:
 for l in f:
  v=json.loads(l)
  if v["phase"]=="p3_TO_RETURN":rows.append(v)
assert len(rows)==152426
rclpy.init()
nodes=[];ingress=None
def measure(name,fn,n):
 c=time.thread_time_ns();p=time.process_time_ns();w=time.monotonic_ns()
 for i in range(n):fn(i)
 return dict(name=name,calls=n,thread_cpu_s=(time.thread_time_ns()-c)/1e9,process_cpu_s=(time.process_time_ns()-p)/1e9,wall_s=(time.monotonic_ns()-w)/1e9)
try:
 reader=rclpy.create_node("pa05_guard_graph_reader");nodes.append(reader)
 prefix="/p4_guard_cost"
 pubs=[]
 for name,topic in [("collision_monitor","cmd_vel"),("velocity_smoother","cmd_vel_smoothed"),("pa05_clock","clock")]:
  n=rclpy.create_node(name,namespace=prefix);nodes.append(n);pubs.append(n.create_publisher(String,prefix+"/"+topic,qos_profile_sensor_data))
 # No messages are published; the endpoint names alone are used.
 def graph():
  return dict(cmd_vel=[p["name"] for p in endpoints(reader,prefix+"/cmd_vel")],cmd_vel_smoothed=[p["name"] for p in endpoints(reader,prefix+"/cmd_vel_smoothed")],clock_count=len(endpoints(reader,prefix+"/clock")))
 expected=dict(cmd_vel=["collision_monitor"],cmd_vel_smoothed=["velocity_smoother"],clock_count=1)
 deadline=time.monotonic()+5
 while graph()!=expected:
  assert time.monotonic()<deadline
  time.sleep(.02)
 assert reader.count_publishers("/cmd_vel")==0
 # actual graph API with endpoint topology matching the guard, isolated names
 graph_results=[measure("graph_three_queries",lambda i:graph(),10000) for _ in range(3)]
 assert graph()==expected
 # historical safety inputs; preserve existing age/fault contracts
 guard=measure("guard_inputs_raw",lambda i:guard_inputs(rows[i]["graph"],rows[i]["cm"],rows[i]["ages"],send=rows[i]["send"],stopped=rows[i]["stopped"]),len(rows))
 # reconstruct each original lease state outside measured call
 sample=rows[len(rows)//2]["cm"];lease=CmLease(lambda _:None,now=lambda:sample["checked_s"])
 lease.last=sample["cm_response"];lease.pending=sample["cm_pending"]
 assert lease.snapshot()==sample
 cm=measure("cm_snapshot_fixed_historical_state",lambda i:lease.snapshot(),len(rows))
 ingress=IsolatedTFIngress(Buffer(),node_name="pa05_tf_health_only")
 tf=measure("tf_health_check_idle_actual_thread",lambda i:check(ingress),len(rows)*2)
 tf_terminal=ingress.close();ingress=None
 assert tf_terminal["thread_joined"] and tf_terminal["error"] is None
 result=dict(scope="ISOLATED_GRAPH_AND_HISTORICAL_GUARD_COMPONENT_COST_NOT_LIVE",source_rows=len(rows),graph=graph_results,guard=guard,cm=cm,tf=tf,tf_terminal=tf_terminal,product_acceptance=False,motion=False,limitations=["Graph uses actual DDS endpoint introspection in isolated namespace and String type; no live product graph load.","CM uses fixed historical state, TF idle health check only, no concurrent live workload.","No RouteDriver.step or sync_scan cost attribution; no RTF extrapolation."])
 out.write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps(result,indent=2))
finally:
 if ingress:ingress.close()
 for n in reversed(nodes):n.destroy_node()
 rclpy.shutdown()
