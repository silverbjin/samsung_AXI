#!/usr/bin/env python3
"""RTF06 WSL2 matched archived TF DDS ingress diagnostic, no robot or motion."""
import argparse,base64,gzip,hashlib,json,math,os,signal,statistics,subprocess,sys,time,uuid
from pathlib import Path
PIN="f20172ee8f37de987e27db4f579f1cc46edbce53"
BASE="f3185b76aeff48799aa8ce24219bb2774b199073"
RUN="20261202T015656Z-17385"
TAR="47771ceffebd11664806012b9bda1e3551d2eb881591a38cbe99a5ace6dd76ab"
def need(v,msg):
    if not v:raise RuntimeError(msg)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def scope():
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="228" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower(),"ISOLATED_WSL_SCOPE")
def setup(repo):
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()==PIN,"SOURCE")
    sys.path.insert(0,str(repo/"scripts"))
def workload(root,out):
    need(sha(root/"a04-live.tar.gz")==TAR,"TAR_HASH")
    p=root/"a04_live/session";a=p/"architecture_shadow"
    nav=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").read_text().splitlines()]
    need(nav[3]["leg"]=="TO_RETURN" and nav[4]["terminal_status"]=="SUCCEEDED","MISSION")
    lo=nav[3]["steady_ns"]+10_000_000_000;hi=lo+5_000_000_000
    receipt=json.loads((a/"raw/receipt.json").read_text());need(receipt["source_sha"]==BASE and receipt["run_id"]==RUN and receipt["dropped"]==0 and receipt["recorder_integrity"]=="COMPLETE","RAW_ID")
    h=hashlib.sha256();rows=[];static=[];n=0;prev=-1
    with gzip.open(a/"raw/raw_dds.jsonl.gz","rb") as f:
        for line in f:
            h.update(line);n+=1;r=json.loads(line);at=r["receive_steady_ns"]
            need(r["seq"]==n and at>=prev,"SEQ");prev=at
            if r["topic"] not in ("/tf","/tf_static"):continue
            b=base64.b64decode(r["cdr_base64"],validate=True);need(hashlib.sha256(b).hexdigest()==r["cdr_sha256"] and r["ros_type"]=="tf2_msgs/msg/TFMessage","CDR")
            if r["topic"]=="/tf_static" and at<lo:static.append(r["cdr_base64"])
            elif r["topic"]=="/tf" and lo<=at<hi:rows.append([at-lo,r["cdr_base64"]])
    need(h.hexdigest()==receipt["raw_sha256"] and n==receipt["written"] and len(static)>0 and len(rows)>50,"RAW_HASH")
    out.write_text(json.dumps(dict(static=static,rows=rows),separators=(",",":")))
    print("ARCHIVED_TF_WORKLOAD",len(rows),len(static),sha(out),flush=True)
def stamp(t):return t.header.stamp.sec*10**9+t.header.stamp.nanosec
def values(t):
    a=t.transform.translation;b=t.transform.rotation
    return (a.x,a.y,a.z,b.x,b.y,b.z,b.w)
def equal(a,b):
    return all(math.isclose(x,y,rel_tol=1e-7,abs_tol=1e-8) for x,y in zip(values(a),values(b)))
