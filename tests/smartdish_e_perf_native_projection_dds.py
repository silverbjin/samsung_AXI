#!/usr/bin/env python3
"""Real DDS contact projection ABBA, no product topic or motion authority."""
import collections,hashlib,json,os,pathlib,signal,statistics,subprocess,sys,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_perf_safety_archive_audit import audit
from smartdish_e_perf_native_projection_bench import Native,python_project,need
from smartdish_e_perf_native_projection_full_replay import apply
from smartdish_e_arch_safety_inputs import SafetyInputState

def admission():
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="225" and
         os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","ISOLATED_SCOPE")
def topic_map(sources):
    return {"/clock":"/perf_native_fixture/clock",**{t:"/perf_native_fixture/c"+str(i) for i,t in enumerate(sorted(sources))}}
def digest(values):
    h=hashlib.sha256()
    for v in values:h.update((json.dumps(v,ensure_ascii=True,separators=(",",":"))+"\n").encode())
    return h.hexdigest()
def receiver(cfg,out,library,mode):
    import rclpy
    from rclpy.signals import SignalHandlerOptions
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.qos import qos_profile_sensor_data
    from rosgraph_msgs.msg import Clock
    from ros_gz_interfaces.msg import Contacts
    sources=json.loads(cfg.read_text());names=topic_map(sources)
    state=SafetyInputState();state.active=True;seen=collections.defaultdict(list)
    callback_ns=collections.Counter();first_fault=None;errors=[];stop=False
    warmed=set();measuring=False;active_topics={"/clock","/smartdish/a04/contact/c000","/smartdish/a04/contact/c025"}
    warm_file=out/"warm_seen.json";begin_file=out/"measure_begin";ack_file=out/"measure_ack"
    from smartdish_e_arch_contact_projection import Projection,sha
    native=Projection(library,sha(library)) if mode=="native_contact" else None
    def sig(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,sig);signal.signal(signal.SIGTERM,sig)
    def callback(t,m):
        nonlocal first_fault,stop
        # Fixture-only preflight: prove actual callback receipt, not just graph match.
        # No warm-up message is counted as measured safety evidence.
        if not measuring:
            if t in active_topics and t not in warmed:
                warmed.add(t);warm_file.write_text(json.dumps(sorted(warmed)))
            return
        at=time.monotonic();start=time.thread_time_ns()
        try:
            if t=="/clock":
                st=m.clock;value=(st.sec,st.nanosec,());state.on_clock(m,at)
            elif native is None:
                st=m.header.stamp
                value=(st.sec,st.nanosec,tuple((str(c.collision1.name),str(c.collision2.name)) for c in m.contacts))
                state.on_contact(m,t,sources[t],at)
            else:
                msg=native.decode(m);st=msg.header.stamp
                value=(st.sec,st.nanosec,tuple((c.collision1.name,c.collision2.name) for c in msg.contacts))
                state.on_contact(msg,t,sources[t],at)
            seen[t].append(value)
            if first_fault is None and state.contact_fault is not None:
                first_fault=dict(topic=t,value=value,reason=state.contact_fault)
        except Exception as exc:
            errors.append(type(exc).__name__+":"+str(exc));stop=True
        finally:callback_ns[t]+=time.thread_time_ns()-start
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node("perf_native_receiver");ex=SingleThreadedExecutor()
    try:
        for t,name in names.items():
            node.create_subscription(Clock if t=="/clock" else Contacts,name,
                lambda m,t=t:callback(t,m),qos_profile_sensor_data,raw=(native is not None and t!="/clock"))
        need(ex.add_node(node),"ADD_NODE")
        (out/"ready").write_text("ready")
        start=time.monotonic_ns();cpu=time.thread_time_ns()
        while not stop:
            if not measuring and begin_file.exists():
                need(warmed==active_topics,"WARMUP_MISSING")
                measuring=True;start=time.monotonic_ns();cpu=time.thread_time_ns();ack_file.write_text("ack")
            ex.spin_once(timeout_sec=.02)
        elapsed=time.monotonic_ns()-start;main_cpu=time.thread_time_ns()-cpu
    finally:
        ex.remove_node(node);need(ex.shutdown(timeout_sec=2),"SHUTDOWN")
        node.destroy_node();rclpy.shutdown()
    result=dict(mode=mode,received_values=dict(seen),counts={t:len(v) for t,v in seen.items()},digests={t:digest(v) for t,v in seen.items()},
        callback_cpu_ns=dict(callback_ns),elapsed_ns=elapsed,main_cpu_ns=main_cpu,state=state.snapshot(),first_fault=first_fault,errors=errors)
    (out/"result.json").write_text(json.dumps(result,allow_nan=False))
    return 0 if not errors else 3
