#!/usr/bin/env python3
"""One upload per G06 attempt. No private weights or broad directory collection."""
import argparse,codecs,datetime,hashlib,json,os,re,signal,subprocess,sys,tarfile,time,zipfile
from pathlib import Path
PIN="6841b481e7cbe2cc1afcc1cbada4e6d04c773c82"
ORIGINAL_PIN="46face8766d32bbdb25edde067cc7fded7b5a790"
BOOT_SHA="110ce98d63e4a8d35f74b742a843b60e53c15cd76a6f0ae94061282cfd0b8c3e"
ORIGINAL_RUN="20261201T000400Z-678"
ORIGINAL_TAR="70472cece4967de30e88382e8defb4492eee526e7b120e5fd1a9ef06bd0dcfb5"
MAP_HASHES={"localization.yaml":"d9971701f0a4039e794ad20584f9914a18ff3d800dea4f4efec4360fe08cfa80","localization.pgm":"67b40b1cbdb2eba004c8374676bb3f9cfb255d88b9be3809cd5c5f2cb8f7fc21"}
RAW="https://raw.githubusercontent.com/silverbjin/samsung_AXI/"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def save(p,d):
    p.write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
def paths(home,run,pin=PIN):
    b=home/".local/state/smartdish-e-bootstrap"/run
    e=home/".local/state/smartdish-e-product"/pin/"runs"/run
    return {"bootstrap/bootstrap.tar.gz":Path(str(b)+".tar.gz"),"bootstrap/bootstrap.tar.gz.sha256":Path(str(b)+".tar.gz.sha256"),
        "owner/a04-live.tar.gz":e/"a04-live.tar.gz","owner/a04-live.tar.gz.sha256":e/"a04-live.tar.gz.sha256",
        "owner/qa.tar.gz":e/"qa.tar.gz","owner/qa.tar.gz.sha256":e/"qa.tar.gz.sha256","owner/qa_console.log":e/"qa_console.log"}
def seal(dest,files,run,mode,rc,*,pin=PIN):
    # Preserve originals, do not interpret absent QA as PASS.
    included={};missing=[]
    for name,p in files.items():
        if p.is_file() and not p.is_symlink():included[name]={"sha256":sha(p),"bytes":p.stat().st_size}
        else:missing.append(name)
    pairs={}
    for n in included:
        if n.endswith(".tar.gz"):
            side=n+".sha256";value=None
            if side in included:
                words=files[side].read_text().split()
                value=bool(words and words[0]==included[n]["sha256"])
            pairs[n]=value
    manifest=dict(schema=1,scope="DIAGNOSTIC_BUNDLE_NOT_ACCEPTANCE",source_sha=pin,run_id=run,mode=mode,exit_code=rc,
        files=included,missing=missing,original_archive_sidecar_match=pairs,diagnostic_script_sha256=sha(Path(__file__).resolve()))
    tmp=dest.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        z.writestr("DIAGNOSTIC_MANIFEST.json",json.dumps(manifest,indent=2)+"\n")
        for name in included:z.write(files[name],name)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() is not None:raise RuntimeError("BUNDLE_CRC")
        for n,v in included.items():
            with z.open(n) as f:
                if hashlib.file_digest(f,"sha256").hexdigest()!=v["sha256"]:raise RuntimeError("BUNDLE_HASH:"+n)
    os.replace(tmp,dest)
    return manifest
def source_map(home,out):
    archive=paths(home,ORIGINAL_RUN,ORIGINAL_PIN)["owner/a04-live.tar.gz"]
    if sha(archive)!=ORIGINAL_TAR:raise RuntimeError("ORIGINAL_TAR_SHA")
    with tarfile.open(archive,"r:gz") as t:
        for name,h in MAP_HASHES.items():
            m=t.getmember("a04_live/session/static/"+name)
            if not m.isfile() or m.size>1000000:raise RuntimeError("MAP_MEMBER")
            with t.extractfile(m) as f:b=f.read()
            if hashlib.sha256(b).hexdigest()!=h:raise RuntimeError("MAP_HASH")
            (out/name).write_bytes(b)
