#!/usr/bin/env python3
"""Isolated 2ms feasibility screen; no product release, no mission, no changed gate."""
import argparse,csv,fcntl,hashlib,json,math,os,pathlib,statistics,subprocess,xml.etree.ElementTree as E
from smartdish_mvp_i5_collision_candidate import summarize_arm
from smartdish_mvp_i5_dart_archive_geometry import BASE,inputs,require,digest
from smartdish_mvp_i5_dart_fixture import DART,PLUGIN
PRIOR="29cef35f1414491ebd6d16d2085568caaf9b3817869bf4c2f39af06efdc1a86c"
PROBE="84ae96fac5391fa0fc079c075c3fea928db4c555cec9e91cfe0f654ae1e62216"
NAMES=[f"smartdish_product_dish_{i:02}" for i in range(3)]
def review(arm,dt,sim_ns=3000000000):
    require(sim_ns%dt==0,"step duration")
    steps=sim_ns//dt
    def read(p,sep):
        with p.open() as f:r=list(csv.DictReader(f,delimiter=sep))
        require(all(None not in x and all(v is not None for v in x.values()) for x in r),"truncated")
        return r
    w=next(arm.glob("trace.*.csv"));c=arm/"trace.contacts.tsv";e=arm/"ecm_ticks.tsv";pairs=arm/"ecm_pairs.tsv"
    rr=read(w,",");cc=read(c,"\t");ee=read(e,"\t")
    require(len(rr)==len(ee)==steps and len(cc)==steps//10,"coverage")
    require(all(int(x["seq"])==i and int(x["solver_calls"])==1 and 0<=int(x["solver_cpu_ns"])<=int(x["world_cpu_ns"]) for i,x in enumerate(rr,1)),"trace coverage")
    require(all(int(x["iteration"])==i and int(x["sim_ns"])==i*dt and int(x["dt_ns"])==dt for i,x in enumerate(ee,1)),"actual step coverage")
    require(all(int(x["seq"])==i*10 and x["detector"]=="bullet" and int(x["max_contacts"])==10000 for i,x in enumerate(cc,1)),"detector")
    # Compare equal simulated duration; contact sample coverage is not formal product physics.
    ss=rr[steps//2:];es=ee[steps//2:];cs=cc[steps//20:]
    def xyz(x,n):return [float(x[n+"_"+k]) for k in "xyz"]
    def tilt(x,n):
        a,b,c,d=[float(x[n+"_q"+k]) for k in "xyzw"]
        return math.acos(max(-1,min(1,1-2*(a*a+b*b)/(a*a+b*b+c*c+d*d))))
    def graph(x):
        edges=[]
        for v in x["pairs"].split(";"):
            if not v:continue
            key,num=v.rsplit("=",1);a,b=key.split("|",1)
            require(int(num)>0,"bad pair")
            def tag(n):
                if "waffle_pi" in n and "smartdish_product_tray" in n:return "TRAY"
                return next((d for d in NAMES if d in n),None)
            a,b=tag(a),tag(b)
            if a and b:edges.append((a,b))
        seen={"TRAY"}
        for _ in range(3):
            for a,b in edges:
                if a in seen:seen.add(b)
                if b in seen:seen.add(a)
        return set(NAMES)<=seen
    pose={}
    for i,n in enumerate(NAMES):
        rel=[[a-b for a,b in zip(xyz(x,n),xyz(x,"waffle_pi"))] for x in es]
        pose[n]={"present_all":all(int(x[n+"_id"])>0 for x in ee),"xy_max_m":max(math.hypot(x[0],x[1]) for x in rel),"height_error_max_m":max(abs(x[2]-(.445+.037*(i+.5))) for x in rel),"tilt_max_rad":max(tilt(x,n) for x in es)}
    drift=math.dist(xyz(es[0],"waffle_pi"),xyz(es[-1],"waffle_pi"))
    support=sum(graph(x) for x in cs)
    ok=support==len(cs) and drift<.02 and all(v["present_all"] and v["xy_max_m"]<=.10 and v["height_error_max_m"]<=.015 and v["tilt_max_rad"]<=.10 for v in pose.values())
    out=dict(dt_ns=dt,steps=steps,settled_steps=len(ss),sampled_contacts=len(cs),support_connected_samples=support,physical_screen_pass=ok,pose=pose,robot_drift_m=drift,contact_count_mean=statistics.mean(int(x["contacts"]) for x in cs),max_penetration_m=max(float(x["max_penetration_m"]) for x in cs),raw_sha256={x.name:digest(x) for x in (w,c,e,pairs)})
    for k in ("world_cpu_ns","solver_cpu_ns","world_wall_ns","solver_wall_ns"):
        out[k+"_per_sim_second"]=sum(int(x[k]) for x in ss)/(len(ss)*dt/1e9)
        out[k+"_per_step"]=statistics.mean(int(x[k]) for x in ss)
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=pathlib.Path);ap.add_argument("--pin",required=True);a=ap.parse_args()
    repo=pathlib.Path(__file__).resolve().parents[1]
    def git(*v):return subprocess.check_output(["git","-C",str(repo),*v],text=True,timeout=10).strip()
    require(git("rev-parse","HEAD")==a.pin and not git("status","--porcelain","--untracked-files=no"),"pin")
    require(os.getuid()!=0 and os.environ.get("WSL_DISTRO_NAME") and not os.environ.get("SMARTDISH_E_OWNER_CONSENT"),"scope")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
    x,y=lock.stat(),os.fstat(9);require((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    prior=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/i5-collision-screen-ZACLC5/result"
    require(digest(prior/"independent_review.json")==PRIOR and digest(prior/"probe.so")==PROBE,"prior evidence")
    old=review(prior/"bullet",1000000)
    old_receipt=json.loads((prior/"independent_review.json").read_text())
    require(old["physical_screen_pass"] and old["raw_sha256"]==old_receipt["arms"]["bullet"]["raw_hashes"],"baseline raw")
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);arm=out/"step2ms";arm.mkdir()
    root=E.parse(prior/"bullet/scene.sdf").getroot();w=root.find("world")
    require(w.findtext("physics/max_step_size")=="0.001","baseline step")
    w.find("physics/max_step_size").text="0.002"
    for p in w.findall("plugin"):
        if p.get("name")=="smartdish::A04Observer":p.find("output").text=str(arm/"ecm")
    f=arm/"scene.sdf";f.write_bytes(E.tostring(root))
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    env=dict(os.environ,GZ_PARTITION="rtf80_step_screen_"+str(os.getpid()),LD_PRELOAD=str(prior/"probe.so"),I5_DART=DART,I5_TRACE=str(arm/"trace"),GZ_SIM_RESOURCE_PATH=str(models)+":"+os.environ.get("GZ_SIM_RESOURCE_PATH",""))
    with (arm/"launch.log").open("x") as log:
        p=subprocess.run(["gz","sim","-s","-r","--iterations","1500","--physics-engine","gz-physics-dartsim-plugin",str(f)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=75)
    result=dict(scope="ISOLATED_STEP_FEASIBILITY_NOT_PRODUCT_OR_RTF_ACCEPTANCE",source_sha=a.pin,prior_review_sha256=PRIOR,probe_sha256=PROBE,scene_sha256=digest(f),baseline_scene_sha256=digest(prior/"bullet/scene.sdf"),dart_sha256=digest(pathlib.Path(DART)),physics_sha256=digest(pathlib.Path(PLUGIN)),baseline=old,exit_code=p.returncode,log_sha256=digest(arm/"launch.log"),motion_authorized=False,product_acceptance=False,owner_acceptance="HOLD")
    try:
        require(p.returncode==0,"gazebo exit")
        result["candidate"]=review(arm,2000000)
        result["status"]="SCREEN_REVIEW_REQUIRED"
    except Exception as e:result.update(status="HOLD_INCOMPLETE_OR_UNSAFE",error=str(e))
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result),flush=True)
if __name__=="__main__":main()
