#!/usr/bin/env python3
"""Replay real archived loaded-route CDR in isolated namespace, no product nodes.
Two receiver contracts: original Odom depth 5, mixed raw ingress depth 16.
32 participants; baseline and loopback UDP. No safety or product gate change.
"""
import argparse,collections,fcntl,hashlib,json,os,pathlib,subprocess,sys,time
from smartdish_mvp_i5_dds_transport_component import XML,sha,write,need
from smartdish_mvp_i3_workload import build,SOURCE,RUN,SPOOL
from smartdish_e_rtf80_spool import records
SCOPE="I5_ARCHIVED_LOADED_DDS_TRANSPORT_NO_MOTION"
PREFIX="/i5_dds_actual"
def work(root):
    m=build(root);w=m["windows"]["TO_RETURN"];sp=root/"a04_live/session/architecture_shadow/raw/raw.spool"
    # Exact first 12 seconds of the already independently reviewed loaded leg.
    start=w["start_ns"];end=min(start+12_000_000_000,w["end_ns"])
    rows=[];dig={};types={};counts=collections.Counter()
    with sp.open("rb") as f:
        for _,t,typ,b,at in records(f,m["spool_records"]):
            if t not in w["topics"] or not start<=at<=end:continue
            rows.append((t,typ,b,at));types[t]=typ;counts[t]+=1
            dig.setdefault(t,hashlib.sha256()).update(hashlib.sha256(b).digest())
    need(sha(sp)==SPOOL and all(counts[t]>0 for t in ("/clock","/odom","/scan")),"source")
    need(sum(len(b) for _,_,b,_ in rows)<128*1024*1024,"memory cap")
    return rows,{t:dict(type=types[t],count=n,digest=dig[t].hexdigest()) for t,n in counts.items()},dict(source_sha=SOURCE,run_id=RUN,spool_sha256=SPOOL,start_ns=start,end_ns=end,records=len(rows),bytes=sum(len(b) for _,_,b,_ in rows))
def worker(out,idx,count,root):
    import rclpy
    from rclpy.qos import qos_profile_sensor_data,QoSProfile,HistoryPolicy,ReliabilityPolicy,DurabilityPolicy
    from rclpy.event_handler import SubscriptionEventCallbacks
    from rosidl_runtime_py.utilities import get_message
    m=json.loads((out.parent/"workload.json").read_text());topics=m["topics"]
    rclpy.init();node=rclpy.create_node("i5_actual_"+str(idx));seen=collections.Counter();dig={};loss=[];subs=[];pubs={}
    want={"/odom":topics["/odom"]} if idx==1 else topics if idx==2 else {}
    def receive(t,b):
        seen[t]+=1;dig[t].update(hashlib.sha256(b).digest())
    if idx==0:
        rows,expected,source=work(root);need(expected==topics and source==m["source"],"workload drift")
        pubs={t:node.create_publisher(get_message(v["type"]),PREFIX+t,qos_profile_sensor_data) for t,v in topics.items()}
    elif want:
        qos=QoSProfile(history=HistoryPolicy.KEEP_LAST,depth=5 if idx==1 else 16,reliability=ReliabilityPolicy.BEST_EFFORT,durability=DurabilityPolicy.VOLATILE)
        for t,v in want.items():
            dig[t]=hashlib.sha256()
            subs.append(node.create_subscription(get_message(v["type"]),PREFIX+t,lambda b,t=t:receive(t,b),qos,raw=True,event_callbacks=SubscriptionEventCallbacks(message_lost=lambda e,t=t:loss.append([t,e.total_count_change]))))
    deadline=time.monotonic()+50
    while time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.05)
        graph=len([n for n,_ in node.get_node_names_and_namespaces() if n.startswith("i5_actual_")])
        if graph==count and (idx!=0 or all(p.get_subscription_count()==(2 if t=="/odom" else 1) for t,p in pubs.items())):
            write(out/f"ready_{idx}.json",dict(graph=graph,pid=os.getpid()));break
    else:raise RuntimeError("discovery")
    while not (out/"start").exists() and time.monotonic()<deadline+10:rclpy.spin_once(node,timeout_sec=.05)
    need((out/"start").exists(),"start")
    if idx==0:
        origin=rows[0][3];start=time.monotonic_ns();sent=collections.Counter();max_late=0
        for t,typ,b,at in rows:
            due=start+at-origin;delay=(due-time.monotonic_ns())/1e9
            if delay>0:time.sleep(delay)
            max_late=max(max_late,time.monotonic_ns()-due)
            pubs[t].publish(b);sent[t]+=1
        write(out/"result_0.json",dict(sent=dict(sent),wall_ns=time.monotonic_ns()-start,max_lateness_ns=max_late))
        time.sleep(2)
    elif want:
        end=time.monotonic()+19
        while time.monotonic()<end and not all(seen[t]>=v["count"] for t,v in want.items()):rclpy.spin_once(node,timeout_sec=.02)
        result={t:dict(count=seen[t],digest=dig[t].hexdigest(),exact=seen[t]==v["count"] and dig[t].hexdigest()==v["digest"]) for t,v in want.items()}
        write(out/f"result_{idx}.json",dict(topics=result,loss=loss,exact=all(v["exact"] for v in result.values()) and not loss,depth=5 if idx==1 else 16))
    else:
        end=time.monotonic()+16
        while time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.2)
        write(out/f"result_{idx}.json",dict(idle=True))
    node.destroy_node();rclpy.shutdown()
