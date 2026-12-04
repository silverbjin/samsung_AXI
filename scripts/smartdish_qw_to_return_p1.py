#!/usr/bin/env python3
"""P1 GUI stationary payload BAAB diagnostic, no navigation or motion authorization."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import threading
import time
import xml.etree.ElementTree as ET

from smartdish_qw02_shutdown_discriminator import sha, call, finish, audit
from smartdish_qw02_auto_sensor_route import idle
from smartdish_qw02_camera_screen import capture_stats
from smartdish_e_rtf80_gate import window

RUNTIME="25ec874b54dd4428dcdc1ea6061be38146a01e3b"
RUN="20261202T144034Z-1208411"
ARCHIVE_SHA="177495a0163908a16753735fbd32ee00d4d4a3080a853ad127cb65fed7ac1b3f"
WORLD_SHA="e0107a7a405a1f368591773a71656b9ddb7f2f0e6c40b8219ae896029c58d59e"
ROBOT_SHA="450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482"
PLUGIN_SHA="c78a698511d0c47a6531a62a786b0a5943a57af670d658aa214205a91c5b28dd"
DISH_SHAS=("427c8ba7ddff7e6830505f6e784bfc64f3412e3bb9d0b6ac657837c21c583597",
           "5176d2495ee0cf7c5337e6870a27aec51c4f39d404308efdbaea6b09ca5bc549",
           "ce30095547dc197e1f3bf78d1ed01120a916624e8414e4b17c1f96200d91eda1")
ARMS=("B1_LOADED","A1_EMPTY","A2_EMPTY","B2_LOADED")
POSE=(2.661907617806855,-1.8168693102179863,.02,-1.3516250469236202)
NS=10**9

def need(ok,code):
    if not ok: raise ValueError(code)

def inputs():
    base=Path.home()/".local/state/smartdish-e-product"/RUNTIME/"runs"/RUN
    need(sha(base/"a04-live.tar.gz")==ARCHIVE_SHA,"A1_ARCHIVE_HASH")
    session=base/"a04_live/session"
    world=session/"static/world.sdf";robot=session/"static/transfer_robot.sdf"
    need(sha(world)==WORLD_SHA and sha(robot)==ROBOT_SHA,"WORLD_ROBOT_SHA")
    dishes=[session/"product_receipts/physical/b70d4398addbab0cdf3d713dfac3cfda634e952a5126c7de3cc7d806bbef741a"/f"smartdish_product_dish_{i:02}.sdf" for i in range(3)]
    for p,h in zip(dishes,DISH_SHAS):
        need(sha(p)==h,"DISH_SHA")
        model=ET.parse(p).getroot().find("model")
        need(model.findtext("static")=="false" and model.findtext("link/gravity")=="true"
             and float(model.findtext("link/inertial/mass"))==.22,"DYNAMIC_DISH")
    sensors={x.get("name"):x for x in ET.parse(robot).getroot().iter("sensor")}
    for name,rate in (("camera",30),("smartdish_tray_rgb",5)):
        q=sensors[name]
        need(q.findtext("camera/image/width")=="640" and q.findtext("camera/image/height")=="480"
             and float(q.findtext("update_rate"))==rate,"CAMERA_CONTRACT")
    need(float(sensors["hls_lfcd_lds"].findtext("update_rate"))==10
         and float(sensors["tb3_imu"].findtext("update_rate"))==200,"SENSOR_CONTRACT")
    return world,robot,dishes

def spawn(path,name,pose,env,log):
    x,y,z,yaw=pose
    rc,v=call(["ros2","run","ros_gz_sim","create","-world","restaurant","-name",name,
               "-file",str(path),"-x",str(x),"-y",str(y),"-z",str(z),"-Y",str(yaw)],env,25)
    log.write_text(v);need(rc==0,"SPAWN_"+name)

def wait_sim(rows,p,q,seconds,timeout=180):
    deadline=time.monotonic()+timeout
    while not rows:
        need(p.poll() is None and q.poll() is None and time.monotonic()<deadline,"NATIVE_START")
        time.sleep(.1)
    start=rows[-1]
    while rows[-1]["sim_ns"]-start["sim_ns"]<seconds*NS:
        need(p.poll() is None and q.poll() is None and time.monotonic()<deadline,"SIM_WINDOW_TIMEOUT")
        time.sleep(.1)
    return start,rows[-1]

def up(q):
    x,y,z,w=q
    return (2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y))

def pose_check(path,pair_path,lo,hi,loaded):
    tray=set();ground=set()
    for row in pair_path.read_text().splitlines()[1:]:
        a,b,n1,n2=row.split("\t")
        names=n1+" "+n2
        target=tray if "smartdish_product_tray" in names and "smartdish_product_dish" in names else ground if "floor::" in names and "waffle_pi::" in names else None
        if target is not None:target.update((a+":"+b,b+":"+a))
    n=0;prev=None;ids=None;origin=None;max_drift=max_turn=max_center=max_tilt=max_zerr=0.;supported=grounded=0;bad_after=[]
    with path.open() as f:
        need(len(next(f).rstrip("\n").split("\t"))==38,"ECM_HEADER")
        for lineno,line in enumerate(f,2):
            v=line.rstrip("\n").split("\t")
            if len(v)!=38 or not line.endswith("\n"):
                t=int(v[0]) if v[0].isdigit() else None
                need(t is not None and t>hi,"ECM_MALFORMED_BEFORE_OR_IN_WINDOW")
                bad_after.append({"line":lineno,"sim_ns":t,"fields":len(v)})
                continue
            t=int(v[0])
            if not lo<=t<=hi:continue
            need(prev is None or t-prev==1_000_000,"ECM_WINDOW_GAP")
            prev=t;n+=1
            ident=tuple(int(v[i]) for i in (6,14,22,30))
            need(ident[0]>0 and (all(x>0 for x in ident[1:]) and len(set(ident))==4 if loaded else ident[1:]==(0,0,0)),"ENTITY_SET")
            if ids is None:ids=ident
            need(ids==ident,"ENTITY_ID_DRIFT")
            rp=tuple(map(float,v[7:10]));rq=tuple(map(float,v[10:14]))
            if origin is None:origin=(rp,rq)
            max_drift=max(max_drift,math.dist(rp,origin[0]))
            max_turn=max(max_turn,2*math.acos(min(1.,abs(sum(x*y for x,y in zip(rq,origin[1]))))))
            pairs=set(v[5].split(";"))
            grounded+=bool(pairs & ground);supported+=bool(pairs & tray)
            if loaded:
                ru=up(rq)
                for i,j in enumerate((14,22,30)):
                    dp=tuple(map(float,v[j+1:j+4]));dq=tuple(map(float,v[j+4:j+8]))
                    delta=tuple(a-b for a,b in zip(dp,rp))
                    z=sum(a*b for a,b in zip(delta,ru))
                    center=math.sqrt(max(0.,sum(x*x for x in delta)-z*z))
                    tilt=math.acos(max(-1.,min(1.,sum(a*b for a,b in zip(up(dq),ru)))))
                    max_center=max(max_center,center);max_tilt=max(max_tilt,tilt)
                    max_zerr=max(max_zerr,abs(z-(.445+.037*(i+.5))))
    need(n==(hi-lo)//1_000_000+1,"ECM_WINDOW_COVERAGE")
    need(max_drift<=.01 and max_turn<=.02 and grounded==n,"STATIONARY_SUPPORT")
    need((supported==n and max_center<=.015 and max_tilt<=.035 and max_zerr<=.02) if loaded else supported==0,"PAYLOAD_SUPPORT_POSE")
    return dict(steps=n,ids=ids,ground_steps=grounded,tray_steps=supported,max_robot_drift_m=max_drift,
                max_robot_turn_rad=max_turn,max_dish_center_m=max_center,max_dish_tilt_rad=max_tilt,
                max_dish_zerr_m=max_zerr,malformed_after_window=bad_after,
                scope="STATIC_ECM_SUPPORT_AND_POSE_NOT_FINAL_B_QA")

def arm(name,d,source,world,robot,dishes,*,pose_transport=True,probe=None):
    d.mkdir();need(idle(),"OTHER_SIM_PRESENT")
    loaded=name.endswith("LOADED")
    w=ET.parse(world);obs=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"]
    need(len(obs)==1 and sha(Path(obs[0].get("filename")))==PLUGIN_SHA,"OBSERVER_SHA")
    need(obs[0].findtext("pose_transport_diagnostics")=="true","OBSERVER_POLICY")
    obs[0].find("output").text=str(d/"ecm")
    if not pose_transport:obs[0].find("pose_transport_diagnostics").text="false"
    wf=d/"world.sdf";w.write(wf,encoding="utf-8",xml_declaration=True)
    env=os.environ.copy();env.update(GZ_PARTITION="qw_payload_"+str(os.getpid())+"_"+name,
       GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",ROS_DOMAIN_ID="179",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE"):env.pop(k,None)
    need(not env.get("LD_PRELOAD") and env.get("DISPLAY"),"GUI_ENV")
    rc,share=call(["ros2","pkg","prefix","--share","turtlebot3_gazebo"],env)
    need(rc==0 and Path(share.strip()).is_dir(),"PINNED_OVERLAY")
    env["GZ_SIM_RESOURCE_PATH"]=str(Path(share.strip())/"models")+":"+env.get("GZ_SIM_RESOURCE_PATH","")
    r=dict(arm=name,loaded=loaded,source_sha=source,runtime_sha=RUNTIME,source_world_sha=WORLD_SHA,
           source_robot_sha=ROBOT_SHA,observer_sha=PLUGIN_SHA,dish_shas=list(DISH_SHAS) if loaded else [],
           pose=POSE,gui=True,pose_transport_diagnostics=pose_transport,goal_count=0,motion_authorization="NONE",product_acceptance=False)
    p=q=t=None;rows=[]
    with (d/"sim.log").open("w") as log,(d/"stats.jsonl").open("w") as stats:
        try:
            p=subprocess.Popen(["gz","sim","-r","-v2",str(wf),"--force-version","8"],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            for _ in range(30):
                rc,v=call(["gz","service","-l"],env,3)
                if "/world/restaurant/create" in v.splitlines() and "/server_control" in v.splitlines():break
                need(p.poll() is None,"SERVER_EARLY_EXIT");time.sleep(.5)
            else:raise ValueError("SERVICES_NOT_READY")
            spawn(robot,"waffle_pi",POSE,env,d/"robot_spawn.log")
            q=subprocess.Popen(["stdbuf","-oL","gz","topic","-e","-t","/world/restaurant/stats","--json-output"],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,start_new_session=True)
            t=threading.Thread(target=capture_stats,args=(q,rows,stats),daemon=True);t.start()
            wait_sim(rows,p,q,3)
            if loaded:
                for i,dp in enumerate(dishes):
                    m=ET.parse(dp).getroot().find("model");x,y,z,roll,pitch,yaw=map(float,m.findtext("pose").split())
                    spawn(dp,m.get("name"),(x,y,z,yaw),env,d/f"dish_{i}_spawn.log")
            rc,v=call(["gz","topic","-l"],env,5);(d/"topics.txt").write_text(v)
            need(rc==0 and all(x in v.splitlines() for x in ("/scan","/camera/image_raw","/smartdish/tray/image_raw")),"SENSOR_TOPICS")
            wait_sim(rows,p,q,10)
            if probe is not None:probe.start(p.pid,d/"thread_samples.jsonl")
            try:a,b=wait_sim(rows,p,q,20.2)
            finally:
                if probe is not None:r["thread_probe"]=probe.finish()
            m=window(rows,a["steady_ns"],b["steady_ns"])
            need(m["samples"]>=80 and m["sim_ns"]>=20*NS and .95<=m["native_real_to_steady"]<=1.05,"METRIC_COVERAGE")
            r["rtf"]=m;r["sim_bounds"]=[a["sim_ns"],b["sim_ns"]]
            rc,v=call(["gz","service","-i","-s","/server_control"],env);(d/"service_info.txt").write_text(v)
            need(rc==0 and "gz.msgs.ServerControl" in v and "gz.msgs.Boolean" in v,"STOP_TYPE")
            rc,v=call(["gz","service","-s","/server_control","--reqtype","gz.msgs.ServerControl","--reptype","gz.msgs.Boolean","--timeout","3000","--req","stop: true"],env)
            r["stop_ack"]=rc==0 and "data: true" in v
            need(r["stop_ack"],"STOP_ACK");p.wait(timeout=20)
        except Exception as e:r["error"]=repr(e)
        finally:
            if q is not None:finish(q)
            if t is not None:t.join(timeout=5)
            if p is not None:r["server_rc"],r["cleanup_escalated"]=finish(p)
    r["idle_after"]=idle()
    if "sim_bounds" in r:
        try:r["physics"]=pose_check(d/"ecm_ticks.tsv",d/"ecm_pairs.tsv",*r["sim_bounds"],loaded)
        except Exception as e:r["physics_error"]=repr(e)
    r["ecm"]=audit(d/"ecm_ticks.tsv")
    r["shutdown_clean"]=r.get("server_rc")==0 and r["ecm"]["bad"]==0 and r["ecm"]["gaps"]==0 and r["idle_after"]
    # Existing post-window shutdown RED remains a separate gate; never erase it.
    r["metric_valid"]=not r.get("error") and "physics" in r and "rtf" in r and r.get("stop_ack") and r["idle_after"] and not r.get("cleanup_escalated",True)
    r["files"]={p.name:sha(p) for p in d.iterdir() if p.is_file()}
    return r

def compare(history):
    if tuple(x["arm"] for x in history)!=ARMS or not all(x["metric_valid"] for x in history):
        return {"decision":"HOLD_INCOMPLETE"}
    a=[x["rtf"]["native_rtf"] for x in history if not x["loaded"]]
    b=[x["rtf"]["native_rtf"] for x in history if x["loaded"]]
    delta=(sum(a)-sum(b))*50
    drift=max(abs(a[0]-a[1]),abs(b[0]-b[1]))*100
    return dict(decision="PAYLOAD_COST_REPRODUCED" if delta>=3 and drift<=3 else "HOLD_DRIFT_OR_EFFECT",
                empty=a,loaded=b,empty_minus_loaded_pp=delta,drift_pp=drift)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    need(os.geteuid()!=0 and os.uname().nodename.lower()=="desktop-edhhfag" and os.environ.get("WSL_DISTRO_NAME"),"HOST_SCOPE")
    w,r,ds=inputs();a.out.mkdir(parents=True,exist_ok=False);history=[]
    def save():
        data=dict(source_sha=a.source,runtime_sha=RUNTIME,original_run=RUN,scope="GUI_STATIONARY_DIAGNOSTIC",history=history,comparison=compare(history),goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE",product_acceptance=False)
        tmp=a.out/"state.tmp";tmp.write_text(json.dumps(data,indent=2)+"\n");tmp.replace(a.out/"state.json")
    save()
    for name in ARMS:
        print("P1_DISPATCH",name,flush=True)
        try:result=arm(name,a.out/name,a.source,w,r,ds)
        except Exception as e:result=dict(arm=name,metric_valid=False,error=repr(e),idle_after=idle())
        history.append(result);save();print("P1_JOIN",json.dumps(result),flush=True)
        if not result["metric_valid"]:break
    print("P1_TERMINAL",compare(history),sha(a.out/"state.json"),flush=True)
    if compare(history)["decision"]=="HOLD_INCOMPLETE":raise SystemExit(2)

if __name__=="__main__":main()
