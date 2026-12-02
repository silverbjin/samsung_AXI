#!/usr/bin/env python3
"""QW02 bounded no-goal server teardown discriminator; no product acceptance."""
import hashlib, json, os, signal, subprocess, sys, time
import xml.etree.ElementTree as ET
from pathlib import Path
PIN="9962ca105c3ddb2310d91b2ffc688b0aee8e9869"
RUN="20261202T055219Z-34639"
WORLD_SHA="ef0618a212275bba8786205825e9beeee83a09ad8392d26f36bd26a1c71a0f7c"
PLUGIN_SHA="c46f4a20d9bd0ff4a0124e41b94d091bac6f6764d851266c947a5412eb3ddbef"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def call(cmd,env,timeout=5):
    try:
        r=subprocess.run(cmd,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
        return r.returncode,r.stdout
    except subprocess.TimeoutExpired:return 124,"TIMEOUT"
def finish(p):
    if p.poll() is not None:return p.returncode,False
    for sig,wait in ((signal.SIGINT,7),(signal.SIGTERM,3),(signal.SIGKILL,2)):
        try:os.killpg(p.pid,sig)
        except ProcessLookupError:pass
        try:return p.wait(timeout=wait),sig!=signal.SIGINT
        except subprocess.TimeoutExpired:continue
    return None,True
def audit(p):
    n=bad=gap=0;prev=None
    if not p.exists():return dict(rows=0,bad=1,gaps=0)
    with p.open() as f:
        header=next(f,"").rstrip("\n").split("\t")
        if len(header)!=38:bad+=1
        for l in f:
            n+=1;a=l.rstrip("\n").split("\t")
            if len(a)!=38 or not l.endswith("\n"):bad+=1
            try:
                i=int(a[1]);gap+=int(prev is not None and i!=prev+1);prev=i
            except (ValueError,IndexError):bad+=1
    return dict(rows=n,bad=bad,gaps=gap)
def main():
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("WSL_DISTRO_NAME"):raise SystemExit("HOST_SCOPE")
    root=Path.home()/".local/state/smartdish-e-product"/PIN
    original=root/"runs"/RUN/"a04_live/session/static/world.sdf"
    assert sha(original)==WORLD_SHA
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    # Refuse to overlap with any existing Gazebo simulation. Do not kill unrelated processes.
    ps=subprocess.check_output(["ps","-eo","comm,args"],text=True).splitlines()
    if any(("gz sim" in l or "gz-sim-server" in l or "gz-sim-gui" in l) and not l.startswith("ps ") for l in ps):raise SystemExit("OTHER_SIM_PRESENT")
    results=[]
    for arm in ("SIGNAL","SERVER_CONTROL"):
        d=out/arm;d.mkdir()
        w=ET.parse(original);obs=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"]
        assert len(obs)==1 and sha(Path(obs[0].get("filename")))==PLUGIN_SHA
        obs[0].find("output").text=str(d/"ecm")
        world=d/"world.sdf";w.write(world,encoding="utf-8",xml_declaration=True)
        env=os.environ.copy();env.update(GZ_PARTITION="qw02_stop_"+str(os.getpid())+"_"+arm,GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA")
        for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
        r=dict(arm=arm,goal_count=0,motion_bridge=False,source_sha=PIN,original_run=RUN,world_sha=sha(world),product_acceptance=False)
        p=None
        with (d/"server.log").open("w") as log:
            try:
                p=subprocess.Popen(["gz","sim","-r","-s","-v2",str(world),"--force-version","8"],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                services=""
                for _ in range(16):
                    if p.poll() is not None:break
                    rc,services=call(["gz","service","-l"],env,3)
                    if "/server_control" in services.splitlines() and (d/"ecm_ticks.tsv").exists():break
                    time.sleep(.5)
                (d/"services.txt").write_text(services)
                if p.poll() is not None:raise RuntimeError("SERVER_EARLY_EXIT")
                time.sleep(5)
                if arm=="SERVER_CONTROL":
                    if "/server_control" not in services.splitlines():raise RuntimeError("SERVER_CONTROL_NOT_ADVERTISED")
                    rc,info=call(["gz","service","-i","-s","/server_control"],env);(d/"service_info.txt").write_text(info)
                    if rc or "gz.msgs.ServerControl" not in info or "gz.msgs.Boolean" not in info:raise RuntimeError("SERVER_CONTROL_TYPE_UNPROVEN")
                    rc,reply=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env)
                    r.update(service_rc=rc,service_reply=reply)
                    try:p.wait(timeout=12)
                    except subprocess.TimeoutExpired:raise RuntimeError("SERVER_CONTROL_EXIT_TIMEOUT")
                    if rc or "true" not in reply.lower():raise RuntimeError("SERVER_CONTROL_ACK_UNPROVEN")
                else:r["signal_rc"],r["signal_escalated"]=finish(p)
            except Exception as e:r["error"]=repr(e)
            finally:
                if p is not None:r["server_rc"],r["cleanup_escalated"]=finish(p)
        logtext=(d/"server.log").read_text(errors="replace")
        r.update(crash=any(x in logtext.lower() for x in ("segmentation fault","core dumped","aborted")),ecm=audit(d/"ecm_ticks.tsv"))
        r["diagnostic_clean"]=not r.get("error") and r.get("server_rc")==0 and not r["crash"] and not r["cleanup_escalated"] and r["ecm"]["rows"]>0 and not r["ecm"]["bad"] and not r["ecm"]["gaps"]
        results.append(r);(out/"results.json").write_text(json.dumps(results,indent=2)+"\n");print(json.dumps(r),flush=True)
    print("QW02_NO_GOAL_DIAGNOSTIC_ONLY",out,flush=True)
if __name__=="__main__":main()
