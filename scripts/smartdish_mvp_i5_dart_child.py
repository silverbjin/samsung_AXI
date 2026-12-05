#!/usr/bin/env python3
"""I5 child-phase CPU diagnostic, no mission, no product setting changes."""
import argparse,csv,hashlib,json,os,pathlib,statistics,subprocess,xml.etree.ElementTree as E
from smartdish_mvp_i5_dart_fixture import CPP,DART,PLUGIN,summarize
from smartdish_mvp_i5_dart_archive_geometry import BASE,PIN,RUN,ARCHIVE,inputs,scene,review_ecm,require,digest
PHASES=("update","build","solve_groups")
SYMBOLS=("17updateConstraints","22buildConstrainedGroups","22solveConstrainedGroups")
def probe(child):
    src=CPP.replace("unsigned world=0,solver=0;","unsigned world=0,solver=0,phase=0; U pc[3]{},pw[3]{},pn[3]{};")
    src=src.replace(r'solver_wall_ns\n',r'solver_wall_ns,raw_start_ns,update_calls,update_cpu_ns,update_wall_ns,build_calls,build_cpu_ns,build_wall_ns,solve_groups_calls,solve_groups_cpu_ns,solve_groups_wall_ns\n')
    src=src.replace("s.n=s.c=s.w=0;U w=","s.n=s.c=s.w=0; for(int i=0;i<3;++i)s.pc[i]=s.pw[i]=s.pn[i]=0; U raw=now(CLOCK_MONOTONIC_RAW); U w=")
    src=src.replace('%llu,%llu\\n",tid','%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\\n",tid') if False else src
    fmt="%ld,"+",".join(["%llu"]*7)+r"\n"
    src=src.replace(fmt,"%ld,"+",".join(["%llu"]*17)+r"\n")
    src=src.replace("(unsigned long long)s.w)<0","(unsigned long long)s.w,(unsigned long long)raw,"+",".join("(unsigned long long)s."+x+"["+str(i)+"]" for i in range(3) for x in ("pn","pc","pw"))+")<0")
    if child:
        for i,suffix in enumerate(SYMBOLS):
            sym="_ZN4dart10constraint16ConstraintSolver"+suffix+"Ev"
            src+=f'''
extern "C" void {sym}(void* self){{
 using F=void(*)(void*);static F f=orig<F>("{sym}");
 if(s.world!=1||s.solver!=1){{f(self);return;}}
 if(s.phase++)abort();
 U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
 f(self);s.pc[{i}]+=now(CLOCK_THREAD_CPUTIME_ID)-c;s.pw[{i}]+=now(CLOCK_MONOTONIC)-w;++s.pn[{i}];--s.phase;
}}
'''
    return src
