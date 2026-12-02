#!/usr/bin/env python3
"""Same-source isolated ABBA, native generic serialized DDS vs existing Python recorder."""
import argparse,base64,collections,gzip,hashlib,json,os,signal,statistics,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_perf_safety_archive_audit import audit
from smartdish_e_rtf80_spool import records,sha,materialize,need
def digest(v):
    h=hashlib.sha256()
    for b in v:h.update(len(b).to_bytes(4,"little"));h.update(b)
    return h.hexdigest()
def python_receiver(out,args):
    import rclpy
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    from rosidl_runtime_py.utilities import get_message
    from smartdish_e_arch_observation import RawRecorder
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO);node=rclpy.create_node("rtf80_python_spool_receiver");ex=SingleThreadedExecutor();ex.add_node(node)
    recorder=RawRecorder(out/"legacy","a"*40,"fixture",compressed=True);warmed=set();measuring=False;stop=False
    def sig(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,sig);signal.signal(signal.SIGTERM,sig)
    pairs=list(zip(args[::2],args[1::2]));subs=[]
    def cb(t,y,b):
        at=time.monotonic_ns()
        if not measuring:
            warmed.add(t)
            if len(warmed)==len(pairs):(out/"warm").write_text("1")
        else:recorder.offer(t,y,b,at)
    for t,y in pairs:subs.append(node.create_subscription(get_message(y),t,lambda b,t=t,y=y:cb(t,y,b),QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT),raw=True))
    (out/"ready").write_text("1");cpu=wall=0
    try:
        while not stop and recorder.writer_error is None:
            if not measuring and (out/"begin").exists():
                need(len(warmed)==len(pairs),"WARMUP");measuring=True;cpu=time.process_time_ns();wall=time.monotonic_ns();(out/"ack").write_text("1")
            ex.spin_once(timeout_sec=.02)
    finally:
        ex.remove_node(node);ex.shutdown(timeout_sec=2);node.destroy_node();rclpy.shutdown();r=recorder.close()
    r.update(complete=r["recorder_integrity"]=="COMPLETE",cpu_ns=time.process_time_ns()-cpu,elapsed_ns=time.monotonic_ns()-wall)
    (out/"receipt.json").write_text(json.dumps(r))
    return 0 if r["complete"] else 3
