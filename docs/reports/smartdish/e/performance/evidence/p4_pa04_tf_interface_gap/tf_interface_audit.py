import json,os,pathlib,sys,hashlib,collections,time
import rclpy
from smartdish_e_arch_tf_inputs import LatestPoseTf,POSE_PREFIX
from smartdish_robot.product_physics import ROBOT,DISH_NAMES
from rclpy.qos import qos_profile_sensor_data
out,trace=map(pathlib.Path,sys.argv[1:])
assert os.environ.get("ROS_DOMAIN_ID")=="231" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
rclpy.init()
node=rclpy.create_node("pa04_native_interface_audit")
def qos(q):
 return dict(history=q.history.name,depth=q.depth,reliability=q.reliability.name,durability=q.durability.name)
try:
 pose=LatestPoseTf(node,[ROBOT,*DISH_NAMES])
 topics=json.loads((trace/"topics.json").read_text())
 actual={}
 for t in ["/tf","/tf_static",*[POSE_PREFIX+n for n in (ROBOT,*DISH_NAMES)]]:
  deadline=time.monotonic()+5
  while True:
   rows=[x for x in node.get_subscriptions_info_by_topic(t) if x.node_name==node.get_name()]
   if len(rows)==(2 if t=="/tf" else 1):break
   assert time.monotonic()<deadline,(t,len(rows))
   time.sleep(.02)
  actual[t]=[qos(x.qos_profile) for x in rows]
 assert "/tf_static" not in topics
 assert len(actual["/tf"])==2 and len(actual["/tf_static"])==1
 assert any(x["durability"]=="TRANSIENT_LOCAL" for x in actual["/tf_static"])
 assert node.count_publishers("/cmd_vel")==0
 result=dict(scope="ACTUAL_JAZZY_SUBSCRIPTION_QOS_INTERFACE_GAP_NO_MOTION",native_fixture_topics=len(topics),native_fixture_sensor_qos=qos(qos_profile_sensor_data),actual_pose_tf_subscriptions=actual,native_missing_tf_static=True,native_single_tf_does_not_replace_dual_subscription=True,decision="PRESERVE_PYTHON_TRANSFORM_LISTENER_AND_STATIC_TF_INITIAL_NATIVE_SCOPE_SENSOR_CONTACT_ONLY",product_acceptance=False,motion=False)
 out.write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps(result,indent=2))
finally:
 node.destroy_node()
 rclpy.shutdown()
