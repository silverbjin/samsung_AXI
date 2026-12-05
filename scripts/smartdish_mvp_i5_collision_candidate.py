#!/usr/bin/env python3
"""Isolated collision-detector candidate screening; never changes product physics."""
import argparse,csv,fcntl,hashlib,json,math,os,pathlib,re,statistics,subprocess,xml.etree.ElementTree as E
from smartdish_mvp_i5_dart_archive_geometry import BASE,PIN,RUN,ARCHIVE,inputs,scene,require,digest
from smartdish_mvp_i5_dart_fixture import CPP,DART,PLUGIN
DROOT="/opt/ros/jazzy/opt/gz_dartsim_vendor"
SCOPE="I5_ISOLATED_COLLISION_DETECTOR_SCREEN_NO_PRODUCT_PROMOTION"
LEDGER="docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
NAMES=("smartdish_product_dish_00","smartdish_product_dish_01","smartdish_product_dish_02")
def source():
    inc=r'''
#include <dart/constraint/ConstraintSolver.hpp>
#include <dart/collision/CollisionDetector.hpp>
#include <dart/collision/CollisionResult.hpp>
#include <dart/collision/CollisionObject.hpp>
#include <dart/dynamics/ShapeNode.hpp>
#include <dart/dynamics/BodyNode.hpp>
#include <dart/dynamics/Skeleton.hpp>
#include <map>
#include <string>
static std::string model(const dart::collision::CollisionObject* o){
 if(!o)return "?";auto f=o->getShapeFrame();auto n=f?f->asShapeNode():nullptr;
 if(!n)return "?";auto b=n->getBodyNodePtr();if(!b)return "?";auto sk=b->getSkeleton();return sk?sk->getName()+"/"+b->getName():"?";
}
static void contacts(void* self){
 auto* v=static_cast<dart::constraint::ConstraintSolver*>(self);
 if((s.seq+1)%10!=0)return;
 static FILE* q=[](){std::string path=std::string(getenv("I5_TRACE"))+".contacts.tsv";FILE* f=fopen(path.c_str(),"wx");if(!f)abort();fputs("seq\tdetector\tmax_contacts\tcontacts\tpairs\tmax_penetration_m\n",f);return f;}();
 const auto& res=v->getLastCollisionResult();std::map<std::string,unsigned> pairs;double maxdepth=0;
 for(const auto& c:res.getContacts()){
  auto a=model(c.collisionObject1),b=model(c.collisionObject2);if(b<a)std::swap(a,b);++pairs[a+"|"+b];
  if(c.penetrationDepth>maxdepth)maxdepth=c.penetrationDepth;
 }
 std::string p;for(const auto& kv:pairs){if(!p.empty())p+=";";p+=kv.first+"="+std::to_string(kv.second);}
 fprintf(q,"%llu\t%s\t%zu\t%zu\t%s\t%.12g\n",(unsigned long long)(s.seq+1),v->getCollisionDetector()->getType().c_str(),v->getCollisionOption().maxNumContacts,res.getNumContacts(),p.c_str(),maxdepth);
 if((s.seq+1)%100==0)fflush(q);
}
'''
    a='extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv(void* self)'
    s=CPP.replace(a,inc+a)
    s=s.replace('++s.n;}else f(self);--s.solver;','++s.n;contacts(self);}else f(self);--s.solver;')
    s=s.replace('(unsigned long long)s.w)<0)abort();','(unsigned long long)s.w)<0)abort();\n if(s.seq%100==0)fflush(output());')
    require(s.count("contacts(self)")==1,"probe source")
    return s
def scene_with_detector(values,arm,detector):
    data,pose=scene(values,True,arm);root=E.fromstring(data);world=root.find("world")
    require(world.find("physics") is None,"unexpected physics")
    if detector!="implicit":
        p=E.Element("physics",name="i5_candidate",type="dart")
        E.SubElement(p,"max_step_size").text="0.001"
        E.SubElement(p,"real_time_factor").text="1"
        E.SubElement(E.SubElement(p,"dart"),"collision_detector").text=detector
        world.insert(0,p)
    return E.tostring(root,encoding="utf-8"),pose
