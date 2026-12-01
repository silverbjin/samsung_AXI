#!/usr/bin/env python3
"""Isolated DDS executor A/B using archived CDR, no product topics or commands."""
import argparse,base64,collections,gzip,hashlib,json,os,pathlib,signal,statistics,subprocess,sys,tarfile,tempfile,time
from smartdish_e_arch_observation import RawRecorder

PREFIX="a04_live/session/architecture_shadow/"
def require(ok,why):
    if not ok:raise RuntimeError(why)
def admission():
    require(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="223"
            and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","FIXTURE_SCOPE")
def qos(kind):
    from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
    return QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT if kind=="sensor" else ReliabilityPolicy.RELIABLE,
                      durability=DurabilityPolicy.TRANSIENT_LOCAL if kind=="transient" else DurabilityPolicy.VOLATILE)
def workload(path,sha):
    with path.open("rb") as f:require(hashlib.file_digest(f,"sha256").hexdigest()==sha,"ARCHIVE_HASH")
    with tarfile.open(path,"r:gz") as t:
        manifest=json.load(t.extractfile(PREFIX+"manifest.json"))
        receipt=json.load(t.extractfile(PREFIX+"raw/receipt.json"))
        events=[json.loads(x) for x in t.extractfile("a04_live/session/raw_stop/nav_events.jsonl")]
        start=next(x["steady_ns"] for x in events if x["leg"]=="TO_RETURN" and x["kind"]=="accepted")+10_000_000_000
        end=start+5_000_000_000
        names={x["topic"]:"/perf_executor_fixture/t"+str(i) for i,x in enumerate(manifest)}
        config=[dict(x,topic=names[x["topic"]]) for x in manifest]
        rows=[];h=hashlib.sha256();i=0
        with t.extractfile(PREFIX+"raw/"+receipt["raw_file"]) as f,gzip.GzipFile(fileobj=f) as g:
            for line in g:
                h.update(line);i+=1;j=json.loads(line);require(j["seq"]==i,"SEQ")
                payload=base64.b64decode(j["cdr_base64"],validate=True)
                require(hashlib.sha256(payload).hexdigest()==j["cdr_sha256"],"CDR")
                if start<=j["receive_steady_ns"]<end:
                    rows.append((j["receive_steady_ns"]-start,names[j["topic"]],payload))
        require(i==receipt["received"]==receipt["written"] and h.hexdigest()==receipt["raw_sha256"],"RAW_SHA")
        require(1000<=len(rows)<=12000 and all(a[0]<=b[0] for a,b in zip(rows,rows[1:])),"WORKLOAD")
        return config,rows,receipt["run_id"]
def receiver(config,out,pin,mode):
    import rclpy
    from rclpy.signals import SignalHandlerOptions
    from rclpy.executors import SingleThreadedExecutor
    from rosidl_runtime_py.utilities import get_message
    stop=False
    def on_signal(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,on_signal);signal.signal(signal.SIGTERM,on_signal)
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node("perf_executor_receiver")
    recorder=RawRecorder(out/"raw",pin,"executor-fixture",compressed=True)
    ex=None;metrics=None
    try:
        for item in json.loads(config.read_text()):
            def callback(raw,item=item):
                recorder.offer(item["topic"],item["type"],raw,time.monotonic_ns())
            node.create_subscription(get_message(item["type"]),item["topic"],callback,qos(item["qos"]),raw=True)
        if mode=="persistent":
            ex=SingleThreadedExecutor();require(ex.add_node(node),"ADD_NODE")
        c=time.process_time_ns();s=time.thread_time_ns();w=time.monotonic_ns();spins=0
        (out/"ready").write_text("ready")
        while not stop and recorder.writer_error is None:
            if ex is None:rclpy.spin_once(node,timeout_sec=.05)
            else:ex.spin_once(timeout_sec=.05)
            spins+=1
        metrics=dict(process_cpu_ns=time.process_time_ns()-c,main_cpu_ns=time.thread_time_ns()-s,
                     elapsed_ns=time.monotonic_ns()-w,spins=spins)
    finally:
        try:
            if ex is not None:ex.remove_node(node);require(ex.shutdown(timeout_sec=2),"EXECUTOR_SHUTDOWN")
            node.destroy_node();rclpy.shutdown()
        finally:
            receipt=recorder.close()
    (out/"metrics.json").write_text(json.dumps(metrics|dict(receipt=receipt)))
    return 0 if receipt["recorder_integrity"]=="COMPLETE" else 1
