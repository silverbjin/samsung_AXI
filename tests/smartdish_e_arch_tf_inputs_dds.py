"""Actual DDS source/TF edge separation, with synthetic messages only."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import rclpy
from geometry_msgs.msg import TransformStamped
from tf2_msgs.msg import TFMessage
from rclpy.qos import QoSProfile,ReliabilityPolicy

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=False)
shadow=out/"probe"
OLD=80_250_000_000
NEW=80_450_000_000
ROBOT="waffle_pi"

def msg(parent,child,s,xyz=(0.,0.,0.)):
    t=TransformStamped()
    t.header.frame_id=parent
    t.child_frame_id=child
    t.header.stamp.sec,t.header.stamp.nanosec=divmod(s,1_000_000_000)
    t.transform.translation.x,t.transform.translation.y,t.transform.translation.z=xyz
    t.transform.rotation.w=1.
    return TFMessage(transforms=[t])

proc=subprocess.Popen([sys.executable,str(root/"scripts/smartdish_e_arch_tf_probe_node.py"),
    "--out",str(shadow),"--probe-ns",str(OLD)])
rclpy.init()
node=rclpy.create_node("arch_tf_edge_fixture")
qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
pose=node.create_publisher(TFMessage,"/smartdish/product/gz_pose/"+ROBOT,qos)
tf=node.create_publisher(TFMessage,"/tf",qos)

def wait(pred,timeout,label,publish=None):
    last_publish=0.
    d={}
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        assert proc.poll() is None, ("SHADOW_EXIT",proc.returncode,label)
        try:
            d=json.loads((shadow/"snapshot.json").read_text())
        except (FileNotFoundError,json.JSONDecodeError):
            d={}
        if pred(d):
            return d
        if publish is not None and time.monotonic()-last_publish>=.1:
            publish()
            last_publish=time.monotonic()
        rclpy.spin_once(node,timeout_sec=.02)
    save("failure_"+label,dict(snapshot=d,pose_subs=pose.get_subscription_count(),tf_subs=tf.get_subscription_count()))
    raise RuntimeError("ARCH_DDS_WAIT:"+label)

def save(name,d):
    (out/(name+".json")).write_text(json.dumps(d,indent=2,sort_keys=True)+"\n")

try:
    wait(lambda d: bool(d) and pose.get_subscription_count()>=1 and tf.get_subscription_count()>=2,
         20,"DISCOVERY")
    # Fixture models a periodic source, not a one-shot best-effort sample.
    # Same header duplicates never refresh the accepted pose timestamp.
    old=wait(lambda d:d.get("latest",{}).get(ROBOT,{}).get("sim_ns")==OLD,5,"OLD_RAW",
        lambda:pose.publish(msg("world",ROBOT,OLD,(-2.6,-2.2,0.))))
    save("old_raw",old)
    while time.monotonic()-old["latest"][ROBOT]["steady_s"]<=.55:
        rclpy.spin_once(node,timeout_sec=.02)
    def publish_partial():
        tf.publish(msg("map","odom",NEW))
        pose.publish(msg("world",ROBOT,NEW,(-2.6,-2.2,0.)))
    partial=wait(lambda d:d.get("latest",{}).get(ROBOT,{}).get("sim_ns")==NEW
        and d.get("current",{}).get("edges",{}).get("map_to_odom",{}).get("available") is True
        and d.get("raw_tf",{}).get("map_to_odom",{}).get("count",0)>0,5,"MAP_EDGE",publish_partial)
    assert partial["current"]["edges"]["odom_to_base"]["available"] is False
    assert partial["current"]["edges"]["map_to_base"]["available"] is False
    save("missing_odom_edge",partial)
    current=wait(lambda d:d.get("current",{}).get("complete") is True
        and d.get("raw_tf",{}).get("odom_to_base",{}).get("count",0)>0,5,"CURRENT_EXACT",lambda:tf.publish(msg("odom","base_footprint",NEW)))
    assert current["historical"][str(OLD)]["complete"] is False
    latest=current["latest"][ROBOT]
    old_age=current["now_steady_s"]-old["latest"][ROBOT]["steady_s"]
    new_age=current["now_steady_s"]-latest["steady_s"]
    assert old_age>.5 and 0<=new_age<=.5,(old_age,new_age)
    assert latest["sim_ns"]==NEW and current["previous_pose_stamps"][ROBOT]==OLD
    assert all(e["transform"]["stamp_ns"]==NEW for e in current["current"]["edges"].values())
    assert current["raw_tf"]["map_to_odom"]["last"]["stamp_ns"]==NEW
    assert current["raw_tf"]["odom_to_base"]["last"]["stamp_ns"]==NEW
    assert current["motion_authorization"]=="NONE"
    save("current_exact_historical_missing",current)
    invalid=wait(lambda d:d.get("fault_counts",{}).get("POSE_HEADER_INVALID:"+ROBOT,0)>0,
        5,"ZERO_STAMP",lambda:pose.publish(msg("world",ROBOT,0)))
    assert invalid["latest"][ROBOT]["sim_ns"]==NEW
    save("invalid_header",invalid)
    result=dict(scope="ACTUAL_DDS_SYNTHETIC_TF_EDGES_NOT_PHYSICAL_SAFETY",
        old_sim_ns=OLD,new_sim_ns=NEW,old_age_s=old_age,new_age_s=new_age,
        missing_edge_detected=True,current_exact=True,historical_exact=False,
        zero_stamp_rejected=True,source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"])
    save("result",result)
    print("ARCH_TF_INPUT_DDS_PASS "+json.dumps(result,sort_keys=True))
finally:
    node.destroy_node()
    rclpy.shutdown()
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
    try:
        rc=proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise
    assert rc==0,("SHADOW_EXIT",rc)
