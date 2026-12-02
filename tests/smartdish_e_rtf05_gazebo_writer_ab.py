#!/usr/bin/env python3
"""Same-host RTF05 writer ABBA using archived safety rows and no-robot native Gazebo."""
import argparse,gzip,hashlib,json,os,signal,statistics,subprocess,sys,tarfile,time,uuid
from pathlib import Path
SOURCE="f3185b76aeff48799aa8ce24219bb2774b199073"
ARCH="1291dd7987d3d13c070c8f0865e7effd76803f4540b8a8234288776d44fc1f8b"
PIN="efd51460dd3f35185f2e0df2c5915b1bd268c60d";RUN="20261201T094853Z-4956"
PREFIX="a04_live/session/architecture_shadow/safety/"
def need(v,e):
    if not v:raise ValueError(e)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def setup(repo):
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()==SOURCE,"SOURCE")
    sys.path.insert(0,str(repo/"scripts"))
def workload(archive,out):
    need(sha(archive)==ARCH,"ARCHIVE")
    with tarfile.open(archive,"r:gz") as t:
        r=json.load(t.extractfile(PREFIX+"writer_receipt.json"));need(r["complete"] and r["dropped"]==0,"RECEIPT")
        rows=[];h=hashlib.sha256();n=0;lo=None
        with gzip.GzipFile(fileobj=t.extractfile(PREFIX+"history.jsonl.gz")) as f:
            for line in f:
                h.update(line);n+=1;q=json.loads(line)
                need(q["source_sha"]==PIN and str(q["run_id"])==RUN and q["health_seq"]==n,"ROW")
                if (q["identity"] or {}).get("leg")=="TO_RETURN":
                    if lo is None:lo=q["steady_s"]+10
                    if lo<=q["steady_s"]<lo+10:rows.append(q)
        need(h.hexdigest()==r["logical_sha256"] and n==r["written"] and len(rows)>100,"HASH")
    ids=[q["health_seq"] for q in rows]
    # Only sequence is normalized for the bounded replay. Both arms use identical data.
    for i,q in enumerate(rows,1):q["health_seq"]=i
    out.write_text(json.dumps(dict(original_first=ids[0],original_last=ids[-1],rows=rows),separators=(",",":")))
    print("RTF05_WORKLOAD",len(rows),ids[0],ids[-1],sha(out),flush=True)
def trial(repo,root,work,mode):
    setup(repo)
    from smartdish_e_arch_safety_writer import SafetyWriter
    from smartdish_e_rtf05_offline_tf import reconstruct
    from smartdish_e_perf_probe import Collector
    from smartdish_e_perf_probe_fixture import SDF
    from smartdish_e_rtf80_gate import window
    class TimedWriter(SafetyWriter):
        def work(self):
            start=time.thread_time_ns()
            try:super().work()
            finally:self.writer_cpu_ns=time.thread_time_ns()-start
    os.environ["GZ_PARTITION"]="smartdish_perf_fixture_"+uuid.uuid4().hex
    world=root/"fixture.sdf";world.write_text(SDF);rows=json.loads(work.read_text())["rows"];w=None;p=None
    with (root/"gazebo.log").open("x") as gl:
        try:
            p=subprocess.Popen(["gz","sim","-s","-r",str(world)],stdout=gl,stderr=subprocess.STDOUT,start_new_session=True)
            col=Collector("perf_fixture",[]);col.subscribe()
            deadline=time.monotonic()+15
            while col.snapshot()["native_stats_received"]<5:
                need(p.poll() is None and time.monotonic()<deadline,"GZ_READY");time.sleep(.05)
            w=TimedWriter(root/"tf",root/"safety",offline_tf=mode=="offline")
            start=time.monotonic_ns();anchor=rows[0]["steady_s"]
            for q in rows:
                offset=round((q["steady_s"]-anchor)*1e9);remain=start+offset-time.monotonic_ns()
                if remain>0:time.sleep(remain/1e9)
                need(w.offer(q),"QUEUE")
            end=time.monotonic_ns();time.sleep(.3);stats=col.snapshot();rtf=window(stats["native_stats"],start,end)
            need(not stats["callback_errors"] and .95<=rtf["native_real_to_steady"]<=1.05,"RTF_CLOCK")
            rec=w.close();cpu=w.writer_cpu_ns;w=None
            need(rec["complete"] and rec["written"]==len(rows) and rec["dropped"]==0,"WRITER")
            if mode=="offline":need(not (root/"tf/history.jsonl").exists() and not (root/"tf/snapshot.json").exists(),"LIVE_DUPLICATE")
            os.killpg(p.pid,signal.SIGINT);rc=p.wait(timeout=15);p=None
            need(rc in (0,130,-signal.SIGINT),"GZ_EXIT")
            replay_cpu=None
            if mode=="offline":
                a=time.process_time_ns();reconstruct(root/"safety",root/"tf",source=PIN,run=RUN);replay_cpu=time.process_time_ns()-a
            result=dict(mode=mode,rows=len(rows),cpu_ns=cpu,cpu_per_row_ns=cpu/len(rows),offline_reconstruction_cpu_ns=replay_cpu,rtf=rtf,drop=0,logical_sha256=rec["logical_sha256"],history_sha256=sha(root/"tf/history.jsonl"),snapshot_sha256=sha(root/"tf/snapshot.json"),workload_sha256=sha(work),world_sha256=sha(world),scope="NO_ROBOT_GAZEBO_ARCHIVED_SAFETY_WRITER_ABBA_NOT_PRODUCT",motion_authorization="NONE")
            (root/"native_stats.json").write_text(json.dumps(stats));(root/"result.json").write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
        finally:
            if w is not None:w.close()
            if p is not None and p.poll() is None:
                os.killpg(p.pid,signal.SIGINT)
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait();raise
def main():
    a=argparse.ArgumentParser();a.add_argument("--repo",type=Path,required=True);a.add_argument("--out",type=Path,required=True);a.add_argument("--archive",type=Path);a.add_argument("--work",type=Path);a.add_argument("--trial");p=a.parse_args()
    need(os.getuid()!=0 and "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower(),"WSL_SCOPE")
    if p.trial:trial(p.repo,p.out,p.work,p.trial);return
    p.out.mkdir(parents=True,exist_ok=False);work=p.out/"workload.json";workload(p.archive,work)
    results=[]
    for i,mode in enumerate(("legacy","offline","offline","legacy")):
        root=p.out/str(i);root.mkdir();subprocess.run([sys.executable,__file__,"--repo",str(p.repo),"--out",str(root),"--work",str(work),"--trial",mode],check=True,timeout=60)
        results.append(json.loads((root/"result.json").read_text()))
    need(all(len({r[k] for r in results})==1 for k in ("logical_sha256","history_sha256","snapshot_sha256","workload_sha256","world_sha256")),"AB_PARITY")
    med={m:dict(rtf=statistics.median(r["rtf"]["native_rtf"] for r in results if r["mode"]==m),cpu_per_row_ns=statistics.median(r["cpu_per_row_ns"] for r in results if r["mode"]==m)) for m in ("legacy","offline")}
    v=dict(scope=results[0]["scope"],product_source=SOURCE,archive_sha256=ARCH,results=results,medians=med,rtf_delta_pp=100*(med["offline"]["rtf"]-med["legacy"]["rtf"]),cpu_reduction_pct=100*(1-med["offline"]["cpu_per_row_ns"]/med["legacy"]["cpu_per_row_ns"]),goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE")
    (p.out/"summary.json").write_text(json.dumps(v,indent=2));print("RTF05_STAGE_RESULT="+json.dumps(v),flush=True)
if __name__=="__main__":main()