def run(a):
    import rclpy
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    from rosidl_runtime_py.utilities import get_message
    _,rows,_=audit(a.archive,a.archive_sha,a.source_sha,a.run_id)
    names={t:"/rtf80_spool_fixture/t"+str(i) for i,t in enumerate(sorted({x[0] for x in rows}))}
    types={names[t]:("rosgraph_msgs/msg/Clock" if t=="/clock" else "ros_gz_interfaces/msg/Contacts") for t in names}
    expected=collections.defaultdict(list)
    for t,_,b in rows:expected[names[t]].append(b)
    args=[x for t,y in types.items() for x in (t,y)]
    rclpy.init();node=rclpy.create_node("rtf80_spool_publisher");results=[]
    def wait_for(fn,proc,seconds):
        until=time.monotonic()+seconds
        while not fn():
            need(proc.poll() is None and time.monotonic()<until,"FIXTURE_TIMEOUT");time.sleep(.025)
    try:
        until=time.monotonic()+2
        while time.monotonic()<until:rclpy.spin_once(node,timeout_sec=.1)
        need(not [x for x in node.get_node_names_and_namespaces() if x[0]!="rtf80_spool_publisher"],"DOMAIN_BUSY")
        pubs={t:node.create_publisher(get_message(y),t,QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT)) for t,y in types.items()}
        with tempfile.TemporaryDirectory(prefix="rtf80-dds-") as d:
            for i,mode in enumerate(("python","native","native","python")):
                out=Path(d)/str(i);out.mkdir()
                cmd=[sys.executable,str(Path(__file__).resolve()),"--receiver",str(out),*args] if mode=="python" else [str(a.native),str(out),*args]
                with (Path(d)/f"{i}.log").open("w+") as log:
                    proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
                    try:
                        wait_for(lambda:(out/"ready").exists() and all(p.get_subscription_count()==1 for p in pubs.values()),proc,15)
                        until=time.monotonic()+6
                        while not (out/"warm").exists():
                            for t,v in expected.items():pubs[t].publish(v[0])
                            need(proc.poll() is None and time.monotonic()<until,"WARMUP");time.sleep(.1)
                        time.sleep(.3);(out/"begin").write_text("1");wait_for(lambda:(out/"ack").exists(),proc,3)
                        start=time.monotonic_ns();anchor=rows[0][1]
                        for t,at,b in rows:
                            remain=start+at-anchor-time.monotonic_ns()
                            if remain>0:time.sleep(remain/1e9)
                            pubs[names[t]].publish(b)
                        time.sleep(.5)
                    finally:
                        if proc.poll() is None:proc.send_signal(signal.SIGINT)
                        try:rc=proc.wait(timeout=20)
                        except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
                    log.seek(0);tail=log.read()[-1500:]
                r=json.loads((out/"receipt.json").read_text());got=collections.defaultdict(list)
                need(rc==0 and r["complete"] and r["dropped"]==0,"RECORDER_RECEIPT:"+tail)
                if mode=="native":
                    p=out/"raw.spool"
                    with p.open("rb") as f:
                        for seq,t,y,b,at in records(f,r["written"]):need(types[t]==y,"TYPE");got[t].append(b)
                    converted=materialize(p,out/"converted.gz",r["written"],sha(p))
                    r["materialized_logical_sha"]=converted["raw_sha256"]
                    r["spool_bytes"]=p.stat().st_size
                else:
                    h=hashlib.sha256();n=0;last=-1
                    with gzip.open(out/"legacy/raw_dds.jsonl.gz","rb") as f:
                        for line in f:
                            h.update(line);x=json.loads(line);n+=1;b=base64.b64decode(x["cdr_base64"],validate=True)
                            need(x["seq"]==n and x["receive_steady_ns"]>=last and types[x["topic"]]==x["ros_type"] and hashlib.sha256(b).hexdigest()==x["cdr_sha256"],"LEGACY_ROW");last=x["receive_steady_ns"];got[x["topic"]].append(b)
                    need(h.hexdigest()==r["raw_sha256"] and n==r["written"],"LEGACY_HASH")
                r.update(mode=mode,exact={t:len(got[t])==len(v) and digest(got[t])==digest(v) for t,v in expected.items()},cpu_per_row_ns=r["cpu_ns"]/r["written"],exit=rc,counts={t:len(v) for t,v in got.items()})
                results.append(r)
                until=time.monotonic()+8
                while any(p.get_subscription_count() for p in pubs.values()):
                    need(time.monotonic()<until,"CLEANUP");time.sleep(.05)
    finally:node.destroy_node();rclpy.shutdown()
    exact=all(all(r["exact"].values()) and set(r["counts"])==set(expected) for r in results)
    v=dict(scope="ACTUAL_ISOLATED_NATIVE_SPOOL_ABBA_NOT_PRODUCT",source_sha=a.source_sha,run_id=a.run_id,archive_sha256=a.archive_sha,rows=len(rows),all_exact=exact,results=results,motion_authorization="NONE",acceptance=False)
    for mode in ("python","native"):v[mode+"_median_cpu_per_row_ns"]=statistics.median(x["cpu_per_row_ns"] for x in results if x["mode"]==mode)
    with a.out.open("x") as f:json.dump(v,f,indent=2,allow_nan=False)
    print(json.dumps(v));return 0 if exact else 3
if __name__=="__main__":
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="227" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","ISOLATED_SCOPE")
    if sys.argv[1]=="--receiver":raise SystemExit(python_receiver(Path(sys.argv[2]),sys.argv[3:]))
    p=argparse.ArgumentParser()
    for k in ("archive","native","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("archive-sha","source-sha","run-id"):p.add_argument("--"+k,required=True)
    raise SystemExit(run(p.parse_args()))
