#!/usr/bin/env python3
"""Actual production recorder qualification with isolated remapped archive CDR."""
import collections,hashlib,json,os,pathlib,signal,subprocess,sys,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_perf_executor_bench import admission,workload,qos,audit,require
def main():
    admission()
    source=pathlib.Path(sys.argv[1]);sha,pin=sys.argv[2:4];output=pathlib.Path(sys.argv[4])
    config,rows,original=workload(source,sha)
    import rclpy
    from rosidl_runtime_py.utilities import get_message
    expected=collections.defaultdict(list)
    for _,topic,raw in rows:expected[topic].append(hashlib.sha256(raw).hexdigest())
    rclpy.init();node=rclpy.create_node("perf_recorder_qualifier")
    try:
        until=time.monotonic()+2
        while time.monotonic()<until:rclpy.spin_once(node,timeout_sec=.1)
        require(not [x for x in node.get_node_names_and_namespaces() if x[0]!="perf_recorder_qualifier"],"DOMAIN_BUSY")
        pubs={x["topic"]:node.create_publisher(get_message(x["type"]),x["topic"],qos(x["qos"])) for x in config if x["topic"] in expected}
        with tempfile.TemporaryDirectory(prefix="perf-qualify-") as d:
            root=pathlib.Path(d);cfg=root/"manifest.json";cfg.write_text(json.dumps(config))
            def start(out):
                return subprocess.Popen([sys.executable,str(ROOT/"scripts/smartdish_e_arch_recorder_node.py"),
                    "--manifest",str(cfg),"--out",str(out/"raw"),"--source-sha",pin,"--run-id","qualify","--gzip"])
            def ready(proc,out):
                end=time.monotonic()+15
                while not ((out/"raw/ready.json").is_file() and all(p.get_subscription_count()==1 for p in pubs.values())):
                    require(proc.poll() is None and time.monotonic()<end,"DISCOVERY");time.sleep(.02)
            def clear():
                end=time.monotonic()+8
                while any(p.get_subscription_count() for p in pubs.values()):
                    require(time.monotonic()<end,"CLEANUP");time.sleep(.05)
            def stop(proc,sig):
                if proc.poll() is None:proc.send_signal(sig)
                try:return proc.wait(timeout=15)
                except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
            normal=root/"normal";normal.mkdir();proc=start(normal)
            try:
                ready(proc,normal);start_ns=time.monotonic_ns()
                for offset,topic,raw in rows:
                    wait=start_ns+offset-time.monotonic_ns()
                    if wait>0:time.sleep(wait/1e9)
                    pubs[topic].publish(raw)
                time.sleep(.5)
            finally:rc=stop(proc,signal.SIGINT)
            require(rc==0,"NOMINAL_EXIT")
            # Audit helper expects a metrics receipt; this qualification records
            # integrity only, not an additional CPU performance measurement.
            receipt=json.loads((normal/"raw/receipt.json").read_text())
            (normal/"metrics.json").write_text(json.dumps(dict(receipt=receipt)))
            result=audit(normal,expected)
            require(result["per_topic_exact"],"NOMINAL_CDR")
            clear()
            interrupted=root/"interrupted";interrupted.mkdir();proc=start(interrupted)
            try:
                ready(proc,interrupted)
                for _,topic,raw in rows[:20]:pubs[topic].publish(raw)
                time.sleep(.2)
            finally:rc=stop(proc,signal.SIGKILL)
            require(rc==-signal.SIGKILL and not (interrupted/"raw/receipt.json").exists(),"INTERRUPT_MUST_NOT_SEAL")
            # SIGKILL cannot send DDS participant disposal. A surviving publisher
            # can retain a matched endpoint until the middleware lease expires.
            stale_matches=sum(p.get_subscription_count() for p in pubs.values())
        answer=dict(scope="ACTUAL_RECORDER_QUALIFICATION_NOT_PRODUCT",source_sha=pin,original_run=original,
                    normal=result,interrupted=dict(exit=rc,receipt_exists=False,admission="REJECT_MISSING_RECEIPT",
                    immediate_old_participant_matches=stale_matches),
                    motion_authorization="NONE",acceptance=False)
    finally:node.destroy_node();rclpy.shutdown()
    # Check a new participant after both owned processes have exited. A stale
    # cached endpoint on the old publisher is not a living OS process.
    rclpy.init();probe=rclpy.create_node("perf_recorder_post_interrupt")
    try:
        until=time.monotonic()+2
        while time.monotonic()<until:rclpy.spin_once(probe,timeout_sec=.1)
        nodes=[x for x in probe.get_node_names_and_namespaces() if x[0]!="perf_recorder_post_interrupt"]
        topics=[x for x in probe.get_topic_names_and_types() if x[0].startswith("/perf_executor_fixture/")]
        answer["fresh_graph"]=dict(other_nodes=nodes,fixture_topics=topics,clear=not nodes and not topics)
    finally:probe.destroy_node();rclpy.shutdown()
    with output.open("x") as f:json.dump(answer,f,indent=2)
    print(json.dumps(answer,separators=(",",":")))
    return 0 if answer["fresh_graph"]["clear"] else 3
if __name__=="__main__":raise SystemExit(main())