def probe(out):
    """Actual ROS 2 packages, isolated local domain, no Gazebo or robot commands."""
    import rclpy
    from rclpy.qos import QoSProfile,DurabilityPolicy,ReliabilityPolicy
    from lifecycle_msgs.srv import GetState
    from std_srvs.srv import Trigger
    from nav_msgs.msg import OccupancyGrid
    from rosgraph_msgs.msg import Clock
    from ament_index_python.packages import get_package_prefix
    from rclpy.utilities import get_rmw_implementation_identifier
    rclpy.init();node=rclpy.create_node("smartdish_g06_localization_probe")
    children=[];logs=[];samples=[];maps=[];pending={};latest={};interrupted=[]
    def on_signal(sig,frame):interrupted.append(sig)
    old={sig:signal.signal(sig,on_signal) for sig in (signal.SIGINT,signal.SIGTERM)}
    start=time.monotonic();result="HOLD";error=None
    def spawn(package,exe,args,name):
        f=(out/(name+".log")).open("w");logs.append(f)
        cmd=[str(Path(get_package_prefix(package))/"lib"/package/exe),*args]
        children.append(subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,start_new_session=True))
    try:
        # Graph isolation check, never command a pre-existing node.
        until=time.monotonic()+2
        while time.monotonic()<until:rclpy.spin_once(node,timeout_sec=.1)
        if any(n!="smartdish_g06_localization_probe" for n,_ in node.get_node_names_and_namespaces()):raise RuntimeError("PROBE_DOMAIN_BUSY")
        save(out/"runtime.json",dict(rmw=get_rmw_implementation_identifier(),domain=os.environ.get("ROS_DOMAIN_ID"),clock="SYNTHETIC_ISOLATED_NO_GAZEBO",
            env={k:os.environ.get(k) for k in ("RMW_IMPLEMENTATION","ROS_AUTOMATIC_DISCOVERY_RANGE","ROS_LOCALHOST_ONLY","ROS_STATIC_PEERS","CYCLONEDDS_URI","FASTDDS_DEFAULT_PROFILES_FILE","FASTRTPS_DEFAULT_PROFILES_FILE","RMW_FASTRTPS_USE_QOS_FROM_XML")},
            kernel=os.uname().release,scope="MAP_SERVER_ONLY_NOT_GAZEBO"))
        qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        sub=node.create_subscription(OccupancyGrid,"/map",lambda m:maps.append(dict(t=time.monotonic()-start,width=m.info.width,height=m.info.height,resolution=m.info.resolution)),qos)
        clock=node.create_publisher(Clock,"/clock",10)
        def tick_clock():
            ns=1_000_000_000+int((time.monotonic()-start)*1e9);msg=Clock();msg.clock.sec=ns//1_000_000_000;msg.clock.nanosec=ns%1_000_000_000;clock.publish(msg)
        clients={"map_state":node.create_client(GetState,"/map_server/get_state"),"manager_active":node.create_client(Trigger,"/lifecycle_manager_localization/is_active")}
        spawn("nav2_map_server","map_server",["--ros-args","-r","__node:=map_server","-p","use_sim_time:=true","-p","yaml_filename:="+str(out/"localization.yaml")],"map_server")
        spawn("nav2_lifecycle_manager","lifecycle_manager",["--ros-args","-r","__node:=lifecycle_manager_localization","-p","use_sim_time:=true","-p","autostart:=true","-p","node_names:=[map_server]"],"manager")
        deadline=time.monotonic()+35;next_poll=0
        while time.monotonic()<deadline and not interrupted:
            tick_clock();rclpy.spin_once(node,timeout_sec=.1);now=time.monotonic()
            if any(c.poll() is not None for c in children):raise RuntimeError("PROBE_CHILD_EXIT")
            for k,(f,at) in list(pending.items()):
                if f.done():
                    try:
                        v=f.result();val=v.current_state.label if k=="map_state" else bool(v.success)
                        latest[k]=val;samples.append(dict(name=k,t=now-start,latency_s=now-at,value=val))
                    except Exception as exc:samples.append(dict(name=k,t=now-start,error=repr(exc)))
                    del pending[k]
                elif now-at>=5:
                    clients[k].remove_pending_request(f);del pending[k];samples.append(dict(name=k,t=now-start,error="RESPONSE_TIMEOUT"))
            if now>=next_poll:
                next_poll=now+1
                for k,c in clients.items():
                    if k not in pending and c.service_is_ready():pending[k]=(c.call_async(GetState.Request() if k=="map_state" else Trigger.Request()),now)
            if latest.get("map_state")=="active" and latest.get("manager_active") is True and maps:
                if maps[-1]["width"]==516 and maps[-1]["height"]==466:result="MAP_ONLY_LOCALIZATION_SERVICE_PASS";break
        if interrupted:error="INTERRUPTED"
        elif result=="HOLD":error="MAP_ONLY_LOCALIZATION_NOT_READY"
    except Exception as exc:error=repr(exc)
    finally:
        for c in children:
            if c.poll() is None:
                try:os.killpg(c.pid,signal.SIGINT)
                except ProcessLookupError:pass
        for c in children:
            try:c.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:os.killpg(c.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                c.wait()
        for f in logs:f.close()
        node.destroy_node();rclpy.shutdown()
        for sig,h in old.items():signal.signal(sig,h)
        save(out/"probe_result.json",dict(result=result,error=error,samples=samples,maps=maps,latest=latest,child_exit=[c.returncode for c in children],elapsed_s=time.monotonic()-start,motion_authorization="NONE",scope="MAP_ONLY_NOT_PRODUCT_ACCEPTANCE"))
    return 0 if result=="MAP_ONLY_LOCALIZATION_SERVICE_PASS" else 3
def relay_output(stream,log,display):
    # Pipe reads must not wait for a newline: an interactive child may wait
    # for /dev/tty input immediately after printing a partial prompt.
    decoder=codecs.getincrementaldecoder("utf-8")(errors="replace")
    while True:
        chunk=os.read(stream.fileno(),4096)
        text=decoder.decode(chunk,final=not chunk)
        if text:
            log.write(text);log.flush();display.write(text);display.flush()
        if not chunk:break
def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("localization-probe","off-test","integration-test","run","internal-probe"))
    p.add_argument("--out",type=Path)
    p.add_argument("--pin",default=PIN);p.add_argument("--bootstrap-sha256",default=BOOT_SHA)
    p.add_argument("--compact-script",type=Path);p.add_argument("--compact-sha256")
    a=p.parse_args()
    if not re.fullmatch("[0-9a-f]{40}",a.pin) or not re.fullmatch("[0-9a-f]{64}",a.bootstrap_sha256):p.error("immutable pin/hash required")
    if a.compact_script is not None and (not a.compact_sha256 or sha(a.compact_script)!=a.compact_sha256):p.error("compact source hash mismatch")
    if a.mode=="internal-probe":
        if a.out is None:raise RuntimeError("PROBE_OUT")
        return probe(a.out)
    home=Path.home();run=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+str(os.getpid())
    destdir=home/"SmartDish_Diagnostics";destdir.mkdir(mode=0o700,exist_ok=True)
    work=destdir/(".work-"+run);work.mkdir(mode=0o700)
    dest=destdir/("SmartDish_G06_"+run+".zip")
    console=work/"console.log";files={"console.log":console}
    if a.mode=="localization-probe":
        for n in ("runtime.json","probe_result.json","map_server.log","manager.log","map_input.json"):
            files["probe/"+n]=work/n
    else:files.update(paths(home,run,a.pin))
    rc=2;child=None;interrupted=[]
    def on_signal(sig,frame):
        interrupted.append(sig)
        # Terminal SIGINT reaches the child too; don't send twice.
        if sig==signal.SIGTERM and child is not None and child.poll() is None:child.terminate()
    old={sig:signal.signal(sig,on_signal) for sig in (signal.SIGINT,signal.SIGTERM)}
    try:
        with console.open("w") as log:
            if not sys.stdin.isatty() or "microsoft" not in os.uname().release.lower() or not os.environ.get("WSL_DISTRO_NAME"):
                raise RuntimeError("ACTUAL_WSL2_TTY_REQUIRED")
            env=os.environ.copy()
            if a.mode=="localization-probe":
                source_map(home,work)
                save(work/"map_input.json",dict(original_run=ORIGINAL_RUN,original_archive_sha256=ORIGINAL_TAR,map_sha256=MAP_HASHES))
                # Test only actual map server/manager. No service control of existing product.
                env.update(ROS_DOMAIN_ID=str(200+os.getpid()%20),ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
                cmd=["bash","-c",'source /opt/ros/jazzy/setup.bash && exec /usr/bin/python3 "$1" internal-probe --out "$2"',"probe",str(Path(__file__).resolve()),str(work)]
            else:
                env.update(SMARTDISH_E_DIAGNOSTIC_RUN_ID=run,SMARTDISH_E_BOOTSTRAP_SHA=a.pin,SMARTDISH_E_OWNER_RELEASE_SHA=a.pin)
                boot=work/"bootstrap.sh"
                subprocess.run(["curl","-fsSLo",str(boot),RAW+a.pin+"/scripts/smartdish_e_product_owner_bootstrap.sh"],check=True)
                if sha(boot)!=a.bootstrap_sha256:raise RuntimeError("BOOTSTRAP_SHA")
                cmd=["bash",str(boot),"--"+a.mode]
            child=subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
            with child.stdout:relay_output(child.stdout,log,sys.stdout)
            rc=child.wait()
            if rc<0:rc=128-rc
            if interrupted and rc==0:rc=128+interrupted[0]
    except Exception as exc:
        with console.open("a") as f:f.write(repr(exc)+"\n")
        print(repr(exc),flush=True)
    finally:
        if child is not None and child.poll() is None:
            child.terminate();child.wait()
        for sig,h in old.items():signal.signal(sig,h)
        seal(dest,files,run,a.mode,rc,pin=a.pin)
        print("\nSMARTDISH_FULL_ORIGINAL="+str(dest),flush=True)
        if a.compact_script is not None and a.mode!="localization-probe":
            compact=dest.with_name(dest.stem+"_compact.zip")
            try:
                if sha(a.compact_script)!=a.compact_sha256:raise RuntimeError("COMPACT_SOURCE_DRIFT")
                subprocess.run([sys.executable,str(a.compact_script),str(dest),str(compact)],check=True)
                print("SMARTDISH_DIAGNOSTIC_FILE="+str(compact),flush=True)
                print("진단용 Compact ZIP만 첨부하십시오. 최종 인수에는 원본 독립 QA가 필요합니다.",flush=True)
            except Exception as exc:
                print("SMARTDISH_COMPACT_HOLD="+repr(exc),flush=True)
                if rc==0:rc=3
        else:print("SMARTDISH_DIAGNOSTIC_FILE="+str(dest),flush=True)
    return rc
if __name__=="__main__":raise SystemExit(main())
