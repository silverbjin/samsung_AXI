"""Real Jazzy service and pose DDS boundary, fixture server (not AMCL/Gazebo)."""
import sys,time,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_startup_amcl import StartupAmclUpdate
import rclpy
from lifecycle_msgs.srv import GetState
from std_srvs.srv import Empty
from geometry_msgs.msg import PoseWithCovarianceStamped
rclpy.init()
server=rclpy.create_node("amcl_startup_fixture");client=rclpy.create_node("startup_probe")
calls=[];received=[];r={};a=StartupAmclUpdate(r)
def state(req,resp):calls.append("state");resp.current_state.id=3;resp.current_state.label="active";return resp
def update(req,resp):calls.append("update");return resp
ss=server.create_service(GetState,"/amcl/get_state",state);us=server.create_service(Empty,"/request_nomotion_update",update)
pub=server.create_publisher(PoseWithCovarianceStamped,"/amcl_pose",10)
sub=client.create_subscription(PoseWithCovarianceStamped,"/amcl_pose",lambda m:received.append(m),10)
sc=client.create_client(GetState,"/amcl/get_state");uc=client.create_client(Empty,"/request_nomotion_update")
deadline=time.monotonic()+15
def spin():rclpy.spin_once(server,timeout_sec=.02);rclpy.spin_once(client,timeout_sec=.02)
def tick():
    a.tick(dict(amcl=bool(received),tf=True,stop=True,graph=True),time.monotonic(),deadline,fresh=True,probe_ready=sc.service_is_ready(),update_ready=uc.service_is_ready(),probe=lambda:sc.call_async(GetState.Request()),update=lambda:uc.call_async(Empty.Request()))
try:
    while time.monotonic()<deadline and r["state"]!="UPDATE_ACK_WAIT_REAL_POSE":spin();tick()
    assert calls==["state","update"] and not received and r["state"]=="UPDATE_ACK_WAIT_REAL_POSE",r
    for _ in range(5):spin();tick()
    assert not received and calls==["state","update"]
    while time.monotonic()<deadline and not received:
        msg=PoseWithCovarianceStamped();msg.header.frame_id="map";msg.pose.pose.orientation.w=1.;pub.publish(msg);spin();tick()
    assert received and r.get("pose_observed_s") and calls==["state","update"],r
    print(json.dumps(dict(result="STARTUP_AMCL_ACTUAL_DDS_FIXTURE_PASS",source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],receipt=r,scope="DDS_FIXTURE_NOT_ACTUAL_AMCL",motion_authorization="NONE")))
finally:
    client.destroy_node();server.destroy_node();rclpy.shutdown()
