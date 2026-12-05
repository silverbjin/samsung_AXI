#!/usr/bin/env python3
"""No-motion FastDDS diagnostic: verify transport and multi-participant discovery.
No product configuration changes; exact sequences and DDS loss events retained.
"""
import argparse,json,os,pathlib,subprocess,sys,time,hashlib,fcntl
SCOPE="I5_DDS_LOOPBACK_COMPONENT_NO_PRODUCT_MOTION"
XML='''<?xml version="1.0" encoding="UTF-8"?>
<profiles xmlns="http://www.eprosima.com/XMLSchemas/fastRTPS_Profiles">
<transport_descriptors><transport_descriptor><transport_id>i5_udp</transport_id><type>UDPv4</type><maxInitialPeersRange>64</maxInitialPeersRange><interfaceWhiteList><address>127.0.0.1</address></interfaceWhiteList></transport_descriptor></transport_descriptors>
<participant profile_name="i5_udp_only" is_default_profile="true"><rtps><builtin><metatrafficUnicastLocatorList><locator><udpv4><address>127.0.0.1</address></udpv4></locator></metatrafficUnicastLocatorList><initialPeersList><locator><udpv4><address>127.0.0.1</address></udpv4></locator></initialPeersList></builtin><userTransports><transport_id>i5_udp</transport_id></userTransports><useBuiltinTransports>false</useBuiltinTransports></rtps></participant>
</profiles>
'''
def need(x,msg):
    if not x:raise RuntimeError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+"\n")
def worker(out,idx,count):
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from rclpy.event_handler import SubscriptionEventCallbacks
    from rosgraph_msgs.msg import Clock
    from nav_msgs.msg import Odometry
    rclpy.init();node=rclpy.create_node("i5_dds_"+str(idx));loss=[];seen={"clock":[],"odom":[]};state={}
    def callback(k,m):seen[k].append(m.clock.nanosec if k=="clock" else m.header.stamp.nanosec)
    def sub(typ,k):
        return node.create_subscription(typ,"/i5_dds/"+k,lambda m:callback(k,m),qos_profile_sensor_data,event_callbacks=SubscriptionEventCallbacks(message_lost=lambda e:loss.append([k,e.total_count_change])))
    if idx==0:
        pubs=[node.create_publisher(Clock,"/i5_dds/clock",qos_profile_sensor_data),node.create_publisher(Odometry,"/i5_dds/odom",qos_profile_sensor_data)]
    else:subs=[sub(Clock,"clock"),sub(Odometry,"odom")]
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.05)
        graph=len([n for n,_ in node.get_node_names_and_namespaces() if n.startswith("i5_dds_")])
        if graph==count and (idx!=0 or all(p.get_subscription_count()==count-1 for p in pubs)):
            write(out/f"ready_{idx}.json",dict(graph=graph,pid=os.getpid()));break
    else:raise RuntimeError("discovery")
    while not (out/"start").exists() and time.monotonic()<deadline+10:rclpy.spin_once(node,timeout_sec=.05)
    need((out/"start").exists(),"start")
    if idx==0:
        t=time.monotonic()
        for i in range(1,2001):
            c=Clock();c.clock.nanosec=i;pubs[0].publish(c)
            if i%10==0:
                o=Odometry();o.header.stamp.nanosec=i;pubs[1].publish(o)
            wait=t+i*.004-time.monotonic()
            if wait>0:time.sleep(wait)
        state=dict(published_clock=2000,published_odom=200,wall_s=time.monotonic()-t);time.sleep(1)
    else:
        end=time.monotonic()+12
        while time.monotonic()<end and (len(seen["clock"])<2000 or len(seen["odom"])<200):rclpy.spin_once(node,timeout_sec=.02)
        state=dict(clock_count=len(seen["clock"]),odom_count=len(seen["odom"]),clock_exact=seen["clock"]==list(range(1,2001)),odom_exact=seen["odom"]==list(range(10,2001,10)),dds_loss=loss,clock=seen["clock"],odom=seen["odom"])
    write(out/f"result_{idx}.json",state);node.destroy_node();rclpy.shutdown()
