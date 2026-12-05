#!/usr/bin/env python3
"""I5 isolated group-size and actual LCP implementation attribution; never changes solver."""
import argparse,csv,json,os,pathlib,statistics,subprocess,xml.etree.ElementTree as E,hashlib
from smartdish_mvp_i5_dart_fixture import DART,PLUGIN
from smartdish_mvp_i5_dart_archive_geometry import BASE,PIN,RUN,ARCHIVE,inputs,scene,require,digest
from smartdish_mvp_i5_dart_child import probe,inspect
FIELDS=("groups","constraints","dim_sum","dim_max","group_cpu_ns","group_wall_ns","dantzig_calls","dantzig_fail","dantzig_dim_sum","dantzig_dim_max","dantzig_cpu_ns","dantzig_wall_ns","pgs_calls","pgs_fail","pgs_dim_sum","pgs_dim_max","pgs_cpu_ns","pgs_wall_ns")
def source():
    src=probe(True)
    src=src.replace("unsigned world=0,solver=0,phase=0;","unsigned world=0,solver=0,phase=0,group=0,lcp=0; U extra[18]{};")
    src=src.replace(r"solve_groups_wall_ns\n",r"solve_groups_wall_ns,"+",".join(FIELDS)+r"\n")
    src=src.replace("U raw=now(CLOCK_MONOTONIC_RAW);","for(int i=0;i<18;++i)s.extra[i]=0; U raw=now(CLOCK_MONOTONIC_RAW);")
    fmt="%ld,"+",".join(["%llu"]*17)+r"\n"
    src=src.replace(fmt,"%ld,"+",".join(["%llu"]*(17+len(FIELDS)))+r"\n")
    src=src.replace("(unsigned long long)s.pw[2])<0","(unsigned long long)s.pw[2],"+",".join("(unsigned long long)s.extra["+str(i)+"]" for i in range(len(FIELDS)))+")<0")
    src+=r'''
extern "C" void _ZN4dart10constraint24BoxedLcpConstraintSolver21solveConstrainedGroupERNS0_16ConstrainedGroupE(void* self,void* g){
 using F=void(*)(void*,void*);static F f=orig<F>("_ZN4dart10constraint24BoxedLcpConstraintSolver21solveConstrainedGroupERNS0_16ConstrainedGroupE");
 if(s.world!=1||s.solver!=1||s.phase!=1){f(self,g);return;}
 if(s.group++)abort();
 using Get=size_t(*)(const void*);
 static Get count=orig<Get>("_ZNK4dart10constraint16ConstrainedGroup17getNumConstraintsEv");
 static Get dim=orig<Get>("_ZNK4dart10constraint16ConstrainedGroup17getTotalDimensionEv");
 U n=dim(g);++s.extra[0];s.extra[1]+=count(g);s.extra[2]+=n;if(n>s.extra[3])s.extra[3]=n;
 U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
 f(self,g);s.extra[4]+=now(CLOCK_THREAD_CPUTIME_ID)-c;s.extra[5]+=now(CLOCK_MONOTONIC)-w;
 --s.group;
}
'''
    for name,i in (("21DantzigBoxedLcpSolver",6),("17PgsBoxedLcpSolver",12)):
        sym="_ZN4dart10constraint"+name+"5solveEiPdS2_S2_iS2_S2_Pib"
        src+=f'''
extern "C" bool {sym}(void* self,int n,double* A,double* x,double* b,int nub,double* lo,double* hi,int* fi,bool early){{
 using F=bool(*)(void*,int,double*,double*,double*,int,double*,double*,int*,bool);
 static F f=orig<F>("{sym}");
 if(s.world!=1||s.solver!=1||s.group!=1)return f(self,n,A,x,b,nub,lo,hi,fi,early);
 if(n<0||s.lcp++)abort();
 U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
 bool ok=f(self,n,A,x,b,nub,lo,hi,fi,early);
 s.extra[{i+4}]+=now(CLOCK_THREAD_CPUTIME_ID)-c;s.extra[{i+5}]+=now(CLOCK_MONOTONIC)-w;
 ++s.extra[{i}];s.extra[{i+1}]+=!ok;s.extra[{i+2}]+=n;if(U(n)>s.extra[{i+3}])s.extra[{i+3}]=n;
 --s.lcp;return ok;
}}
'''
    return src
