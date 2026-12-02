"""Isolated real DDS/service safety-input fault fixtures, no Gazebo or Nav2.
Fixture publishers expose graph endpoints but NEVER publish velocity commands.
"""
import json,math,os,sys,time
from pathlib import Path
import rclpy
from rclpy.qos import QoSProfile,ReliabilityPolicy,qos_profile_sensor_data
from geometry_msgs.msg import TransformStamped,Twist
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
from ros_gz_interfaces.msg import Contacts,Contact
from lifecycle_msgs.srv import GetState
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_safety_inputs import LiveSafetyInputs
from smartdish_a04_clearance import NOMINAL
from smartdish_robot.product_gazebo_backend import DISH_NAMES,TRAY_TOP,PLATE_HEIGHT
from smartdish_robot.product_physics import ROBOT
from smartdish_e_arch_tf_inputs import POSE_PREFIX

CASES=("normal","cm_inactive","scan_stale","odom_stale","clock_reverse","contact_unexpected",
       "contact_unidentified","tilt","clearance","speed","dish_offset","tf_loss","registration","odom_invalid","pose_invalid")
EXPECTED={
    "cm_inactive":"E_MOVING_SENSOR_OR_GRAPH","scan_stale":"SCAN_FRESHNESS","odom_stale":"ODOM_FRESHNESS",
    "clock_reverse":"CLOCK_EPOCH","contact_unexpected":"CONTACT_OBSERVATION","contact_unidentified":"CONTACT_OBSERVATION",
    "tilt":"ACTUAL_ROBOT_TILT","clearance":"ACTUAL_MOVING_CLEARANCE","speed":"ACTUAL_VELOCITY_LIMIT",
    "dish_offset":"DISH_RELATIVE_POSE_"+DISH_NAMES[0],"tf_loss":"ACTUAL_MOVING_REGISTRATION",
    "registration":"ACTUAL_MOVING_REGISTRATION","odom_invalid":"ARCH_REQUIRED_SENSOR_INPUT_HEALTH",
    "pose_invalid":"ARCH_REQUIRED_SENSOR_INPUT_HEALTH"}
def need(ok,reason):
    if not ok:raise RuntimeError(reason)
