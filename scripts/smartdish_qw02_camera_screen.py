#!/usr/bin/env python3
"""Sequential real headless camera screening; no motion, no product acceptance."""
import base64,json,os,signal,subprocess,sys,threading,time
from pathlib import Path
from xml.etree import ElementTree as ET
from smartdish_qw02_camera_policy import write,TRIGGER,PRODUCT_WIDTH,PRODUCT_HEIGHT
from smartdish_qw02_shutdown_discriminator import sha,call,finish,audit
from smartdish_qw02_auto_sensor_route import idle,PIN,RUN,ROOT
from smartdish_e_rtf80_gate import window
ARMS=("BASELINE_A","FRONT_OFF","TRAY_OFF","TRAY_2HZ","TRAY_TRIGGERED","PRODUCT_CANDIDATE","BASELINE_B")
TRAY="/smartdish/tray/image_raw"
def ns(x):return int(x.get("sec",0))*10**9+int(x.get("nsec",0))
def capture_stats(p,rows,f):
    dec=json.JSONDecoder();buf=""
    for line in p.stdout:
        buf+=line
        while buf.strip():
            buf=buf.lstrip()
            try:x,n=dec.raw_decode(buf)
            except ValueError:break
            buf=buf[n:];row=dict(steady_ns=time.monotonic_ns(),sim_ns=ns(x["simTime"]),real_ns=ns(x["realTime"]),iterations=int(x.get("iterations",0)),paused=bool(x.get("paused",False)),native_rtf=float(x.get("realTimeFactor",0)))
            rows.append(row);f.write(json.dumps(row)+"\n");f.flush()
def quiet_frame(d,env,name,seconds=4):
    # Keep a real subscribed observer for the entire window. Timeout alone is not proof:
    # positive fresh-frame observation on this very topic is mandatory in trigger mode.
    with (d/(name+".json")).open("w") as f:
        p=subprocess.Popen(["gz","topic","-e","-t",TRAY,"-n","1","--json-output"],env=env,stdout=f,stderr=subprocess.DEVNULL,start_new_session=True)
        elapsed=False
        try:p.wait(timeout=seconds)
        except subprocess.TimeoutExpired:elapsed=True
        finally:finish(p)
    return elapsed and (d/(name+".json")).stat().st_size==0
