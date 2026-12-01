"""Actual Jazzy DDS isolated Scan ingress under blocked control executor.
No Nav2, no Gazebo, no motion. Prove received stamps remain original and silence fails.
"""
import json,os,sys,time,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_scan_ingress import ScanReceiver
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
def need(ok,why):
    if not ok:raise RuntimeError(why)
def main(out):
    need(os.environ["GITHUB_ACTIONS"]=="true" and os.environ["CI"]=="true" and os.environ["ROS_DOMAIN_ID"]=="228" and os.environ["ROS_AUTOMATIC_DISCOVERY_RANGE"]=="LOCALHOST","SCOPE")
    out.mkdir(parents=True,exist_ok=False)
    rclpy.init();pubnode=rclpy.create_node("perf_scan_fixture");control=rclpy.create_node("perf_scan_legacy_control")
    pub=pubnode.create_publisher(LaserScan,"/scan",qos_profile_sensor_data)
    legacy=[]
    def cb(m):legacy.append((m.header.stamp.sec*10**9+m.header.stamp.nanosec,time.monotonic()))
    sub=control.create_subscription(LaserScan,"/scan",cb,qos_profile_sensor_data)
    receiver=ScanReceiver(os.environ["GITHUB_SHA"],os.environ["GITHUB_RUN_ID"],out)
    state={"scan":0,"times":{}};rows=[]
    def send(i):
        m=LaserScan();m.header.frame_id="base_scan";m.header.stamp.sec=10+i//10;m.header.stamp.nanosec=(i%10)*100000000
        m.angle_min=-1.;m.angle_max=1.;m.angle_increment=.1;m.range_min=.12;m.range_max=3.5;m.ranges=[1.]*21
        pub.publish(m);rows.append((10_000_000_000+i*100_000_000,time.monotonic()))
        return m
    def await_stamp(s):
        end=time.monotonic()+2
        while time.monotonic()<end:
            r=receiver.sync(state)
            if r is not None and r.stamp_ns==s:return r
            time.sleep(.005)
        raise RuntimeError("SCAN_NOT_RECEIVED")
    try:
        end=time.monotonic()+10
        while pub.get_subscription_count()!=2:
            need(time.monotonic()<end,"DDS_DISCOVERY");time.sleep(.02)
        send(0);r0=await_stamp(10_000_000_000)
        rclpy.spin_once(control,timeout_sec=1.);need(len(legacy)==1,"LEGACY_INITIAL")
        # Real DDS delivery continues while main/control executor does not spin.
        for i in range(1,6):
            time.sleep(.18);send(i);r=await_stamp(10_000_000_000+i*100_000_000)
            need(r.receive_s>=rows[-1][1]-.05 and state["times"]["scan"]==r.receive_s,"ORIGINAL_RECEIPT")
        at=time.monotonic();need(at-legacy[-1][1]>.8 and 0<=at-r.receive_s<.3,"ISOLATED_VS_BLOCKED_LEGACY")
        # A duplicate is not a new observation.
        send(5);time.sleep(.12);dup=receiver.sync(state);need(dup.receive_s==r.receive_s and dup.seq==r.seq,"DUPLICATE_RESTAMP")
        while time.monotonic()-r.receive_s<=.82:time.sleep(.01)
        stale=receiver.sync(state);need(time.monotonic()-stale.receive_s>.8,"SILENCE_NOT_STALE")
        send(6);new=await_stamp(10_600_000_000);need(new.seq==r.seq+1 and new.receive_s>r.receive_s,"REACQUIRE")
        result=dict(result="PERF06_SCAN_ISOLATED_DDS_PASS",source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],scope="ACTUAL_DDS_FIXTURE_NOT_GAZEBO",blocked_legacy_age_s=at-legacy[-1][1],isolated_age_s=at-r.receive_s,original_stamps=True,duplicate_no_refresh=True,silence_stale=True,reacquired=True,motion_authorization="NONE")
    finally:
        receipt=receiver.close();control.destroy_node();pubnode.destroy_node();rclpy.shutdown()
    need(receipt["thread_joined"] and receipt["error"] is None and receipt["unique"]==7 and receipt["duplicates"]==1,"RECEIPT")
    result["receiver"]=receipt;(out/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main(Path(sys.argv[1]))
