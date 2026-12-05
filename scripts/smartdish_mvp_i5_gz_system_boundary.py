#!/usr/bin/env python3
"""I5 diagnostic server system boundaries, no ROS bridge/subscribers or product motion."""
import argparse,csv,hashlib,json,os,pathlib,statistics,subprocess,xml.etree.ElementTree as E
from smartdish_mvp_i5_dart_fixture import CPP,DART,PLUGIN,summarize
from smartdish_mvp_i5_dart_archive_geometry import BASE,PIN,RUN,ARCHIVE,inputs,scene,review_ecm,require,digest
ROOT="/opt/ros/jazzy/opt/gz_sim_vendor"
PLUG=ROOT+"/lib/gz-sim-8/plugins/"
SYSTEMS={
"physics":("Physics6UpdateERKNS1_10UpdateInfoERNS1_22EntityComponentManagerE",24,"physics"),
"contact_pre":("Contact9PreUpdateERKNS1_10UpdateInfoERNS1_22EntityComponentManagerE",8,"contact"),
"contact_post":("Contact10PostUpdateERKNS1_10UpdateInfoERKNS1_22EntityComponentManagerE",16,"contact")}
def source():
    src=CPP+r'''
#include <gz/sim/Types.hh>
using Info=gz::sim::UpdateInfo;
using Callback=void(*)(void*,const Info&,void*);
static Callback get(const char* sym,const char* path){
 void* h=dlopen(path,RTLD_LAZY|RTLD_NOLOAD);void* f=h?dlsym(h,sym):nullptr;
 if(!f){fprintf(stderr,"I5 system unresolved %s\n",sym);abort();}
 return reinterpret_cast<Callback>(f);
}
static thread_local unsigned nesting[3]{};
static thread_local FILE* logs[3]{};
static FILE* syslog(unsigned i,const char* kind){
 if(!logs[i]){
  char path[4096];const char* base=getenv("I5_TRACE");if(!base)abort();
  long tid=syscall(SYS_gettid);int n=snprintf(path,sizeof(path),"%s.%s.%ld.%ld.tsv",base,kind,long(getpid()),tid);
  if(n<0||n>=int(sizeof(path)))abort();
  logs[i]=fopen(path,"wx");if(!logs[i]||setvbuf(logs[i],nullptr,_IOFBF,262144))abort();
  fputs("iteration\tsim_ns\ttid\tcpu_ns\twall_ns\tworld_calls\n",logs[i]);
 }
 return logs[i];
}
static void call(unsigned i,const char* kind,Callback f,void* self,const Info& info,void* ecm){
 if(nesting[i]++){f(self,info,ecm);--nesting[i];return;}
 if(info.paused||info.dt<=decltype(info.dt)::zero()){f(self,info,ecm);--nesting[i];return;}
 U before=s.seq,w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
 f(self,info,ecm);
 U dc=now(CLOCK_THREAD_CPUTIME_ID)-c,dw=now(CLOCK_MONOTONIC)-w;
 --nesting[i];
 auto sim=std::chrono::duration_cast<std::chrono::nanoseconds>(info.simTime).count();
 if(fprintf(syslog(i,kind),"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\n",
 (unsigned long long)info.iterations,(long long)sim,long(syscall(SYS_gettid)),(unsigned long long)dc,(unsigned long long)dw,(unsigned long long)(s.seq-before))<0)abort();
}
'''
    for i,(kind,(suffix,offset,plugin)) in enumerate(SYSTEMS.items()):
        for prefix in ("_ZN",f"_ZThn{offset}_N"):
            sym=prefix+"2gz3sim2v87systems7"+suffix
            src+=f'''
extern "C" void {sym}(void* self,const Info& info,void* ecm){{
 static Callback f=get("{sym}","{PLUG}libgz-sim-{plugin}-system.so");
 call({i},"{kind}",f,self,info,ecm);
}}
'''
    return src