def main(archive,sha,source,run,library,output):
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from rclpy.serialization import serialize_message
    from rosgraph_msgs.msg import Clock
    from ros_gz_interfaces.msg import Contacts,Contact
    _,rows,sources=audit(archive,sha,source,run)
    names=topic_map(sources);expected=collections.defaultdict(list);expected_state=SafetyInputState();expected_state.active=True
    start_stamp=rows[0][1]
    for t,at,raw in rows:
        v=python_project(0 if t=="/clock" else 1,raw);expected[t].append(v);apply(expected_state,t,at/1e9,v,sources)
    need(expected_state.contact_fault is None,"BASELINE_CONTACT_FAULT")
    t="/smartdish/a04/contact/c000";bad=[]
    # Send unknown then unidentified. First fault must remain unexpected.
    for first in ("obstacle::body::collision",""):
        m=Contacts();m.header.stamp.sec=200
        hit=Contact();hit.collision1.name=first;hit.collision2.name="waffle_pi::wheel_left_link::wheel_left_collision";m.contacts=[hit]
        raw=serialize_message(m);v=python_project(1,raw);expected[t].append(v);apply(expected_state,t,201.,v,sources);bad.append(raw)
    need(expected_state.contact_fault=="CONTACT_UNEXPECTED","FIXTURE_EXPECTATION")
    snap=expected_state.snapshot()
    expected_counts={t:len(v) for t,v in expected.items()};expected_hashes={t:digest(v) for t,v in expected.items()}
    rclpy.init();node=rclpy.create_node("perf_native_publisher");results=[]
    try:
        until=time.monotonic()+2
        while time.monotonic()<until:rclpy.spin_once(node,timeout_sec=.1)
        need(not [v for v in node.get_node_names_and_namespaces() if v[0]!="perf_native_publisher"],"DOMAIN_BUSY")
        pubs={t:node.create_publisher(Clock if t=="/clock" else Contacts,name,qos_profile_sensor_data) for t,name in names.items()}
        with tempfile.TemporaryDirectory(prefix="native-dds-") as d:
            root=pathlib.Path(d);cfg=root/"sources.json";cfg.write_text(json.dumps(sources))
            for i,mode in enumerate(("typed","native_contact","native_contact","typed")):
                out=root/str(i);out.mkdir()
                proc=subprocess.Popen([sys.executable,str(pathlib.Path(__file__).resolve()),"--receiver",str(cfg),str(out),str(library),mode])
                try:
                    until=time.monotonic()+15
                    while not ((out/"ready").exists() and all(p.get_subscription_count()==1 for p in pubs.values())):
                        need(proc.poll() is None and time.monotonic()<until,"DISCOVERY");time.sleep(.02)
                    warm={}
                    for topic,_,raw in rows:warm.setdefault(topic,raw)
                    until=time.monotonic()+6
                    while True:
                        for topic,raw in warm.items():pubs[topic].publish(raw)
                        time.sleep(.1)
                        try:got=set(json.loads((out/"warm_seen.json").read_text()))
                        except (FileNotFoundError,json.JSONDecodeError):got=set()
                        if got==set(warm):break
                        need(proc.poll() is None and time.monotonic()<until,"WARMUP_CALLBACK")
                    time.sleep(.3) # drain test-only preflight before resetting measurement
                    (out/"measure_begin").write_text("start")
                    until=time.monotonic()+3
                    while not (out/"measure_ack").is_file():
                        need(proc.poll() is None and time.monotonic()<until,"MEASUREMENT_ACK");time.sleep(.01)
                    begin=time.monotonic_ns();lateness=[]
                    for topic,at,raw in rows:
                        wait=begin+at-start_stamp-time.monotonic_ns()
                        if wait>0:time.sleep(wait/1e9)
                        lateness.append(max(0,time.monotonic_ns()-begin-at+start_stamp));pubs[topic].publish(raw)
                    time.sleep(.5)
                    for raw in bad:pubs[t].publish(raw);time.sleep(.2)
                    time.sleep(.5)
                finally:
                    if proc.poll() is None:proc.send_signal(signal.SIGINT)
                    try:rc=proc.wait(timeout=15)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
                need((out/"result.json").exists(),"NO_RECEIPT")
                r=json.loads((out/"result.json").read_text());actual=r["state"]
                r["exit"]=rc;r["publisher_late_p99_ns"]=sorted(lateness)[int(.99*(len(lateness)-1))]
                r["exact_projection"]=r["counts"]==expected_counts and r["digests"]==expected_hashes
                actual_values=r.pop("received_values")
                missing={};unexpected={}
                # Ordered subsequence, not set equality; duplicates remain meaningful.
                for topic,values in expected.items():
                    want=json.loads(json.dumps(values));got=actual_values.get(topic,[]);j=0;omitted=[]
                    for k,value in enumerate(want):
                        if j<len(got) and got[j]==value:j+=1
                        else:omitted.append(dict(index=k,stamp_sec=value[0],stamp_nsec=value[1]))
                    missing[topic]=omitted;unexpected[topic]=len(got)-j
                r["missing_positions"]=missing;r["unexpected_values"]=unexpected;r["preflight_callback_topics"]=sorted(warm)
                r["state_exact_counts"]=actual["contact"]["counts"]==snap["contact"]["counts"] and actual["contact"]["categories"]==snap["contact"]["categories"] and actual["callback_counts"]==snap["callback_counts"] and actual["input_faults"]==snap["input_faults"]
                first=r["first_fault"]
                r["fault_exact"]=actual["contact"]["fault"]=="CONTACT_UNEXPECTED" and first is not None and first["topic"]==t and first["value"][2][0][0]=="obstacle::body::collision"
                r["main_cpu_per_received_ns"]=r["main_cpu_ns"]/max(1,sum(r["counts"].values()))
                results.append(r)
                until=time.monotonic()+8
                while any(p.get_subscription_count() for p in pubs.values()):
                    need(time.monotonic()<until,"CLEANUP");time.sleep(.05)
    finally:node.destroy_node();rclpy.shutdown()
    all_exact=all(r["exit"]==0 and not r["errors"] and r["exact_projection"] and r["state_exact_counts"] and r["fault_exact"] for r in results)
    result=dict(scope="ACTUAL_ISOLATED_DDS_CONTACT_PROJECTION_NOT_PRODUCT",source_sha=source,run_id=run,
        archive_sha256=sha,library_sha256=hashlib.sha256(library.read_bytes()).hexdigest(),configured_contact_topics=len(sources),
        expected_counts=expected_counts,expected_hashes=expected_hashes,expected_contact_categories=snap["contact"]["categories"],
        results=results,all_exact=all_exact,motion_authorization="NONE",acceptance=False,
        notes=["All 28 contact subscriptions and unchanged typed Clock, sensor QoS; no TF, Scan, Odom, actual Gazebo or motion.",
               "Both modes collect fields for audit; CPU includes executor and audit, not product RTF.",
               "Best effort missing rows fail exact fixture gate; no inferred publisher completeness outside fixture."])
    for mode in ("typed","native_contact"):
        result[mode+"_main_cpu_per_row_ns"]=statistics.median(r["main_cpu_per_received_ns"] for r in results if r["mode"]==mode)
    with output.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,separators=(",",":")))
    return 0 if all_exact else 3
if __name__=="__main__":
    admission()
    if sys.argv[1]=="--receiver":raise SystemExit(receiver(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]),pathlib.Path(sys.argv[4]),sys.argv[5]))
    raise SystemExit(main(pathlib.Path(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4],pathlib.Path(sys.argv[5]),pathlib.Path(sys.argv[6])))