def trial(repo,work,out,mode):
    setup(repo)
    import rclpy
    from rclpy.qos import QoSProfile,DurabilityPolicy
    from rclpy.serialization import deserialize_message
    from rclpy.time import Time
    from tf2_ros import Buffer,TransformListener
    from tf2_msgs.msg import TFMessage
    from smartdish_e_rtf80_tf_ingress import IsolatedTFIngress
    from smartdish_e_perf_probe import Collector
    from smartdish_e_perf_probe_fixture import SDF
    from smartdish_e_rtf80_gate import window
    from smartdish_e_rtf06_product_ingress import check,seal
    os.environ["GZ_PARTITION"]="smartdish_perf_fixture_"+uuid.uuid4().hex
    f=out/"fixture.sdf";f.write_text(SDF);w=json.loads(work.read_text())
    rclpy.init();pub=rclpy.create_node("rtf06_archived_tf_pub");main=rclpy.create_node("rtf06_fixture_caller");ingress=None;listener=None;gz=None
    with (out/"gazebo.log").open("x") as gl:
        try:
            time.sleep(1)
            need(set(n for n,_ in pub.get_node_names_and_namespaces())=={"rtf06_archived_tf_pub","rtf06_fixture_caller"},"DOMAIN_BUSY")
            dynamic=pub.create_publisher(TFMessage,"/tf",QoSProfile(depth=100))
            static=pub.create_publisher(TFMessage,"/tf_static",QoSProfile(depth=100,durability=DurabilityPolicy.TRANSIENT_LOCAL))
            buf=Buffer()
            if mode=="isolated":ingress=IsolatedTFIngress(buf,node_name="rtf06_fixture_ingress")
            else:listener=TransformListener(buf,main,spin_thread=False)
            gz=subprocess.Popen(["gz","sim","-s","-r",str(f)],stdout=gl,stderr=subprocess.STDOUT,start_new_session=True)
            collector=Collector("perf_fixture",[]);collector.subscribe()
            until=time.monotonic()+15
            while dynamic.get_subscription_count()!=1 or static.get_subscription_count()!=1 or collector.snapshot()["native_stats_received"]<5:
                need(time.monotonic()<until and gz.poll() is None,"READY");rclpy.spin_once(main,timeout_sec=.01)
            for b in w["static"]:static.publish(base64.b64decode(b))
            end=time.monotonic()+.5
            while time.monotonic()<end:rclpy.spin_once(main,timeout_sec=.01)
            # Fixed caller polling cadence models an executor occupied between spins;
            # it is a diagnostic workload, not the actual product scheduling trace.
            lat=[];errors=[];last={};queries=0;cpu0=time.process_time_ns();start=time.monotonic_ns();next_spin=start+50_000_000
            def tick():
                nonlocal next_spin
                if ingress:check(ingress)
                now=time.monotonic_ns()
                if now>=next_spin:
                    rclpy.spin_once(main,timeout_sec=0)
                    while next_spin<=now:next_spin+=50_000_000
            for offset,b in w["rows"]:
                due=start+offset
                while time.monotonic_ns()<due:tick();time.sleep(.001)
                raw=base64.b64decode(b);msg=deserialize_message(raw,TFMessage);fresh=[]
                for t in msg.transforms:
                    key=(t.header.frame_id,t.child_frame_id);ns=stamp(t)
                    if ns>last.get(key,0):
                        need(not buf.can_transform(*key,Time(nanoseconds=ns)),"PREEXISTING_QUERY")
                        fresh.append((key,ns,t));last[key]=ns
                sent=time.monotonic_ns();dynamic.publish(raw);pending=fresh[:]
                while pending and time.monotonic_ns()-sent<500_000_000:
                    tick()
                    remain=[]
                    for key,ns,t in pending:
                        q=Time(nanoseconds=ns)
                        if buf.can_transform(*key,q):
                            got=buf.lookup_transform(*key,q)
                            need(stamp(got)==ns and equal(got,t),"EXACT_TRANSFORM")
                            lat.append((time.monotonic_ns()-sent)/1e6);queries+=1
                        else:remain.append((key,ns,t))
                    pending=remain
                    if pending:time.sleep(.001)
                if pending:errors.append([(k,n) for k,n,_ in pending]);break
            finish=time.monotonic_ns();cpu=time.process_time_ns()-cpu0;time.sleep(.25)
            stats=collector.snapshot();rtf=window(stats["native_stats"],start,finish)
            need(not errors and queries>50 and not stats["callback_errors"] and .95<=rtf["native_real_to_steady"]<=1.05,"QUERY_OR_CLOCK")
            need(not buf.can_transform("map","unknown_fixture_frame",Time(nanoseconds=1)),"UNKNOWN_ACCEPTED")
            if ingress:
                q=seal(ingress,PIN,"fixture",owner=True);ingress=None;need(q["thread_joined"] and not q["error"] and not q["health_fault"],"INGRESS_CLOSE")
            if listener:listener.unregister();listener=None
            result=dict(mode=mode,queries=queries,exact=True,latency_median_ms=statistics.median(lat),latency_p95_ms=sorted(lat)[int(.95*(len(lat)-1))],latency_max_ms=max(lat),cpu_ns=cpu,rtf=rtf,workload_sha256=sha(work),world_sha256=sha(f),scope="ARCHIVED_TF_DDS_FIXED_CALLER_CADENCE_NO_ROBOT_NOT_PRODUCT",motion_authorization="NONE")
            (out/"result.json").write_text(json.dumps(result,indent=2));(out/"latencies_ms.json").write_text(json.dumps(lat));(out/"native_stats.json").write_text(json.dumps(stats));print(json.dumps(result),flush=True)
        finally:
            if ingress:ingress.close()
            if listener:listener.unregister()
            if gz and gz.poll() is None:
                os.killpg(gz.pid,signal.SIGINT)
                try:gz.wait(timeout=15)
                except subprocess.TimeoutExpired:os.killpg(gz.pid,signal.SIGKILL);gz.wait();raise
            main.destroy_node();pub.destroy_node();rclpy.shutdown()
def main():
    p=argparse.ArgumentParser();p.add_argument("--repo",required=True,type=Path);p.add_argument("--out",required=True,type=Path);p.add_argument("--archive-root",type=Path);p.add_argument("--work",type=Path);p.add_argument("--trial");a=p.parse_args();scope()
    if a.trial:trial(a.repo,a.work,a.out,a.trial);return
    a.out.mkdir(parents=True,exist_ok=False);work=a.out/"workload.json";workload(a.archive_root,work)
    result=[]
    for i,mode in enumerate(("legacy","isolated","isolated","legacy")):
        out=a.out/str(i);out.mkdir()
        subprocess.run([sys.executable,__file__,"--repo",str(a.repo),"--out",str(out),"--work",str(work),"--trial",mode],check=True,timeout=90)
        result.append(json.loads((out/"result.json").read_text()))
    need(len({r["queries"] for r in result})==1 and len({r["workload_sha256"] for r in result})==1,"COMPARISON")
    med={m:{k:statistics.median(r[k] if k!="native_rtf" else r["rtf"][k] for r in result if r["mode"]==m) for k in ("latency_median_ms","latency_p95_ms","cpu_ns","native_rtf")} for m in ("legacy","isolated")}
    v=dict(source_sha=PIN,archive_sha256=TAR,scope=result[0]["scope"],results=result,medians=med,latency_reduction_pct=100*(1-med["isolated"]["latency_median_ms"]/med["legacy"]["latency_median_ms"]),rtf_delta_pp=100*(med["isolated"]["native_rtf"]-med["legacy"]["native_rtf"]),goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE")
    (a.out/"summary.json").write_text(json.dumps(v,indent=2));print("RTF06_LOCAL_RESULT="+json.dumps(v),flush=True)
if __name__=="__main__":main()