def review(arm,steps,loaded):
    r=summarize(sorted(arm.glob("trace.*.csv")),steps)
    with next(arm.glob("trace.*.csv")).open() as f:w=[{k:int(v) for k,v in x.items()} for x in csv.DictReader(f)]
    rows={}
    for kind in SYSTEMS:
        files=sorted(arm.glob("trace."+kind+".*.tsv"));require(bool(files),"system coverage "+kind)
        data=[]
        for p in files:
            with p.open() as f:data.extend({k:int(v) for k,v in x.items()} for x in csv.DictReader(f,delimiter="\t"))
        data.sort(key=lambda x:x["iteration"])
        require(len(data)==steps and [x["iteration"] for x in data]==list(range(1,steps+1)),"system iteration "+kind)
        require(all(x["sim_ns"]==1000000*x["iteration"] and x["world_calls"]==int(kind=="physics") for x in data),"system/world join "+kind)
        rows[kind]=data
        ss=data[steps//2:]
        r[kind]={"cpu_us":statistics.mean(x["cpu_ns"] for x in ss)/1000,"wall_us":statistics.mean(x["wall_ns"] for x in ss)/1000,"threads":sorted({x["tid"] for x in data}),"cpu_gt_wall_rows":sum(x["cpu_ns"]>x["wall_ns"] for x in ss),"raw_sha256":{p.name:digest(p) for p in files}}
    require(all(p["tid"]==q["tid"] and q["seq"]==p["iteration"] and q["world_cpu_ns"]<=p["cpu_ns"] and q["world_wall_ns"]<=p["wall_ns"] for p,q in zip(rows["physics"],w)),"physics inclusive world nesting")
    r["physics_minus_world_cpu_us"]=statistics.mean(p["cpu_ns"]-q["world_cpu_ns"] for p,q in zip(rows["physics"][steps//2:],w[steps//2:]))/1000
    r["ecm_raw_sha256"]={p.name:digest(p) for p in arm.glob("ecm_*.tsv")}
    try:r["ecm"]=review_ecm(arm,loaded,steps);r["physical"]="PASS_DIAGNOSTIC_ONLY"
    except RuntimeError as e:
        require(loaded and "tray support" in str(e),"new ECM fault "+str(e));r["physical"]="HOLD_DIRECT_SUPPORT";r["first_fault"]=str(e)
    return r
def main():
    ap=argparse.ArgumentParser();ap.add_argument("output",type=pathlib.Path);ap.add_argument("--steps",type=int,default=2000);a=ap.parse_args()
    require(1000<=a.steps<=10000,"steps");out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    values,index=inputs();cpp=out/"probe.cpp";cpp.write_text(source());lib=out/"probe.so"
    subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared","-Wformat=2","-Werror=format","-I"+ROOT+"/include/gz/sim8",str(cpp),"-ldl","-o",str(lib)],check=True)
    r={"scope":"I5_GZ_SYSTEM_BOUNDARY_HEADLESS_NO_BRIDGE_NOT_PRODUCT","source_sha":os.environ["I5_SOURCE_PIN"],"original_run":RUN,"original_archive":ARCHIVE,"indexed_inputs":index,"probe_sha256":digest(lib),"script_sha256":digest(pathlib.Path(__file__)),"system_sha256":{k:digest(pathlib.Path(PLUG+"libgz-sim-"+v+"-system.so")) for k,v in (("physics","physics"),("contact","contact"))},"steps":a.steps,"arms":[],"formal_baab":"HOLD_INCOMPLETE","product_acceptance":False,"owner_acceptance":"HOLD"}
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models";norm={}
    for name,loaded in (("A_empty",False),("B_loaded",True)):
        arm=out/name;arm.mkdir();data,pose=scene(values,loaded,arm);sdf=arm/"scene.sdf";sdf.write_bytes(data)
        root=E.fromstring(data);world=root.find("world")
        for p in world.findall("plugin"):
            if p.get("name")=="smartdish::A04Observer":p.find("output").text="NORMALIZED"
        for m in list(world.findall("model")):
            if m.get("name","").startswith("smartdish_product_dish_"):world.remove(m)
        norm[name]=hashlib.sha256(E.tostring(root)).hexdigest()
        env=os.environ.copy();env["GZ_SIM_RESOURCE_PATH"]=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH","");env.update(GZ_PARTITION=f"i5_server_{os.getpid()}_{name}",LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(arm/"trace"))
        with (arm/"launch.log").open("w") as log:
            p=subprocess.run(["gz","sim","-s","-r","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(sdf)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=65)
        row={"arm":name,"loaded":loaded,"exit_code":p.returncode,"scene_sha256":digest(sdf),"launch_sha256":digest(arm/"launch.log")}
        (arm/"terminal.json").write_text(json.dumps(row,indent=2));require(p.returncode==0,"gazebo exit")
        row.update(review(arm,a.steps,loaded));r["arms"].append(row);(out/"receipt.json").write_text(json.dumps(r,indent=2))
    require(len(set(norm.values()))==1,"scene drift");r["normalized_scene_sha256"]=next(iter(norm.values()))
    (out/"receipt.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