def main():
    p=argparse.ArgumentParser();p.add_argument("out",type=pathlib.Path);p.add_argument("--participants",type=int,default=32);p.add_argument("--worker",type=int);a=p.parse_args()
    root=pathlib.Path.home()/".local/state/smartdish-e-product"/SOURCE/"runs"/RUN
    if a.worker is not None:return worker(a.out,a.worker,a.participants,root)
    need(os.getuid()!=0 and a.participants==32,"scope")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock";x,y=lock.stat(),os.fstat(9);need((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);xml=out/"loopback.xml";xml.write_text(XML)
    need(sha(xml)=="b79a5748aad6e86876ca6a601bcfdbafbbb5e5bd7c9a7d61179b0f4305014379","profile drift")
    _,topics,source=work(root);write(out/"workload.json",dict(topics=topics,source=source))
    result=dict(scope=SCOPE,source=source,workload_sha256=sha(out/"workload.json"),xml_sha256=sha(xml),arms={},product_acceptance=False,motion_authorized=False)
    for arm in ("LOCALHOST_DEFAULT","SYSTEM_DEFAULT_LOOPBACK_UDP"):
        d=out/arm;d.mkdir();env=dict(os.environ,ROS_DOMAIN_ID="231",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST" if arm=="LOCALHOST_DEFAULT" else "SYSTEM_DEFAULT",RMW_IMPLEMENTATION="rmw_fastrtps_cpp")
        for k in ("FASTDDS_BUILTIN_TRANSPORTS","FASTRTPS_DEFAULT_PROFILES_FILE","FASTDDS_DEFAULT_PROFILES_FILE","ROS_STATIC_PEERS","ROS_LOCALHOST_ONLY","RMW_FASTRTPS_USE_QOS_FROM_XML"):env.pop(k,None)
        if arm!="LOCALHOST_DEFAULT":env["FASTRTPS_DEFAULT_PROFILES_FILE"]=str(xml)
        before=set(os.listdir("/dev/shm"));jobs=[]
        try:
            for i in range(a.participants):
                with (d/f"node_{i}.log").open("w") as log:jobs.append(subprocess.Popen([sys.executable,__file__,str(d),"--participants",str(a.participants),"--worker",str(i)],env=env,stdout=log,stderr=subprocess.STDOUT))
            deadline=time.monotonic()+55
            while time.monotonic()<deadline and len(list(d.glob("ready_*.json")))<a.participants:
                if any(x.poll() is not None for x in jobs):break
                time.sleep(.1)
            ready=len(list(d.glob("ready_*.json")));sockets=subprocess.check_output(["ss","-uapn"],text=True)
            owned=[line for line in sockets.splitlines() if any(f"pid={x.pid}," in line for x in jobs)]
            (d/"sockets.txt").write_text("\n".join(owned)+"\n")
            shm=sorted(n for n in set(os.listdir("/dev/shm"))-before if "fastrtps" in n or "fastdds" in n)
            loopback=bool(owned) and all(line.split()[3].startswith("127.0.0.1:") for line in owned)
            if ready==a.participants:(d/"start").touch()
            for x in jobs:
                try:x.wait(timeout=24)
                except subprocess.TimeoutExpired:break
            rows={i:json.loads((d/f"result_{i}.json").read_text()) for i in range(3) if (d/f"result_{i}.json").exists()}
            result["arms"][arm]=dict(ready=ready,results=rows,new_shm_names=shm,udp_socket_count=len(owned),all_bound_loopback=loopback,raw_hashes={f.name:sha(f) for f in d.glob("*.json")},socket_sha256=sha(d/"sockets.txt"),exit_codes=[x.poll() for x in jobs])
        finally:
            for x in jobs:
                if x.poll() is None:x.terminate()
            for x in jobs:
                try:x.wait(timeout=3)
                except subprocess.TimeoutExpired:x.kill();x.wait()
        write(out/"receipt.json",result)
    print(json.dumps(result))
if __name__=="__main__":main()
