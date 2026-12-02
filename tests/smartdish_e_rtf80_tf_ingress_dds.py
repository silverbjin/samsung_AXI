"""Real Jazzy DDS exact-time chain while the caller does not spin.
Run only on isolated domain 228, without a robot or command publisher."""
import json
import os
import sys
import time
from pathlib import Path

assert os.environ.get("ROS_DOMAIN_ID") == "228"
assert os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") == "LOCALHOST"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rclpy
from geometry_msgs.msg import TransformStamped
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer
from rclpy.time import Time
from rclpy.qos import QoSProfile, DurabilityPolicy
from smartdish_e_rtf80_tf_ingress import IsolatedTFIngress

def tr(parent, child, ns, x=0.):
    t=TransformStamped()
    t.header.frame_id=parent
    t.child_frame_id=child
    t.header.stamp.sec=ns//1000000000
    t.header.stamp.nanosec=ns%1000000000
    t.transform.translation.x=x
    t.transform.rotation.w=1.
    return t

def main():
    rclpy.init()
    node=rclpy.create_node("rtf80_tf_fixture_pub")
    ingress=None
    try:
        dynamic=node.create_publisher(TFMessage,"/tf",QoSProfile(depth=100))
        static=node.create_publisher(TFMessage,"/tf_static",QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        static.publish(TFMessage(transforms=[tr("base_footprint","fixture_tip",0,2.)]))
        buf=Buffer()
        ingress=IsolatedTFIngress(buf,node_name="rtf80_tf_fixture_ingress")
        limit=time.monotonic()+5.
        while dynamic.get_subscription_count()<1 or static.get_subscription_count()<1:
            assert time.monotonic()<limit
            time.sleep(.02)
        query=Time(nanoseconds=10500000000)
        future=Time(nanoseconds=11000000000)
        assert not buf.can_transform("map","fixture_tip",query)
        for ns in (10000000000,10500000000):
            dynamic.publish(TFMessage(transforms=[tr("map","odom",ns,1.),tr("odom","base_footprint",ns,3.)]))
            time.sleep(.1)
        limit=time.monotonic()+2.
        while not buf.can_transform("map","fixture_tip",query):
            ingress.check()
            assert time.monotonic()<limit
            time.sleep(.005)
        found=buf.lookup_transform("map","fixture_tip",query)
        assert found.transform.translation.x==6.
        assert found.header.stamp.sec==10 and found.header.stamp.nanosec==500000000
        assert not buf.can_transform("map","fixture_tip",future)
        assert not buf.can_transform("map","unknown_frame",query)
        r=ingress.close();ingress=None
        assert r["thread_joined"] and not r["error"]
        print(json.dumps(dict(result="PASS_REAL_DDS_EXACT_TF",exact_stamp_ns=10500000000,static_late_join=True,future_rejected=True,unknown_frame_rejected=True,caller_spin=False,**r)))
    finally:
        if ingress:ingress.close()
        node.destroy_node()
        rclpy.shutdown()
if __name__=="__main__":main()