def main(case,out):
    need(case in CASES and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true" and not os.environ.get("WSL_DISTRO_NAME") and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","ARCH_DDS_FIXTURE_SCOPE")
    need(os.environ.get("ROS_DOMAIN_ID")==str(100+CASES.index(case)),"ARCH_DDS_DOMAIN")
    source=os.environ["GITHUB_SHA"];run=os.environ["GITHUB_RUN_ID"]
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    rclpy.init()
    nodes=[]
    def create(name):
        n=rclpy.create_node(name);nodes.append(n);return n
    src=create("arch_safety_fixture_source");cm=create("collision_monitor");smooth=create("velocity_smoother")
    obs=create("smartdish_arch_safety_inputs")
    qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
    cm.create_publisher(Twist,"/cmd_vel",qos);smooth.create_publisher(Twist,"/cmd_vel_smoothed",qos)
    cm_state=[3]
    def get_state(_,res):
        res.current_state.id=cm_state[0];res.current_state.label="active" if cm_state[0]==3 else "inactive";return res
    cm.create_service(GetState,"/collision_monitor/get_state",get_state)
    pubs={k:src.create_publisher(t,k,qos_profile_sensor_data) for k,t in (("/scan",LaserScan),("/odom",Odometry),("/clock",Clock),("/arch_fixture/contact",Contacts))}
    pubs["/tf"]=src.create_publisher(TFMessage,"/tf",qos)
    loaded=case=="dish_offset";names=(ROBOT,*DISH_NAMES) if loaded else (ROBOT,)
    for name in names:pubs[POSE_PREFIX+name]=src.create_publisher(TFMessage,POSE_PREFIX+name,qos_profile_sensor_data)
    projection=None
    native=os.environ.get("SMARTDISH_E_TEST_CONTACT_NATIVE")
    if native:
        from smartdish_e_arch_contact_projection import Projection
        projection=Projection(Path(native),os.environ["SMARTDISH_E_TEST_CONTACT_SHA256"])
    collector=LiveSafetyInputs(obs,{"floor":{"lo":[-10,-10,0],"hi":[10,10,0]},"obstacles":[]},
        {"/arch_fixture/contact":{"model":"floor","link":"body","collision":"floor_collision"}},source,run,contact_projection=projection)
    ident=dict(source_sha=source,run_id=run,request_id="fixture-"+case,leg="TO_RETURN" if loaded else "TO_TABLE",goal_uuid="a"*32)
    need(collector.bind(ident,[11,12,13] if loaded else []),"ARCH_FIXTURE_BIND")
    sim=80_000_000_000;counter=0;last=None;baseline=None;final=None
    def st(obj,s):
        obj.sec=s//1_000_000_000;obj.nanosec=s%1_000_000_000
    def transform(pa,ch,s,xyz,q):
        t=TransformStamped();t.header.frame_id=pa;t.child_frame_id=ch;st(t.header.stamp,s)
        t.transform.translation.x,t.transform.translation.y,t.transform.translation.z=xyz
        t.transform.rotation.x,t.transform.rotation.y,t.transform.rotation.z,t.transform.rotation.w=q
        return t
    def send(injected=False):
        nonlocal sim,counter
        sim+=50_000_000;counter+=1
        inj=case if injected else "normal"
        x=9.99 if inj=="clearance" else NOMINAL[0];y=NOMINAL[1]
        q=[math.sin(.05),0.,0.,math.cos(.05)] if inj=="tilt" else [0.,0.,0.,1.]
        clk=Clock();st(clk.clock,sim-1_000_000_000 if inj=="clock_reverse" else sim);pubs["/clock"].publish(clk)
        if inj!="scan_stale":
            s=LaserScan();s.header.frame_id="base_scan";st(s.header.stamp,sim);s.angle_min=-1.;s.angle_max=1.;s.angle_increment=.1;s.range_min=.12;s.range_max=3.5;s.ranges=[1.5]*21;pubs["/scan"].publish(s)
        if inj!="odom_stale":
            o=Odometry();o.header.frame_id="odom";o.child_frame_id="base_footprint";st(o.header.stamp,sim);o.pose.pose.orientation.w=1.
            o.twist.twist.linear.x=.26 if inj=="speed" else float("nan") if inj=="odom_invalid" else .1
            pubs["/odom"].publish(o)
        if inj!="tf_loss":
            v=transform("map","odom",sim,[0.,0.,0.],[0.,0.,0.,1.])
            w=transform("odom","base_footprint",sim,[x-NOMINAL[0]+(.11 if inj=="registration" else 0.),y-NOMINAL[1],0.],[0.,0.,0.,1.])
            pubs["/tf"].publish(TFMessage(transforms=[v,w]))
        raw_q=[0.,0.,0.,0.] if inj=="pose_invalid" else q
        pubs[POSE_PREFIX+ROBOT].publish(TFMessage(transforms=[transform("world",ROBOT,sim,[x,y,0.],raw_q)]))
        if loaded:
            for i,name in enumerate(DISH_NAMES):
                px=x+(.021 if inj=="dish_offset" and i==0 else 0.)
                pubs[POSE_PREFIX+name].publish(TFMessage(transforms=[transform("world",name,sim,[px,y,TRAY_TOP+PLATE_HEIGHT*(i+.5)],[0.,0.,0.,1.])]))
        ct=Contacts();st(ct.header.stamp,sim);h=Contact()
        h.collision1.name="floor::body::floor_collision" if inj not in ("contact_unexpected","contact_unidentified") else "" if inj=="contact_unidentified" else "obstacle::body::collision"
        h.collision2.name="waffle_pi::wheel_left_link::wheel_left_collision"
        h.collision1.id=7;h.collision2.id=127;ct.contacts=[h];pubs["/arch_fixture/contact"].publish(ct)
        if inj=="cm_inactive":cm_state[0]=2
    from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
    executor=None
    def spin_for(seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            for n in nodes:
                if n is obs and executor is not None:executor.spin_once(timeout_sec=0.)
                else:rclpy.spin_once(n,timeout_sec=0.)
            time.sleep(.001)
    def cycle(injected=False):
        send(injected);spin_for(.05);return collector.snapshot()
    try:
        executor=PersistentSafetyExecutor(obs)
        until=time.monotonic()+10
        while time.monotonic()<until:
            # Before discovery, do not advance the fixture source.
            if all(p.get_subscription_count()>0 for p in pubs.values()) and collector.cm.service_is_ready():break
            spin_for(.05)
        else:raise RuntimeError("ARCH_SAFETY_DDS_DISCOVERY")
        until=time.monotonic()+8
        while time.monotonic()<until:
            last=cycle()
            if last["verdict"]["faults_or_missing"]==[] and last["registration_candidate"]["status"]=="EXACT_CURRENT":baseline=last;break
        need(baseline is not None,"ARCH_SAFETY_DDS_BASELINE:"+str(last["verdict"] if last else None))
        if case=="normal":final=baseline
        else:
            until=time.monotonic()+4
            while time.monotonic()<until:
                last=cycle(True)
                if EXPECTED[case] not in last["verdict"]["faults_or_missing"]:continue
                if case=="tf_loss" and last["registration_candidate"]["status"]!="MISSING":continue
                if case=="registration" and last["registration_candidate"]["status"]!="FAIL":continue
                final=last;break
            need(final is not None,"ARCH_SAFETY_DDS_FAULT_NOT_DETECTED:"+case+":"+str(last["verdict"]))
        need(final["motion_authorization"]=="NONE" and final["identity"]==ident,"ARCH_SAFETY_DDS_ID")
        need(not any("/navigate_to_pose/_action/" in n for n,_ in obs.get_service_names_and_types()),"ARCH_FIXTURE_ACTION_PRESENT")
        report=dict(case=case,source_sha=source,run_id=run,scope="ACTUAL_DDS_FIXTURE_NOT_ACTUAL_ROBOT_OR_GAZEBO",
            baseline=baseline,final=final,fixture_publish_calls=counter,velocity_messages_published=0,
            result="ARCH_SAFETY_INPUT_DDS_CASE_PASS",observer_executor="PERSISTENT_SINGLE_THREADED")
        if projection is not None:
            receipt=projection.receipt(source,run,collector.state.contact_counts)
            need(receipt["complete"],"ARCH_FIXTURE_PROJECTION_RECEIPT")
            report["contact_projection"]=receipt
        (out/"result.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print("ARCH_SAFETY_INPUT_DDS_CASE_PASS",case)
    finally:
        if last is not None:(out/"last_snapshot.json").write_text(json.dumps(last,indent=2,allow_nan=False)+"\n")
        try:
            if executor is not None:executor.close()
        finally:
            for n in reversed(nodes):n.destroy_node()
            rclpy.shutdown()
if __name__=="__main__":main(sys.argv[1],sys.argv[2])