def main():
    p=argparse.ArgumentParser();p.add_argument("out",type=pathlib.Path);p.add_argument("--participants",type=int,default=16);p.add_argument("--worker",type=int);a=p.parse_args()
    if a.worker is not None:return worker(a.out,a.worker,a.participants)
    need(os.getuid()!=0 and a.participants in (8,16,24,32),"scope")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
    x,y=lock.stat(),os.fstat(9);need((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);xml=out/"loopback.xml";xml.write_text(XML)
    result=dict(scope=SCOPE,participants=a.participants,xml_sha256=sha(xml),arms={},product_acceptance=False,motion_authorized=False)
    for arm in ("LOCALHOST_DEFAULT","SYSTEM_DEFAULT_LOOPBACK_UDP"):
        d=out/arm;d.mkdir();env=dict(os.environ,ROS_DOMAIN_ID="231",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST" if arm=="LOCALHOST_DEFAULT" else "SYSTEM_DEFAULT",RMW_IMPLEMENTATION="rmw_fastrtps_cpp")
        for k in ("FASTDDS_BUILTIN_TRANSPORTS","FASTRTPS_DEFAULT_PROFILES_FILE","FASTDDS_DEFAULT_PROFILES_FILE","ROS_STATIC_PEERS","ROS_LOCALHOST_ONLY","RMW_FASTRTPS_USE_QOS_FROM_XML"):env.pop(k,None)
        if arm!="LOCALHOST_DEFAULT":env["FASTRTPS_DEFAULT_PROFILES_FILE"]=str(xml)
        before=set(os.listdir("/dev/shm"));jobs=[]
        try:
            for i in range(a.participants):
                with (d/f"node_{i}.log").open("w") as log:
                    jobs.append(subprocess.Popen([sys.executable,__file__,str(d),"--participants",str(a.participants),"--worker",str(i)],env=env,stdout=log,stderr=subprocess.STDOUT))
            deadline=time.monotonic()+35
            while time.monotonic()<deadline and len(list(d.glob("ready_*.json")))<a.participants:
                if any(x.poll() is not None for x in jobs):break
                time.sleep(.1)
            ready=len(list(d.glob("ready_*.json")))
            sockets=subprocess.check_output(["ss","-uapn"],text=True)
            owned=[line for line in sockets.splitlines() if any(f"pid={x.pid}," in line for x in jobs)]
            (d/"sockets.txt").write_text("\n".join(owned)+"\n")
            shm=sorted(n for n in set(os.listdir("/dev/shm"))-before if "fastrtps" in n or "fastdds" in n)
            loopback=bool(owned) and all(line.split()[3].startswith("127.0.0.1:") for line in owned)
            if ready==a.participants:(d/"start").touch()
            for x in jobs:
                try:x.wait(timeout=18)
                except subprocess.TimeoutExpired:break
            rows=[json.loads(f.read_text()) for f in sorted(d.glob("result_*.json")) if f.name!="result_0.json"]
            result["arms"][arm]=dict(ready=ready,receivers=len(rows),exact_receivers=sum(x["clock_exact"] and x["odom_exact"] and not x["dds_loss"] for x in rows),clock_min=min((x["clock_count"] for x in rows),default=0),odom_min=min((x["odom_count"] for x in rows),default=0),dds_loss_events=sum(len(x["dds_loss"]) for x in rows),new_shm_names=shm,udp_socket_count=len(owned),all_bound_loopback=loopback,raw_hashes={f.name:sha(f) for f in d.glob("*.json")},exit_codes=[x.poll() for x in jobs])
        finally:
            for x in jobs:
                if x.poll() is None:x.terminate()
            for x in jobs:
                try:x.wait(timeout=3)
                except subprocess.TimeoutExpired:x.kill();x.wait()
        write(out/"receipt.json",result)
    print(json.dumps(result))
if __name__=="__main__":main()