def inspect(arm,steps,child,loaded):
    paths=sorted(arm.glob("trace.*.csv"))
    require(len(paths)==1,"one trace process")
    s=summarize(paths,steps)
    with paths[0].open() as f: rows=[{k:int(v) for k,v in x.items()} for x in csv.DictReader(f)]
    for r in rows:
        require(all(r[p+"_calls"]==int(child) for p in PHASES),"child call coverage")
        require(sum(r[p+"_cpu_ns"] for p in PHASES)<=r["solver_cpu_ns"],"nested child CPU")
        require(sum(r[p+"_wall_ns"] for p in PHASES)<=r["solver_wall_ns"],"nested child wall")
    require(all(b["raw_start_ns"]>a["raw_start_ns"] for a,b in zip(rows,rows[1:])),"raw monotonic")
    ss=rows[steps//2:]
    keys=["world_cpu_ns","world_wall_ns","solver_cpu_ns","solver_wall_ns"]+[p+"_"+t+"_ns" for p in PHASES for t in ("cpu","wall")]
    s["mean_us"]={k:statistics.mean(r[k] for r in ss)/1000 for k in keys}
    s["mean_us"]["solver_residual_cpu_ns"]=statistics.mean(r["solver_cpu_ns"]-sum(r[p+"_cpu_ns"] for p in PHASES) for r in ss)/1000
    s["raw_step_interval_us"]=(ss[-1]["raw_start_ns"]-ss[0]["raw_start_ns"])/(len(ss)-1)/1000
    s["mono_step_interval_us"]=(ss[-1]["start_mono_ns"]-ss[0]["start_mono_ns"])/(len(ss)-1)/1000
    s["cpu_gt_wall_rows"]=sum(r["world_cpu_ns"]>r["world_wall_ns"] for r in ss)
    s["ecm_raw_sha256"]={p.name:digest(p) for p in arm.glob("ecm_*.tsv")}
    try:s["ecm"]=review_ecm(arm,loaded,steps);s["physical"]="PASS_DIAGNOSTIC_ONLY"
    except RuntimeError as exc:
        # Only the already-known missing direct support witness may remain a scoped HOLD.
        require(loaded and "tray support" in str(exc),"new ECM fault: "+str(exc))
        s["physical"]="HOLD_DIRECT_SUPPORT";s["first_fault"]=str(exc)
    return s
def main():
    ap=argparse.ArgumentParser();ap.add_argument("output",type=pathlib.Path);ap.add_argument("--steps",type=int,default=2000);a=ap.parse_args()
    require(1000<=a.steps<=10000,"steps")
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    values,index=inputs()
    result={"scope":"I5_CHILD_PHASE_ARCHIVE_GEOMETRY_HEADLESS_NO_MOTION_NOT_PRODUCT","source_sha":os.environ["I5_SOURCE_PIN"],"original_pin":PIN,"original_run":RUN,"original_archive":ARCHIVE,"indexed_inputs":index,"script_sha256":digest(pathlib.Path(__file__)),"dart_sha256":digest(pathlib.Path(DART)),"plugin_sha256":digest(pathlib.Path(PLUGIN)),"steps":a.steps,"arms":[],"product_acceptance":False,"owner_acceptance":"HOLD"}
    libs={}
    for mode in ("parent","child"):
        cpp=out/(mode+".cpp");cpp.write_text(probe(mode=="child"));lib=out/(mode+".so")
        subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared","-Wall","-Wformat=2","-Werror=format",str(cpp),"-ldl","-o",str(lib)],check=True)
        libs[mode]=lib
    result["probe_sha256"]={k:digest(v) for k,v in libs.items()}
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    result["resource_hashes"]={str(p.relative_to(models)):digest(p) for p in sorted((models/"turtlebot3_common/meshes").rglob("*.stl"))}
    normalized={}
    # AB/BA interleave controls for incremental instrumentation, not formal product BAAB.
    for name,loaded,mode in [("B_parent",True,"parent"),("A_child",False,"child"),("A_parent",False,"parent"),("B_child",True,"child")]:
        arm=out/name;arm.mkdir();data,pose=scene(values,loaded,arm);sdf=arm/"scene.sdf";sdf.write_bytes(data)
        root=E.fromstring(data);w=root.find("world")
        for p in w.findall("plugin"):
            if p.get("name")=="smartdish::A04Observer":p.find("output").text="NORMALIZED"
        for m in list(w.findall("model")):
            if m.get("name","").startswith("smartdish_product_dish_"):w.remove(m)
        normalized[name]=hashlib.sha256(E.tostring(root)).hexdigest()
        env=os.environ.copy();env["GZ_SIM_RESOURCE_PATH"]=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH","");env.update(GZ_PARTITION=f"i5_child_{os.getpid()}_{name}",LD_PRELOAD=str(libs[mode]),I5_DART=DART,I5_TRACE=str(arm/"trace"))
        with (arm/"launch.log").open("w") as log:
            p=subprocess.run(["gz","sim","-s","-r","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(sdf)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=65)
        r={"arm":name,"loaded":loaded,"mode":mode,"exit_code":p.returncode,"scene_sha256":digest(sdf),"launch_sha256":digest(arm/"launch.log")}
        (arm/"terminal.json").write_text(json.dumps(r,indent=2))
        require(p.returncode==0,"gazebo exit")
        r.update(inspect(arm,a.steps,mode=="child",loaded))
        result["arms"].append(r);(out/"receipt.json").write_text(json.dumps(result,indent=2))
    require(len(set(normalized.values()))==1,"scene drift")
    result["normalized_scene_sha256"]=next(iter(normalized.values()))
    d={x["arm"]:x for x in result["arms"]}
    result["incremental_probe_interval_pct"]={k:(d[k+"_child"]["raw_step_interval_us"]/d[k+"_parent"]["raw_step_interval_us"]-1)*100 for k in ("A","B")}
    result["child_delta_us"]={p:d["B_child"]["mean_us"][p]-d["A_child"]["mean_us"][p] for p in d["B_child"]["mean_us"]}
    result["formal_baab"]="HOLD_INCOMPLETE"
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":main()
