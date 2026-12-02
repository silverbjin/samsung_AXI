#!/usr/bin/env python3
"""Actual WSL2 native Gazebo RTF + full 51-topic recorder fixture ABBA.
No product topics, robot, goals, controls, GUI or Owner acceptance."""
import argparse,base64,collections,gzip,hashlib,json,os,signal,statistics,subprocess,sys,tarfile,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"tests")]
from smartdish_e_rtf80_manifest import compile_fixture,argv
from smartdish_e_rtf80_spool import records
from smartdish_e_perf_probe import Collector
from smartdish_e_perf_probe_fixture import SDF
from smartdish_e_rtf80_gate import window
from smartdish_e_arch_resource_probe import proc_stat
from smartdish_e_rtf80_manifest_dds import config,qos,need
ARCH_SHA="1291dd7987d3d13c070c8f0865e7effd76803f4540b8a8234288776d44fc1f8b"
BASELINE="efd51460dd3f35185f2e0df2c5915b1bd268c60d"
RUN="20261201T094853Z-4956"
PREFIX="a04_live/session/architecture_shadow/"
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def extract(archive,out):
    need(sha(archive)==ARCH_SHA,"ARCHIVE_HASH")
    cfg=compile_fixture(config());mapping={x["original"]:x for x in cfg}
    with tarfile.open(archive,"r:gz") as t:
        receipt=json.load(t.extractfile(PREFIX+"raw/receipt.json"));need(receipt["source_sha"]==BASELINE and str(receipt["run_id"])==RUN and receipt["dropped"]==0 and receipt["recorder_integrity"]=="COMPLETE","ARCHIVE_ID")
        sr=json.load(t.extractfile(PREFIX+"safety/writer_receipt.json"));h=hashlib.sha256();first=last=None;n=0
        with gzip.GzipFile(fileobj=t.extractfile(PREFIX+"safety/history.jsonl.gz")) as f:
            for line in f:
                h.update(line);r=json.loads(line);n+=1
                if (r["identity"] or {}).get("leg")=="TO_RETURN":
                    at=round(r["steady_s"]*1e9)
                    if first is None:first=at
                    last=at
        need(h.hexdigest()==sr["logical_sha256"] and n==sr["written"] and last-first>15_000_000_000,"SAFETY_HASH")
        lo=first+10_000_000_000;hi=lo+5_000_000_000;h=hashlib.sha256();n=0;rows=[];prev=0
        with gzip.GzipFile(fileobj=t.extractfile(PREFIX+"raw/"+receipt["raw_file"])) as f:
            for line in f:
                h.update(line);n+=1;r=json.loads(line);at=r["receive_steady_ns"]
                need(r["seq"]==n and at>=prev,"RAW_ORDER");prev=at
                b=base64.b64decode(r["cdr_base64"],validate=True);need(hashlib.sha256(b).hexdigest()==r["cdr_sha256"],"CDR_HASH")
                if lo<=at<hi:
                    m=mapping[r["topic"]];need(m["type"]==r["ros_type"],"TYPE")
                    rows.append([at-lo,m["topic"],r["cdr_base64"]])
        need(n==receipt["written"] and h.hexdigest()==receipt["raw_sha256"] and 0<len(rows)<=20000,"RAW_HASH")
    out.write_text(json.dumps(rows,separators=(",",":")));print("ORIGINAL_WORKLOAD",len(rows),len({r[1] for r in rows}),sha(out),flush=True)
def stop(p,group=False):
    if p.poll() is None:
        if group:os.killpg(p.pid,signal.SIGINT)
        else:p.send_signal(signal.SIGINT)
    try:return p.wait(timeout=20)
    except subprocess.TimeoutExpired:
        if group:os.killpg(p.pid,signal.SIGKILL)
        else:p.kill()
        p.wait();raise
