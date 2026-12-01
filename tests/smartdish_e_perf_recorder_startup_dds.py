#!/usr/bin/env python3
"""DDS discovery/startup A/B: active publishers before recorder creation.

No product commands, no Gazebo, no change to production timeouts or QoS.
During startup publication is ungated; after discovery, exact CDR comparison
uses a separate measured window. Absence before matching is not a DDS loss.
"""
import base64,collections,gzip,hashlib,json,os,pathlib,signal,subprocess,sys,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_perf_executor_bench import admission,workload,qos,require
BENCH=ROOT/"scripts/smartdish_e_perf_executor_bench.py"
def main():
    admission()
    archive=pathlib.Path(sys.argv[1]);sha,pin=sys.argv[2:4];output=pathlib.Path(sys.argv[4])
    config,rows,original=workload(archive,sha)
    require(len(rows)>0,"WORKLOAD")
    expected=collections.defaultdict(list)
    for _,topic,raw in rows:expected[topic].append(hashlib.sha256(raw).hexdigest())
    import rclpy
    from rosidl_runtime_py.utilities import get_message
    rclpy.init();guard=rclpy.create_node("perf_startup_domain_probe")
    try:
        until=time.monotonic()+2
        while time.monotonic()<until:rclpy.spin_once(guard,timeout_sec=.1)
        require(not [x for x in guard.get_node_names_and_namespaces() if x[0]!="perf_startup_domain_probe"],"DOMAIN_BUSY")
        results=[]
        with tempfile.TemporaryDirectory(prefix="perf-startup-") as d:
            root=pathlib.Path(d);cfg=root/"manifest.json";cfg.write_text(json.dumps(config))
            for trial,mode in enumerate(("legacy","persistent","persistent","legacy")):
                out=root/str(trial);out.mkdir()
                # Split active publishers by source group; same manifest/QoS.
                bridge=rclpy.create_node("perf_startup_bridge")
                other=rclpy.create_node("perf_startup_other")
                # Source topic indices are from the immutable original manifest:
                # 0 scan,1 odom,2 clock,6-9 pose,10-37 contact.
                def owner(topic):
                    i=int(topic.rsplit("t",1)[-1])
                    return bridge if i in (0,1,2) or 6<=i<=37 else other
                pubs={x["topic"]:owner(x["topic"]).create_publisher(get_message(x["type"]),x["topic"],qos(x["qos"])) for x in config if x["topic"] in expected}
                proc=None
                try:
                    # Publishers are active before the receiver is even spawned.
                    warm=time.monotonic_ns()
                    for offset,topic,raw in rows:
                        if offset>=500_000_000:break
                        delay=warm+offset-time.monotonic_ns()
                        if delay>0:time.sleep(delay/1e9)
                        pubs[topic].publish(raw)
                    child_start=time.monotonic_ns()
                    proc=subprocess.Popen([sys.executable,str(BENCH),"--receiver",str(cfg),str(out),pin,mode])
                    first_match={};ready_at=None;last_poll=0
                    # No waiting for discovery while the original cadence plays.
                    start=child_start
                    for offset,topic,raw in rows:
                        delay=start+offset-time.monotonic_ns()
                        if delay>0:time.sleep(delay/1e9)
                        now=time.monotonic_ns()
                        if now-last_poll>=20_000_000:
                            last_poll=now
                            if ready_at is None and (out/"ready").is_file():ready_at=now
                            for k,p in pubs.items():
                                if k not in first_match and p.get_subscription_count()==1:first_match[k]=now
                        pubs[topic].publish(raw)
                    end=time.monotonic()+4
                    while not (len(first_match)==len(pubs) and ready_at is not None):
                        now=time.monotonic_ns()
                        if ready_at is None and (out/"ready").is_file():ready_at=now
                        for k,p in pubs.items():
                            if k not in first_match and p.get_subscription_count()==1:first_match[k]=now
                        require(proc.poll() is None and time.monotonic()<end,"STARTUP_MATCH")
                        time.sleep(.02)
                    time.sleep(.5)
                    measurement_start=time.monotonic_ns()
                    for offset,topic,raw in rows:
                        delay=measurement_start+offset-time.monotonic_ns()
                        if delay>0:time.sleep(delay/1e9)
                        pubs[topic].publish(raw)
                    time.sleep(.5)
                finally:
                    if proc is not None:
                        if proc.poll() is None:proc.send_signal(signal.SIGINT)
                        try:rc=proc.wait(timeout=15)
                        except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
                    else:rc=None
                    bridge.destroy_node();other.destroy_node()
                require(rc==0,"RECEIVER_EXIT")
                receipt=json.loads((out/"metrics.json").read_text())["receipt"]
                raw_hash=hashlib.sha256();first={};pre=collections.Counter();actual=collections.defaultdict(list);n=0;last=-1
                with gzip.open(out/"raw"/receipt["raw_file"],"rb") as f:
                    for line in f:
                        n+=1;raw_hash.update(line);j=json.loads(line)
                        now=j["receive_steady_ns"];require(j["seq"]==n and now>=last,"SEQUENCE");last=now
                        digest=hashlib.sha256(base64.b64decode(j["cdr_base64"],validate=True)).hexdigest()
                        require(digest==j["cdr_sha256"],"CDR_SHA");topic=j["topic"]
                        first.setdefault(topic,now)
                        if now<measurement_start:pre[topic]+=1
                        else:actual[topic].append(digest)
                require(n==receipt["received"]==receipt["written"] and not receipt["dropped"] and raw_hash.hexdigest()==receipt["raw_sha256"],"RAW_RECEIPT")
                # New publisher measurement is per-topic, not cross-topic order.
                delay={k:(first[k]-child_start)/1e6 if k in first else None for k in pubs}
                match={k:(v-child_start)/1e6 for k,v in first_match.items()}
                result=dict(mode=mode,trial=trial,ready_observed_ms=(ready_at-child_start)/1e6,
                    first_match_observed_ms=match,first_rx_ms=delay,startup_counts=dict(pre),
                    startup_missing=sorted(set(pubs)-set(pre)),matched_window_expected=len(rows),
                    matched_window_received=sum(map(len,actual.values())),matched_window_exact=actual==expected,
                    queue_high_water=receipt["queue_high_water"],drop=receipt["dropped"],child_exit=rc)
                results.append(result)
                # Both publisher nodes and child are owned by this fixture.
                end=time.monotonic()+8
                while any(x[0]!="perf_startup_domain_probe" for x in guard.get_node_names_and_namespaces()):
                    require(time.monotonic()<end,"GRAPH_CLEANUP");rclpy.spin_once(guard,timeout_sec=.05)
    finally:guard.destroy_node();rclpy.shutdown()
    answer=dict(scope="ACTUAL_DDS_STARTUP_AB_NOT_PRODUCT",source_sha=pin,original_run=original,
        manifest_count=len(config),active_topics=len(expected),results=results,
        all_matched_exact=all(x["matched_window_exact"] for x in results),
        notes=["Startup pre-match loss is not quantified; first-match is sampled.",
               "Isolated Owner DDS cannot reproduce CI host or Gazebo bridge discovery exactly."],
        motion_authorization="NONE",acceptance=False)
    with output.open("x") as f:json.dump(answer,f,indent=2)
    print(json.dumps(answer,separators=(",",":")))
    return 0 if answer["all_matched_exact"] else 3
if __name__=="__main__":raise SystemExit(main())