def numeric(p,sep,keys):
    with p.open() as f:rows=list(csv.DictReader(f,delimiter=sep))
    require(all(None not in r and all(v is not None for v in r.values()) for r in rows),"truncated "+p.name)
    return [{k:int(r[k]) for k in keys} for r in rows]
def summarize_arm(arm,steps,detector):
    w=next(arm.glob("trace.*.csv"));rows=numeric(w,",",["seq","tid","world_cpu_ns","solver_cpu_ns","solver_calls"])
    require(len(rows)==steps and [r["seq"] for r in rows]==list(range(1,steps+1)) and all(r["solver_calls"]==1 and 0<=r["solver_cpu_ns"]<=r["world_cpu_ns"] for r in rows),"solver coverage")
    with (arm/"trace.contacts.tsv").open() as f:c=list(csv.DictReader(f,delimiter="\t"))
    require(len(c)==steps//10 and [int(r["seq"]) for r in c]==list(range(10,steps+1,10)),"contacts coverage")
    actual={r["detector"].lower() for r in c}
    require(len(actual)==1 and (detector=="implicit" or actual=={detector}),"effective detector "+str(actual))
    caps={int(r["max_contacts"]) for r in c};require(len(caps)==1,"contact cap drift")
    cc=c[steps//20:];rr=rows[steps//2:]
    with (arm/"ecm_ticks.tsv").open() as f:ec=list(csv.DictReader(f,delimiter="\t"))
    require(len(ec)==steps and all(None not in r and all(v is not None for v in r.values()) and int(r["iteration"])==i and int(r["sim_ns"])==i*1000000 and int(r["dt_ns"])==1000000 for i,r in enumerate(ec,1)),"ECM coverage")
    es=ec[steps//2:];robot="waffle_pi"
    def xyz(r,d):return [float(r[d+"_"+k]) for k in "xyz"]
    def tilt(r,d):
        x,y,z,w=[float(r[d+"_q"+k]) for k in "xyzw"];norm=x*x+y*y+z*z+w*w
        return math.acos(max(-1,min(1,1-2*(x*x+y*y)/norm)))
    drift=math.dist(xyz(es[0],robot),xyz(es[-1],robot))
    pose={}
    for i,d in enumerate(NAMES):
        rel=[[a-b for a,b in zip(xyz(r,d),xyz(r,robot))] for r in es]
        expected=.445+.037*(i+.5)
        pose[d]=dict(max_xy_m=max(math.hypot(v[0],v[1]) for v in rel),relative_z_min_m=min(v[2] for v in rel),relative_z_max_m=max(v[2] for v in rel),max_height_error_m=max(abs(v[2]-expected) for v in rel),max_tilt_rad=max(tilt(r,d) for r in es),present_all=all(int(r[d+"_id"])>0 for r in es))
    def graph(row):
        edges=[]
        for item in row["pairs"].split(";"):
            if not item:continue
            key,n=item.rsplit("=",1);a,b=key.split("|",1)
            require(int(n)>0,"contact pair count")
            def classify(s):
                if "waffle_pi" in s and "smartdish_product_tray" in s:return "TRAY"
                for d in NAMES:
                    if d in s:return d
                return None
            a,b=classify(a),classify(b)
            if a and b and a!=b:edges.append(tuple(sorted((a,b))))
        reachable={"TRAY"}
        for _ in range(3):
            for a,b in edges:
                if a in reachable:reachable.add(b)
                if b in reachable:reachable.add(a)
        return set(NAMES)<=reachable
    support=sum(graph(x) for x in cc)
    pose_pass=drift<.02 and all(v["present_all"] and v["max_xy_m"]<=.10 and v["max_height_error_m"]<=.015 and v["max_tilt_rad"]<=.10 for v in pose.values())
    return dict(detector=next(iter(actual)),max_contacts=next(iter(caps)),steps=steps,settled_steps=len(rr),sampled_contacts=len(cc),support_connected_samples=support,support_graph_sample_example=cc[len(cc)//2]["pairs"],pose=pose,robot_drift_m=drift,pose_screen_pass=pose_pass,physical_screen_pass=pose_pass and support==len(cc),solver_cpu_us=statistics.mean(r["solver_cpu_ns"] for r in rr)/1000,world_cpu_us=statistics.mean(r["world_cpu_ns"] for r in rr)/1000,contact_count_mean=statistics.mean(int(r["contacts"]) for r in cc),max_penetration_m=max(float(r["max_penetration_m"]) for r in cc),raw_sha256={p.name:digest(p) for p in [w,arm/"trace.contacts.tsv",arm/"ecm_ticks.tsv",arm/"ecm_pairs.tsv"]},scope="STATIONARY_SAMPLED_SUPPORT_SCREEN_NOT_PRODUCT_PHYSICAL_GATE")
def admission(a):
    pin=os.environ["I5_SOURCE_PIN"];release=os.environ["I5_COLLISION_RELEASE_PIN"];r=pathlib.Path.home()/"samsung_AXI"
    def git(*args):return subprocess.check_output(["git","-C",str(r),*args],timeout=10)
    require(git("rev-parse",release+"^").decode().strip()==pin and git("diff","--name-only",pin,release).decode().splitlines()==[LEDGER],"release identity")
    require(git("show",pin+":scripts/"+pathlib.Path(__file__).name)==pathlib.Path(__file__).read_bytes(),"source")
    state=json.loads(git("show",release+":"+LEDGER));c=state["next"]["claim"]
    require(state["next"]["status"]=="MVP_I5_COLLISION_SCREEN_CLAIMED" and state["next"]["job"] is None and c["scope"]==SCOPE and c["source_sha"]==pin and c["steps"]==a.steps and c["arms"]==a.arms and c["motion_authorized"] is False and c["product_acceptance"] is False and state["owner_acceptance"]=="HOLD","claim")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock";x,y=lock.stat(),os.fstat(9)
    require((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock identity");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return c
def compile_probe(out):
    cpp=out/"probe.cpp";cpp.write_text(source());lib=out/"probe.so"
    subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared","-Wformat=2","-Werror=format","-I"+DROOT+"/include","-I/usr/include/eigen3",str(cpp),"-L"+DROOT+"/lib","-Wl,-rpath,"+DROOT+"/lib","-ldart","-ldl","-o",str(lib)],check=True,timeout=90)
    return lib
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=pathlib.Path);ap.add_argument("--steps",type=int,default=3000);ap.add_argument("--arms",nargs="+",choices=["implicit","bullet","fcl"],default=["implicit","bullet","fcl"]);a=ap.parse_args()
    require(a.steps>=2000 and a.steps<=6000 and a.steps%200==0 and len(set(a.arms))==len(a.arms),"args");claim=admission(a)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);values,index=inputs();lib=compile_probe(out)
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    result=dict(scope=SCOPE,claim=claim,source_sha=os.environ["I5_SOURCE_PIN"],release_sha=os.environ["I5_COLLISION_RELEASE_PIN"],original_archive=ARCHIVE,indexed_inputs=index,probe_sha256=digest(lib),dart_sha256=digest(pathlib.Path(DART)),physics_sha256=digest(pathlib.Path(PLUGIN)),steps=a.steps,arms=[],product_acceptance=False,owner_acceptance="HOLD",physical="HOLD")
    for det in a.arms:
        arm=out/det;arm.mkdir();data,_=scene_with_detector(values,arm,det);f=arm/"scene.sdf";f.write_bytes(data)
        env=dict(os.environ,GZ_PARTITION="i5_collision_"+str(os.getpid())+"_"+det,LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(arm/"trace"),GZ_SIM_RESOURCE_PATH=str(models)+":"+os.environ.get("GZ_SIM_RESOURCE_PATH",""))
        with (arm/"launch.log").open("w") as log:
            p=subprocess.run(["gz","sim","-s","-r","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(f)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=75)
        row=dict(arm=det,exit_code=p.returncode,scene_sha256=digest(f),log_sha256=digest(arm/"launch.log"))
        try:row.update(summarize_arm(arm,a.steps,det))
        except (ValueError,RuntimeError,StopIteration,FileNotFoundError,KeyError,TypeError) as exc:row.update(status="HOLD_INCOMPLETE_OR_UNSAFE",first_fault=str(exc))
        result["arms"].append(row);(out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":main()
