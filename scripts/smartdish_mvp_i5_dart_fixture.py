#!/usr/bin/env python3
"""Isolated actual Gazebo DART ABI qualification; not product acceptance."""
import argparse,csv,hashlib,json,os,pathlib,statistics,subprocess,time
CPP=r'''
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <ctime>
#include <dlfcn.h>
#include <unistd.h>
#include <sys/syscall.h>
using U=uint64_t;
static U now(clockid_t i){timespec t{};if(clock_gettime(i,&t))abort();return U(t.tv_sec)*1000000000ULL+t.tv_nsec;}
template<class F> F orig(const char* n){void* p=dlsym(RTLD_NEXT,n);if(!p){const char* path=getenv("I5_DART");void* h=path?dlopen(path,RTLD_LAZY|RTLD_NOLOAD):nullptr;if(h)p=dlsym(h,n);}if(!p){fprintf(stderr,"I5 unresolved %s\n",n);abort();}return reinterpret_cast<F>(p);}
struct State{U seq=0,n=0,c=0,w=0;unsigned world=0,solver=0;};
static thread_local State s;
static FILE* output(){static FILE* f=[](){const char* b=getenv("I5_TRACE");if(!b)abort();char path[4096];int n=snprintf(path,sizeof(path),"%s.%ld.csv",b,long(getpid()));if(n<0||n>=int(sizeof(path)))abort();FILE* q=fopen(path,"wx");if(!q||setvbuf(q,nullptr,_IOFBF,262144))abort();fputs("tid,seq,start_mono_ns,world_cpu_ns,world_wall_ns,solver_calls,solver_cpu_ns,solver_wall_ns\n",q);return q;}();return f;}
extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv(void* self){
 using F=void(*)(void*);static F f=orig<F>("_ZN4dart10constraint16ConstraintSolver5solveEv");
 if(s.world!=1){f(self);return;}bool measure=s.solver++==0;
 if(measure){U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);f(self);s.c+=now(CLOCK_THREAD_CPUTIME_ID)-c;s.w+=now(CLOCK_MONOTONIC)-w;++s.n;}else f(self);--s.solver;
}
extern "C" void _ZN4dart10simulation5World4stepEb(void* self,bool reset){
 using F=void(*)(void*,bool);static F f=orig<F>("_ZN4dart10simulation5World4stepEb");
 if(s.world++)abort();s.n=s.c=s.w=0;U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
 f(self,reset);U dc=now(CLOCK_THREAD_CPUTIME_ID)-c,dw=now(CLOCK_MONOTONIC)-w;--s.world;
 static thread_local long tid=syscall(SYS_gettid);
 if(fprintf(output(),"%ld,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",tid,(unsigned long long)++s.seq,(unsigned long long)w,(unsigned long long)dc,(unsigned long long)dw,(unsigned long long)s.n,(unsigned long long)s.c,(unsigned long long)s.w)<0)abort();
}
'''
DART="/opt/ros/jazzy/opt/gz_dartsim_vendor/lib/libdart.so.6.13.2"
PLUGIN="/opt/ros/jazzy/opt/gz_physics_vendor/lib/gz-physics-7/engine-plugins/libgz-physics7-dartsim-plugin.so.7.9.0"
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def model(name,x,z,static,size):
 return f'<model name="{name}"><static>{str(static).lower()}</static><pose>{x} 0 {z} 0 0 0</pose><link name="link"><inertial><mass>0.1</mass><inertia><ixx>0.001</ixx><iyy>0.001</iyy><izz>0.001</izz></inertia></inertial><collision name="c"><geometry><box><size>{size}</size></box></geometry></collision></link></model>'
def sdf(loaded):
 m=model("tray",0,0.5,True,"1 1 0.04")
 if loaded:m+="".join(model(f"box{i}",x,0.55,False,"0.15 0.15 0.05") for i,x in enumerate((-0.25,0,0.25)))
 return '<sdf version="1.9"><world name="i5_fixture"><physics name="p" type="dart"><max_step_size>0.001</max_step_size><real_time_factor>0</real_time_factor></physics><plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>'+m+'</world></sdf>'
def summarize(paths,steps):
 rows=[]
 for p in paths:
  with p.open() as f:rows.extend({k:int(v) for k,v in r.items()} for r in csv.DictReader(f))
 if len(rows)!=steps or len({r["tid"] for r in rows})!=1 or [r["seq"] for r in rows]!=list(range(1,steps+1)):raise ValueError(("trace count or identity",len(rows),steps))
 if not all(r["solver_calls"]==1 and 0<=r["solver_cpu_ns"]<=r["world_cpu_ns"] and 0<=r["solver_wall_ns"]<=r["world_wall_ns"] for r in rows):raise ValueError("nested solver coverage")
 if not all(b["start_mono_ns"]>a["start_mono_ns"] for a,b in zip(rows,rows[1:])):raise ValueError("time order")
 settled=rows[steps//2:]
 return {"rows":len(rows),"settled_rows":len(settled),"trace_sha256":{p.name:sha(p) for p in paths},"mean_ms":{k:statistics.mean(r[k] for r in settled)/1e6 for k in ("world_cpu_ns","world_wall_ns","solver_cpu_ns","solver_wall_ns")},"world_minus_solver_cpu_ms":statistics.mean(r["world_cpu_ns"]-r["solver_cpu_ns"] for r in settled)/1e6}
def main():
 ap=argparse.ArgumentParser();ap.add_argument("output",type=pathlib.Path);ap.add_argument("--steps",type=int,default=2000);a=ap.parse_args()
 if not 1000<=a.steps<=10000:raise ValueError("steps")
 out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
 cpp=out/"probe.cpp";cpp.write_text(CPP);lib=out/"probe.so"
 subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared",str(cpp),"-ldl","-o",str(lib)],check=True)
 result={"scope":"SYNTHETIC_HEADLESS_DART_ABI_ONLY_NOT_PRODUCT","script_sha256":sha(__file__),"probe_sha256":sha(lib),"dart_sha256":sha(DART),"plugin_sha256":sha(PLUGIN),"steps":a.steps,"arms":[]}
 for arm,loaded,probe in [("empty_control",False,False),("empty_probe",False,True),("loaded_probe",True,True),("loaded_control",True,False)]:
  scene=out/(arm+".sdf");scene.write_text(sdf(loaded));env=os.environ.copy();env["GZ_PARTITION"]="i5_fixture_"+str(os.getpid())+"_"+arm;env.pop("LD_PRELOAD",None)
  if probe:env.update(LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(out/arm))
  t=time.monotonic()
  with (out/(arm+".log")).open("w") as log:p=subprocess.run(["gz","sim","-s","-r","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(scene)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=35)
  r={"arm":arm,"exit_code":p.returncode,"process_wall_s":time.monotonic()-t,"scene_sha256":sha(scene),"log_sha256":sha(out/(arm+".log"))}
  if p.returncode:raise RuntimeError(r)
  if probe:r.update(summarize(sorted(out.glob(arm+".*.csv")),a.steps))
  result["arms"].append(r);(out/"receipt.json").write_text(json.dumps(result,indent=2))
 print(json.dumps(result))
if __name__=="__main__":main()
