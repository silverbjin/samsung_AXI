"""D01 bounded graph snapshots. No new ROS participant or authority."""
import json,os,time
from pathlib import Path

TOPICS=("/clock","/odom","/scan")
SCOPE="I5_D01_ACTUAL_PRODUCT_GRAPH_DIAGNOSTIC_NOT_ACCEPTANCE"

def endpoint(info):
    q=info.qos_profile
    def val(key):
        v=getattr(q,key,None)
        return v.name if hasattr(v,"name") else v.nanoseconds if hasattr(v,"nanoseconds") else v
    return dict(node=info.node_name,namespace=info.node_namespace,
        topic_type=info.topic_type,gid=bytes(info.endpoint_gid).hex(),
        qos={k:val(k) for k in ("history","depth","reliability","durability","deadline","lifespan","liveliness","liveliness_lease_duration")})

def task_snapshot(root=Path("/proc/self/task")):
    rows=[];errors=0
    tasks=sorted(root.iterdir(),key=lambda p:p.name)
    for task in tasks[:256]:
        try:
            stat=(task/"stat").read_text().rsplit(")",1)[1].split()
            sched=[int(x) for x in (task/"schedstat").read_text().split()]
            if len(sched)!=3:raise ValueError("schedstat")
            rows.append(dict(tid=int(task.name),comm=(task/"comm").read_text().strip(),
                start_ticks=int(stat[19]),runtime_ns=sched[0],wait_ns=sched[1],timeslices=sched[2]))
        except (OSError,ValueError,IndexError):errors+=1
    return dict(rows=rows,read_errors=errors,truncated=len(tasks)>256)

def snapshot(node,ingress,stage):
    begin=time.monotonic_ns();cpu=time.thread_time_ns()
    topics={}
    for topic in TOPICS:
        pub=node.get_publishers_info_by_topic(topic)
        sub=node.get_subscriptions_info_by_topic(topic)
        topics[topic]=dict(publishers=[endpoint(x) for x in pub[:128]],
            subscribers=[endpoint(x) for x in sub[:128]],
            publisher_count=len(pub),subscriber_count=len(sub),truncated=len(pub)>128 or len(sub)>128)
    try:matched=ingress.sub.get_publisher_count()
    except (AttributeError,RuntimeError):matched=None
    try:pressure=Path("/proc/pressure/cpu").read_text().strip()
    except OSError:pressure=None
    return dict(stage=stage,steady_begin_ns=begin,pid=os.getpid(),topics=topics,
        stop_odom_matched_count=matched,graph_semantics="DISCOVERED_OFFERED_REQUESTED_NOT_PAIRWISE_MATCH_PROOF",
        transport_env={k:os.environ.get(k) for k in ("ROS_DOMAIN_ID","ROS_AUTOMATIC_DISCOVERY_RANGE","RMW_IMPLEMENTATION","FASTDDS_DEFAULT_PROFILES_FILE","FASTRTPS_DEFAULT_PROFILES_FILE")},
        owner_threads=task_snapshot(),cpu_pressure=pressure,
        probe_wall_ns=time.monotonic_ns()-begin,probe_thread_cpu_ns=time.thread_time_ns()-cpu)

class ProductDDSBoundary:
    def __init__(self,node,ingress,out,source,run):
        self.node=node;self.ingress=ingress;self.path=Path(out)/"i5_dds_boundary.json"
        self.source=source;self.run=run;self.rows=[]
    def capture(self,stage):
        if len(self.rows)>=3:return
        try:self.rows.append(snapshot(self.node,self.ingress,stage))
        except Exception as exc:self.rows.append(dict(stage=stage,error=repr(exc),steady_ns=time.monotonic_ns()))
    def close(self):
        body=dict(scope=SCOPE,source_sha=self.source,run_id=self.run,
            motion_authorization="NONE",product_acceptance=False,snapshots=self.rows)
        self.path.write_text(json.dumps(body,indent=2)+"\n")
        return body