def audit(out,expected):
    r=json.loads((out/"metrics.json").read_text());receipt=r["receipt"];seen=collections.defaultdict(list);h=hashlib.sha256();i=0;last=0
    with gzip.open(out/"raw"/receipt["raw_file"],"rb") as f:
        for line in f:
            h.update(line);i+=1;j=json.loads(line);require(j["seq"]==i and j["receive_steady_ns"]>=last,"ORDER_OR_TIME");last=j["receive_steady_ns"]
            payload=base64.b64decode(j["cdr_base64"],validate=True);digest=hashlib.sha256(payload).hexdigest()
            require(digest==j["cdr_sha256"],"CDR_SHA");seen[j["topic"]].append(digest)
    require(h.hexdigest()==receipt["raw_sha256"] and i==receipt["received"]==receipt["written"] and not receipt["dropped"],"RECORDER_INTEGRITY")
    r.update(per_topic_exact=seen==expected,expected=sum(map(len,expected.values())),received=i,
             topic_counts={k:len(v) for k,v in seen.items()})
    if "main_cpu_ns" in r:r["main_cpu_per_received_ns"]=r["main_cpu_ns"]/max(1,i)
    return r
def experiment(config,rows,pin,output):
    import rclpy
    from rosidl_runtime_py.utilities import get_message
    expected=collections.defaultdict(list)
    for _,topic,payload in rows:expected[topic].append(hashlib.sha256(payload).hexdigest())
    results=[]
    with tempfile.TemporaryDirectory(prefix="perf-executor-") as d:
        root=pathlib.Path(d);cfg=root/"config.json";cfg.write_text(json.dumps(config))
        rclpy.init();node=rclpy.create_node("perf_executor_publisher")
        try:
            until=time.monotonic()+2
            while time.monotonic()<until:rclpy.spin_once(node,timeout_sec=.1)
            require(not [x for x in node.get_node_names_and_namespaces() if x[0]!="perf_executor_publisher"],"DOMAIN_BUSY")
            pubs={x["topic"]:node.create_publisher(get_message(x["type"]),x["topic"],qos(x["qos"])) for x in config if x["topic"] in expected}
            for k,mode in enumerate(("legacy","persistent","persistent","legacy")):
                out=root/str(k);out.mkdir()
                proc=subprocess.Popen([sys.executable,str(pathlib.Path(__file__).resolve()),"--receiver",str(cfg),str(out),pin,mode])
                try:
                    until=time.monotonic()+15
                    while not ((out/"ready").is_file() and all(p.get_subscription_count()==1 for p in pubs.values())):
                        require(proc.poll() is None and time.monotonic()<until,"DISCOVERY")
                        time.sleep(.02)
                    start=time.monotonic_ns();late=[]
                    for offset,topic,payload in rows:
                        remain=start+offset-time.monotonic_ns()
                        if remain>0:time.sleep(remain/1e9)
                        late.append(max(0,time.monotonic_ns()-start-offset))
                        pubs[topic].publish(payload)
                    publish_ns=time.monotonic_ns()-start
                    time.sleep(.5)
                finally:
                    if proc.poll() is None:proc.send_signal(signal.SIGINT)
                    try:rc=proc.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        proc.kill();proc.wait();raise
                require(rc==0,"RECEIVER_EXIT")
                r=audit(out,expected);r.update(mode=mode,publish_ns=publish_ns,publisher_late_median_ns=statistics.median(late),publisher_late_max_ns=max(late));results.append(r)
                until=time.monotonic()+8
                while any(p.get_subscription_count() for p in pubs.values()):
                    require(time.monotonic()<until,"DISCOVERY_CLEANUP");time.sleep(.05)
        finally:
            node.destroy_node();rclpy.shutdown()
    result=dict(scope="ACTUAL_DDS_FIXTURE_NOT_PRODUCT",source_sha=pin,manifest_count=len(config),expected=len(rows),results=results,
                all_exact=all(r["per_topic_exact"] for r in results),motion_authorization="NONE",acceptance=False)
    for mode in ("legacy","persistent"):
        result[mode+"_main_cpu_per_row_ns"]=statistics.median(r["main_cpu_per_received_ns"] for r in results if r["mode"]==mode)
    with output.open("x") as f:json.dump(result,f,indent=2)
    print(json.dumps(result,separators=(",",":")))
    return 0 if result["all_exact"] else 3
def main():
    admission()
    if len(sys.argv)==6 and sys.argv[1]=="--receiver":
        return receiver(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]),sys.argv[4],sys.argv[5])
    p=argparse.ArgumentParser();p.add_argument("archive",type=pathlib.Path);p.add_argument("archive_sha");p.add_argument("source_sha");p.add_argument("out",type=pathlib.Path);a=p.parse_args()
    cfg,rows,run=workload(a.archive,a.archive_sha)
    return experiment(cfg,rows,a.source_sha,a.out)
if __name__=="__main__":raise SystemExit(main())