def check(arm,steps,loaded):
    s=inspect(arm,steps,True,loaded)
    p=next(arm.glob("trace.*.csv"))
    with p.open() as f: rows=[{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]
    for r in rows:
        require(r["groups"]>0 and r["constraints"]>0 and r["dim_sum"]>=r["dim_max"]>0,"group coverage")
        require(r["dantzig_calls"]+r["pgs_calls"]>0,"LCP coverage")
        require(r["dantzig_fail"]<=r["dantzig_calls"] and r["pgs_fail"]<=r["pgs_calls"],"solver result")
        for clk in ("cpu","wall"):
            require(r["dantzig_"+clk+"_ns"]+r["pgs_"+clk+"_ns"]<=r["group_"+clk+"_ns"]<=r["solve_groups_"+clk+"_ns"],"LCP nesting")
    ss=rows[steps//2:]
    s["group_lcp_means"]={k:statistics.mean(r[k] for r in ss)/(1000 if k.endswith("_ns") else 1) for k in FIELDS}
    s["group_lcp_means"]["group_minus_lcp_cpu_us"]=statistics.mean(r["group_cpu_ns"]-r["dantzig_cpu_ns"]-r["pgs_cpu_ns"] for r in ss)/1000
    s["group_lcp_means"]["solve_groups_minus_group_cpu_us"]=statistics.mean(r["solve_groups_cpu_ns"]-r["group_cpu_ns"] for r in ss)/1000
    s["group_lcp_totals"]={k:sum(r[k] for r in ss) for k in ("groups","dantzig_calls","dantzig_fail","pgs_calls","pgs_fail")}
    s["dim_max_observed"]=max(r["dim_max"] for r in ss)
    s["dantzig_dim_max_observed"]=max(r["dantzig_dim_max"] for r in ss)
    return s
def main():
    ap=argparse.ArgumentParser();ap.add_argument("output",type=pathlib.Path);ap.add_argument("--steps",type=int,default=2000);a=ap.parse_args()
    require(1000<=a.steps<=10000,"steps");out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    values,index=inputs()
    cpp=out/"probe.cpp";cpp.write_text(source());lib=out/"probe.so"
    subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared","-Wformat=2","-Werror=format",str(cpp),"-ldl","-o",str(lib)],check=True)
    result={"scope":"I5_LCP_GROUP_ARCHIVE_GEOMETRY_HEADLESS_NO_MOTION_NOT_PRODUCT","source_sha":os.environ["I5_SOURCE_PIN"],"original_pin":PIN,"original_run":RUN,"original_archive":ARCHIVE,"indexed_inputs":index,"script_sha256":digest(pathlib.Path(__file__)),"probe_sha256":digest(lib),"dart_sha256":digest(pathlib.Path(DART)),"plugin_sha256":digest(pathlib.Path(PLUGIN)),"steps":a.steps,"arms":[],"product_acceptance":False,"owner_acceptance":"HOLD"}
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    norm={}
    for name,loaded in (("A_empty",False),("B_loaded",True)):
        arm=out/name;arm.mkdir();data,pose=scene(values,loaded,arm);sdf=arm/"scene.sdf";sdf.write_bytes(data)
        root=E.fromstring(data);w=root.find("world")
        for p in w.findall("plugin"):
            if p.get("name")=="smartdish::A04Observer":p.find("output").text="NORMALIZED"
        for m in list(w.findall("model")):
            if m.get("name","").startswith("smartdish_product_dish_"):w.remove(m)
        norm[name]=hashlib.sha256(E.tostring(root)).hexdigest()
        env=os.environ.copy();env["GZ_SIM_RESOURCE_PATH"]=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH","");env.update(GZ_PARTITION=f"i5_lcp_{os.getpid()}_{name}",LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(arm/"trace"))
        with (arm/"launch.log").open("w") as log:
            p=subprocess.run(["gz","sim","-s","-r","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(sdf)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=65)
        r={"arm":name,"loaded":loaded,"exit_code":p.returncode,"scene_sha256":digest(sdf),"launch_sha256":digest(arm/"launch.log")}
        (arm/"terminal.json").write_text(json.dumps(r,indent=2));require(p.returncode==0,"gazebo exit")
        r.update(check(arm,a.steps,loaded));result["arms"].append(r);(out/"receipt.json").write_text(json.dumps(result,indent=2))
    require(len(set(norm.values()))==1,"scene drift")
    result["normalized_scene_sha256"]=next(iter(norm.values()))
    result["formal_baab"]="HOLD_INCOMPLETE"
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":main()
