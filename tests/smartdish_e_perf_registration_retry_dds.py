#!/usr/bin/env python3
"""Actual isolated DDS/TF2 late-edge fixture; no Gazebo or motion authority."""
import json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_robot")]
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.qos import QoSProfile,ReliabilityPolicy
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import TransformStamped
from smartdish_e_arch_tf_inputs import LatestPoseTf
from smartdish_e_arch_registration_shadow import RegistrationWindow
from smartdish_a04_clearance import NOMINAL
from smartdish_robot.product_physics import ROBOT

def need(ok,why):
    if not ok:raise RuntimeError(why)
def main():
    need(os.environ.get("ROS_DOMAIN_ID")=="226" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","FIXTURE_SCOPE")
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    source=os.environ["GITHUB_SHA"];run=os.environ["GITHUB_RUN_ID"]
    identity=dict(source_sha=source,run_id=run,request_id="fixture",leg="TO_TABLE",goal_uuid="b"*32)
    A=10_000_000_000;B=A+100_000_000;C=A+200_000_000;D=A+300_000_000
    rclpy.init();pub=rclpy.create_node("perf_retry_fixture");obs=rclpy.create_node("perf_retry_observer")
    ex=SingleThreadedExecutor();ex.add_node(pub);ex.add_node(obs)
    try:
        q=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
        pose=pub.create_publisher(TFMessage,"/smartdish/product/gz_pose/"+ROBOT,q)
        tf=pub.create_publisher(TFMessage,"/tf",q)
        receiver=LatestPoseTf(obs,[ROBOT])
        def message(parent,child,stamp,xyz=(0.,0.,0.)):
            t=TransformStamped();t.header.frame_id=parent;t.child_frame_id=child
            t.header.stamp.sec,t.header.stamp.nanosec=divmod(stamp,10**9)
            t.transform.translation.x,t.transform.translation.y,t.transform.translation.z=xyz
            t.transform.rotation.w=1.;return TFMessage(transforms=[t])
        def send_pose(s):pose.publish(message("world",ROBOT,s,(*NOMINAL[:2],0.)))
        def send_map(s):tf.publish(message("map","odom",s))
        def send_odom(s):tf.publish(message("odom","base_footprint",s))
        def wait(predicate,seconds,label):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                ex.spin_once(timeout_sec=.005)
                if predicate():return
            raise RuntimeError(label)
        wait(lambda:pose.get_subscription_count()==1 and tf.get_subscription_count()==2,15,"DISCOVERY")
        need(all(n[0] in ("perf_retry_fixture","perf_retry_observer") for n in pub.get_node_names_and_namespaces()),"DOMAIN_BUSY")
        window=RegistrationWindow(identity,retry_original_pairs=True)
        rows=[]
        def sample(label):
            s=receiver.snapshot(ROBOT);now=s["now_steady_s"]
            s["historical"]={str(k):receiver.probe(k) for k in window.pending_stamps(s,now)}
            r=window.observe(identity,s,now);rows.append(dict(label=label,snapshot=s,result=r))
            (out/"rows.json").write_text(json.dumps(rows,indent=2,allow_nan=False))
            return r
        send_pose(A);send_map(A);send_odom(A)
        wait(lambda:receiver.latest.get(ROBOT,{}).get("sim_ns")==A and receiver.probe(A)["complete"],2,"INITIAL_EXACT")
        need(sample("initial")["status"]=="EXACT_CURRENT","INITIAL_RESULT")
        send_pose(B);send_map(B)
        wait(lambda:receiver.latest.get(ROBOT,{}).get("sim_ns")==B and receiver.probe(B)["edges"]["map_to_odom"]["available"],.3,"B_PARTIAL")
        r=sample("prior_pending");need(r["status"]=="RECENT_ORIGINAL_TF_PENDING" and r["pair_stamp_ns"]==A,"B_RESULT")
        b_at=receiver.latest[ROBOT]["steady_s"]
        send_pose(C);send_map(C);send_odom(B)
        wait(lambda:receiver.latest.get(ROBOT,{}).get("sim_ns")==C and receiver.probe(B)["complete"] and receiver.probe(C)["edges"]["map_to_odom"]["available"],.3,"LATE_EDGE")
        r=sample("late_original")
        need(not rows[-1]["snapshot"]["current"]["complete"] and r["reason"]=="ARCH_REGISTRATION_RECOVERED_ORIGINAL_PAIR" and r["pair_stamp_ns"]==B and r["pair_received_s"]==b_at and 0<=r["pair_age_s"]<=.5 and r["pair_sim_lag_ns"]==100_000_000,"LATE_RESULT")
        while time.monotonic()-b_at<=.52:ex.spin_once(timeout_sec=.005)
        send_pose(D);send_map(D)
        wait(lambda:receiver.latest.get(ROBOT,{}).get("sim_ns")==D and receiver.probe(D)["edges"]["map_to_odom"]["available"],.3,"D_PARTIAL")
        r=sample("expired")
        need(r["status"]=="MISSING" and r["reason"]=="ARCH_REGISTRATION_ORIGINAL_PAIR_EXPIRED","EXPIRED_NOT_REJECTED")
        # Offline independent state replay over exact actual snapshots.
        replay=RegistrationWindow(identity,retry_original_pairs=True)
        for row in rows:
            s=row["snapshot"];need(replay.observe(identity,s,s["now_steady_s"])==row["result"],"REPLAY_DRIFT")
        answer=dict(scope="ACTUAL_DDS_TF2_RETRY_NOT_PRODUCT",source_sha=source,run_id=run,
                    recovered_original_stamp_ns=B,original_receipt_unchanged=True,expired_rejected=True,
                    replay_exact=True,rows=len(rows),motion_authorization="NONE",result="PASS")
        (out/"result.json").write_text(json.dumps(answer,indent=2))
        print(json.dumps(answer))
    finally:
        ex.remove_node(pub);ex.remove_node(obs);ex.shutdown();pub.destroy_node();obs.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
