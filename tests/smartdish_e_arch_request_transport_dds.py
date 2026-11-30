"""Actual DDS: passive observer is not D; D+A are not raw recorder.
Volatile pre-discovery samples are not retroactively received.
"""
import json,sys,time
from pathlib import Path
import rclpy
from rclpy.qos import QoSProfile,ReliabilityPolicy
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_request_transport import snapshot,D,A,RECORDER
rclpy.init();nodes=[]
def node(name):
    n=rclpy.create_node(name);nodes.append(n);return n
def wait(pred):
    end=time.monotonic()+10
    while not pred():
        assert time.monotonic()<end,"DDS_FIXTURE_TIMEOUT"
        for n in nodes:rclpy.spin_once(n,timeout_sec=.02)
try:
    ui=node("smartdish_ui");obs=node(A)
    qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
    pub=ui.create_publisher(String,"/collection/request",qos)
    seen=[];dseen=[];raw=[]
    obs.create_subscription(String,"/collection/request",lambda m:seen.append(m.data),qos)
    def gate():return snapshot(ui,pub,require_shadow=True)
    wait(lambda:pub.get_subscription_count()==1 and len(gate()["endpoints"])==1)
    before=gate();assert not before["ready"] and before["matched"]==1
    pub.publish(String(data="early-fixture"));wait(lambda:seen==["early-fixture"])
    d=node(D);d.create_subscription(String,"/collection/request",lambda m:dseen.append(m.data),qos)
    wait(lambda:snapshot(ui,pub)["ready"])
    middle=gate()
    assert middle["matched"]==2 and not middle["ready"] and middle["missing_or_duplicate_required"]==[RECORDER]
    # Reproduce the previous actual RED: D and A can consume the volatile
    # message without any original raw recorder sample.
    pub.publish(String(data="d-and-a-only"));wait(lambda:dseen==["d-and-a-only"] and seen[-1]=="d-and-a-only")
    rec=node(RECORDER)
    rec.create_subscription(String,"/collection/request",lambda b:raw.append(bytes(b)),QoSProfile(depth=100,reliability=ReliabilityPolicy.RELIABLE),raw=True)
    wait(lambda:gate()["ready"])
    after=gate();assert after["matched"]==3 and all(v==1 for v in after["required_counts"].values())
    pub.publish(String(data="all-required-fixture"))
    wait(lambda:dseen==["d-and-a-only","all-required-fixture"] and seen==["early-fixture","d-and-a-only","all-required-fixture"] and len(raw)==1)
    for n in nodes:rclpy.spin_once(n,timeout_sec=.05)
    original=[deserialize_message(b,String).data for b in raw]
    assert original==["all-required-fixture"]
    report=dict(before=before,d_and_a_only=middle,after=after,observer=seen,intended=dseen,raw_original=original,raw_count=len(raw),
        scope="ACTUAL_DDS_FIXTURE_NOT_PRODUCT_MISSION",result="PASS")
    Path(sys.argv[1]).write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report))
finally:
    for n in reversed(nodes):n.destroy_node()
    rclpy.shutdown()