def trigger_test(d,env,width=640,height=480):
    assert quiet_frame(d,env,"quiet_before"),"UNTRIGGERED_FRAME_BEFORE"
    f=d/"trigger_frame.json"
    with f.open("w") as log:
        p=subprocess.Popen(["gz","topic","-e","-t",TRAY,"-n","1","--json-output"],env=env,stdout=log,stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            time.sleep(1)
            rc,v=call(["gz","topic","-i","-t",TRIGGER],env,4);(d/"trigger_info.txt").write_text(v)
            if rc or "gz.msgs.Boolean" not in v:raise RuntimeError("TRIGGER_TYPE")
            rc,v=call(["gz","topic","-t",TRIGGER,"-m","gz.msgs.Boolean","-p","data: true"],env,4);(d/"trigger_publish.txt").write_text(v)
            if rc:raise RuntimeError("TRIGGER_PUBLISH")
            p.wait(timeout=10)
            if p.returncode:raise RuntimeError("TRIGGER_RECEIVE")
        finally:finish(p)
    x=json.loads(f.read_text());assert x["width"]==width and x["height"]==height and len(base64.b64decode(x["data"],validate=True))==width*height*3
    assert quiet_frame(d,env,"quiet_after"),"UNTRIGGERED_FRAME_AFTER"
    return dict(quiet_before=True,triggered_frame_sha256=sha(f),quiet_after=True,width=width,height=height,bytes=width*height*3)
def arm(name,d,st):
    d.mkdir();assert idle(),"OTHER_SIM"
    mode="BASELINE" if name.startswith("BASELINE") else name
    robot=d/"robot.sdf";write(st/"transfer_robot.sdf",robot,mode)
    w=ET.parse(st/"world.sdf");o=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"]
    assert len(o)==1 and sha(Path(o[0].get("filename")))=="c46f4a20d9bd0ff4a0124e41b94d091bac6f6764d851266c947a5412eb3ddbef"
    o[0].find("output").text=str(d/"ecm");o[0].find("pose_transport_diagnostics").text="false"
    world=d/"world.sdf";w.write(world,encoding="utf-8",xml_declaration=True)
    env=os.environ.copy();env.update(GZ_PARTITION="qw02_camera_"+str(os.getpid())+"_"+name,GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",ROS_DOMAIN_ID="179",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
    assert not env.get("LD_PRELOAD"),"AMBIENT_PRELOAD"
    rc,share=call(["ros2","pkg","prefix","--share","turtlebot3_gazebo"],env)
    assert rc==0 and Path(share.strip()).is_dir(),"PINNED_OVERLAY"
    env["GZ_SIM_RESOURCE_PATH"]=str(Path(share.strip())/"models")+":"+env.get("GZ_SIM_RESOURCE_PATH","")
    r=dict(arm=name,mode=mode,robot_sha256=sha(robot),world_sha256=sha(world),source_sha=PIN,original_run=RUN,scope="HEADLESS_ROBOT_NO_BRIDGE_NO_NAV_NO_GOAL",goal_count=0,motion_authorization="NONE",product_acceptance=False)
    p=q=t=None;rows=[]
    with (d/"server.log").open("w") as log,(d/"stats.jsonl").open("w") as stats:
        try:
            p=subprocess.Popen(["gz","sim","-r","-s","-v2",str(world),"--force-version","8"],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            for _ in range(20):
                rc,v=call(["gz","service","-l"],env,3)
                if "/world/restaurant/create" in v.splitlines() and "/server_control" in v.splitlines():break
                if p.poll() is not None:raise RuntimeError("SERVER_EARLY_EXIT")
                time.sleep(.5)
            else:raise RuntimeError("SERVICES_NOT_READY")
            rc,v=call(["ros2","run","ros_gz_sim","create","-world","restaurant","-name","waffle_pi","-file",str(robot),"-x","-2.60","-y","-2.20","-z","0.02","-Y","0"],env,20)
            (d/"spawn.log").write_text(v)
            if rc:raise RuntimeError("SPAWN")
            time.sleep(3)
            rc,v=call(["gz","topic","-l"],env,3);(d/"topics.txt").write_text(v)
            assert rc==0 and "/scan" in v.splitlines(),"SCAN_TOPIC"
            if mode in ("FRONT_OFF","PRODUCT_CANDIDATE"):assert "/camera/image_raw" not in v.splitlines(),"FRONT_PRESENT"
            if mode=="TRAY_OFF":assert TRAY not in v.splitlines(),"TRAY_PRESENT"
            if mode in ("TRAY_TRIGGERED","PRODUCT_CANDIDATE"):r["trigger"]=trigger_test(d,env,*( (PRODUCT_WIDTH,PRODUCT_HEIGHT) if mode=="PRODUCT_CANDIDATE" else (640,480)))
            q=subprocess.Popen(["stdbuf","-oL","gz","topic","-e","-t","/world/restaurant/stats","--json-output"],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,start_new_session=True)
            t=threading.Thread(target=capture_stats,args=(q,rows,stats),daemon=True);t.start()
            time.sleep(5);lo=time.monotonic_ns();time.sleep(12);hi=time.monotonic_ns()
            assert p.poll() is None and q.poll() is None,"MEASUREMENT_CHILD_EXIT"
            m=window(rows,lo,hi);assert m["samples"]>=80 and .95<=m["native_real_to_steady"]<=1.05,"METRIC_COVERAGE"
            r["rtf"]=m
            rc,v=call(["gz","service","-i","-s","/server_control"],env);(d/"service_info.txt").write_text(v)
            assert rc==0 and "gz.msgs.ServerControl" in v and "gz.msgs.Boolean" in v,"STOP_TYPE"
            rc,v=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env);r["stop_ack"]=rc==0 and "data: true" in v
            assert r["stop_ack"],"STOP_ACK"
            p.wait(timeout=15)
        except Exception as e:r["error"]=repr(e)
        finally:
            if q is not None:finish(q)
            if t is not None:t.join(timeout=5)
            if p is not None:r["server_rc"],r["cleanup_escalated"]=finish(p)
    r["ecm"]=audit(d/"ecm_ticks.tsv");r["stats_sha256"]=sha(d/"stats.jsonl");r["log_sha256"]=sha(d/"server.log")
    r["idle_after"]=idle()
    r["metric_valid"]="rtf" in r and r["idle_after"] and not r.get("cleanup_escalated",True)
    r["shutdown_clean"]=r.get("server_rc")==0 and r["ecm"]["bad"]==0 and r["ecm"]["gaps"]==0 and r["idle_after"]
    return r
def main():
    assert os.geteuid()!=0 and os.uname().nodename.lower()=="desktop-edhhfag" and os.environ.get("WSL_DISTRO_NAME")
    st=ROOT/"session/static";assert sha(st/"world.sdf")=="ef0618a212275bba8786205825e9beeee83a09ad8392d26f36bd26a1c71a0f7c" and sha(st/"transfer_robot.sdf")=="450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482"
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);history=[]
    for name in ARMS:
        print("AUTO_DISPATCH",name,flush=True)
        try:r=arm(name,out/name,st)
        except Exception as e:r=dict(arm=name,error=repr(e),metric_valid=False,idle_after=idle())
        history.append(r);tmp=out/"state.tmp";tmp.write_text(json.dumps(history,indent=2)+"\n");tmp.replace(out/"state.json")
        print("AUTO_JOIN",json.dumps(r),flush=True)
        # An unavailable trigger is a distinct hypothesis; stop rather than blind re-run.
        if not r["metric_valid"] or not r["idle_after"]:break
    by={r["arm"]:r for r in history};complete=tuple(by)==ARMS and all(r["metric_valid"] for r in history)
    result=dict(scope="SCREENING_ONLY_NO_PRODUCT_ACCEPTANCE",complete=complete,history=history,goal_pass=False,product_acceptance=False)
    if complete:
        a=by["BASELINE_A"]["rtf"]["native_rtf"];b=by["BASELINE_B"]["rtf"]["native_rtf"];result["baseline_drift_pp"]=abs(a-b)*100
        result["deltas_pp"]={k:(v["rtf"]["native_rtf"]-(a+b)/2)*100 for k,v in by.items() if not k.startswith("BASELINE")}
        result["decision"]="SCREENING_REQUIRES_ABBA_CONFIRMATION"
    else:result["decision"]="HOLD_FIRST_INCOMPLETE_ARM"
    (out/"result.json").write_text(json.dumps(result,indent=2)+"\n");print("AUTO_TERMINAL",result["decision"],sha(out/"result.json"),flush=True)
if __name__=="__main__":main()
