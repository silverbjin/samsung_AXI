"""Actual DDS: passive observer is not D. Volatile early request is not replayed."""
import json,sys,time
from pathlib import Path
import rclpy
from rclpy.qos import QoSProfile,ReliabilityPolicy
from std_msgs.msg import String
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_request_transport import snapshot
rclpy.init()
nodes=[]
def node(name):
    n=rclpy.create_node(name);nodes.append(n);return n
def wait(pred):
    end=time.monotonic()+10
    while not pred():
        assert time.monotonic()<end,"DDS_FIXTURE_TIMEOUT"
        for n in nodes:rclpy.spin_once(n,timeout_sec=.02)
try:
    ui=node("smartdish_ui")
    obs=node("arch_passive_observer")
    qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
    pub=ui.create_publisher(String,"/collection/request",qos)
    seen=[];dseen=[]
    obs.create_subscription(String,"/collection/request",lambda m:seen.append(m.data),qos)
    wait(lambda:pub.get_subscription_count()==1 and len(snapshot(ui,pub)["endpoints"])==1)
    before=snapshot(ui,pub);assert not before["ready"] and before["matched"]==1
    pub.publish(String(data="early-fixture"));wait(lambda:seen==["early-fixture"])
    d=node("smartdish_mission_manager")
    d.create_subscription(String,"/collection/request",lambda m:dseen.append(m.data),qos)
    wait(lambda:snapshot(ui,pub)["ready"])
    after=snapshot(ui,pub);assert after["matched"]==2
    pub.publish(String(data="late-fixture"))
    wait(lambda:dseen==["late-fixture"] and seen==["early-fixture","late-fixture"])
    for n in nodes:rclpy.spin_once(n,timeout_sec=.05)
    assert dseen==["late-fixture"]
    report=dict(before=before,after=after,observer=seen,intended=dseen,
        scope="ACTUAL_DDS_FIXTURE_NOT_PRODUCT_MISSION",result="PASS")
    Path(sys.argv[1]).write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
finally:
    for n in reversed(nodes):n.destroy_node()
    rclpy.shutdown()