def trial(root,work,native,kind):
    import rclpy
    from rclpy.serialization import serialize_message
    from rosidl_runtime_py.utilities import get_message
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="227" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","SCOPE")
    os.environ["GZ_PARTITION"]="smartdish_perf_fixture_"+uuid.uuid4().hex
    world=root/"fixture.sdf";world.write_text(SDF)
    rows=compile_fixture(config());types={r["topic"]:r["type"] for r in rows}
    payload=[(at,t,base64.b64decode(b)) for at,t,b in json.loads(work.read_text())]
    expected=collections.defaultdict(list)
    for _,t,b in payload:expected[t].append(b)
    rclpy.init();node=rclpy.create_node("rtf_stage_benchmark")
    p=gz=None
    with (root/"gazebo.log").open("x") as gl,(root/"recorder.log").open("x") as rl:
        try:
            time.sleep(1);need(not [x for x in node.get_node_names_and_namespaces() if x[0]!="rtf_stage_benchmark"],"DOMAIN_BUSY")
            pubs={r["topic"]:node.create_publisher(get_message(r["type"]),r["topic"],qos(r)) for r in rows}
            warm={t:serialize_message(get_message(y)()) for t,y in types.items()}
            rr=root/"record";rr.mkdir()
            cmd=[str(native),str(rr),"--manifest51",*argv(config())] if kind=="native" else [sys.executable,str(ROOT/"tests/smartdish_e_rtf80_manifest_dds.py"),"--reference",str(rr)]
            p=subprocess.Popen(cmd,stdout=rl,stderr=subprocess.STDOUT)
            gz=subprocess.Popen(["gz","sim","-s","-r",str(world)],stdout=gl,stderr=subprocess.STDOUT,start_new_session=True)
            col=Collector("perf_fixture",[]);col.subscribe()
            def wait(fn,seconds):
                until=time.monotonic()+seconds
                while not fn():
                    need(p.poll() is None and gz.poll() is None and time.monotonic()<until,"FIXTURE_TIMEOUT");time.sleep(.05)
            wait(lambda:(rr/"ready").exists() and all(x.get_subscription_count()==1 for x in pubs.values()) and col.snapshot()["native_stats_received"]>=3,20)
            until=time.monotonic()+10
            while not (rr/"warm").exists():
                need(time.monotonic()<until,"WARM_TIMEOUT")
                for t,pub in pubs.items():pub.publish(warm[t])
                time.sleep(.1)
            time.sleep(.6);(rr/"begin").write_text("1");wait(lambda:(rr/"ack").exists(),5)
            a=proc_stat(p.pid);start=time.monotonic_ns()
            for offset,t,b in payload:
                remain=start+offset-time.monotonic_ns()
                if remain>0:time.sleep(remain/1e9)
                pubs[t].publish(b)
            end=time.monotonic_ns();time.sleep(.5);z=proc_stat(p.pid)
            stats=col.snapshot();rtf=window(stats["native_stats"],start,end)
            need(not stats["callback_errors"] and not stats["native_stats_truncated"] and .95<=rtf["native_real_to_steady"]<=1.05,"RTF_CLOCK")
            cpu=(z["user_ticks"]+z["system_ticks"]-a["user_ticks"]-a["system_ticks"])/os.sysconf("SC_CLK_TCK")
            rc=stop(p);p=None;need(rc==0,"RECORDER_EXIT")
            got=collections.defaultdict(list)
            if kind=="native":
                receipt=json.loads((rr/"receipt.json").read_text());need(receipt["complete"] and receipt["dropped"]==0,"NATIVE_RECEIPT")
                with (rr/"raw.spool").open("rb") as f:
                    for _,t,y,b,_ in records(f,receipt["written"]):need(types[t]==y,"NATIVE_TYPE");got[t].append(b)
            else:
                receipt=json.loads((rr/"legacy/receipt.json").read_text());need(receipt["recorder_integrity"]=="COMPLETE" and receipt["dropped"]==0,"REFERENCE_RECEIPT");h=hashlib.sha256()
                with gzip.open(rr/"legacy/raw_dds.jsonl.gz","rb") as f:
                    for line in f:
                        h.update(line);r=json.loads(line);b=base64.b64decode(r["cdr_base64"]);need(types[r["topic"]]==r["ros_type"] and hashlib.sha256(b).hexdigest()==r["cdr_sha256"],"REFERENCE_CDR");got[r["topic"]].append(b)
                need(h.hexdigest()==receipt["raw_sha256"],"REFERENCE_HASH")
            need(dict(got)==dict(expected) and receipt["written"]==receipt["received"]==len(payload),"WIRE_PARITY")
            result=dict(mode=kind,rtf=rtf,cpu_s=cpu,cpu_per_row_ns=cpu*1e9/len(payload),rows=len(payload),topics=len(expected),drop=0,wire_exact=True,world_sha256=sha(world),workload_sha256=sha(work),scope="NO_ROBOT_GAZEBO_CONCURRENT_ARCHIVED_DDS_NOT_PRODUCT",motion_authorization="NONE")
            (root/"native_stats.json").write_text(json.dumps(stats));(root/"result.json").write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
        finally:
            if p is not None:stop(p)
            if gz is not None:stop(gz,True)
            node.destroy_node();rclpy.shutdown()
def main():
    a=argparse.ArgumentParser();a.add_argument("--archive",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--native",type=Path,required=True);a.add_argument("--trial");a.add_argument("--work",type=Path);p=a.parse_args()
    if p.trial:trial(p.out,p.work,p.native,p.trial);return
    need(os.getuid()!=0 and os.environ.get("ROS_DOMAIN_ID")=="227" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower(),"OWNER_SCOPE")
    p.out.mkdir(parents=True,exist_ok=False);work=p.out/"workload.json";extract(p.archive,work)
    result=[]
    for i,kind in enumerate(("python","native","native","python")):
        root=p.out/str(i);root.mkdir()
        subprocess.run([sys.executable,__file__,"--trial",kind,"--out",str(root),"--native",str(p.native),"--work",str(work)],check=True,timeout=90)
        result.append(json.loads((root/"result.json").read_text()));time.sleep(1)
    med={k:dict(rtf=statistics.median(r["rtf"]["native_rtf"] for r in result if r["mode"]==k),cpu_per_row_ns=statistics.median(r["cpu_per_row_ns"] for r in result if r["mode"]==k)) for k in ("python","native")}
    v=dict(scope=result[0]["scope"],source_sha=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),baseline_archive_sha256=ARCH_SHA,results=result,medians=med,rtf_delta_pp=100*(med["native"]["rtf"]-med["python"]["rtf"]),cpu_reduction_pct=100*(1-med["native"]["cpu_per_row_ns"]/med["python"]["cpu_per_row_ns"]),owner_acceptance="HOLD",motion_authorization="NONE",goal_pass=False)
    (p.out/"summary.json").write_text(json.dumps(v,indent=2));print("RTF_STAGE_RESULT="+json.dumps(v),flush=True)
if __name__=="__main__":main()
