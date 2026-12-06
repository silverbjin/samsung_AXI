#!/usr/bin/env python3
"""R04 bounded stationary solver-order screen. No product motion or release."""
import argparse,csv,fcntl,hashlib,json,os,pathlib,subprocess,sys,xml.etree.ElementTree as E
from smartdish_mvp_i5_collision_candidate import source,scene_with_detector,summarize_arm,DROOT
from smartdish_mvp_i5_dart_archive_geometry import BASE,ARCHIVE,inputs,require,digest
from smartdish_mvp_i5_dart_fixture import DART,PLUGIN
SCOPE="R04_ISOLATED_PGS_PRIMARY_DANTZIG_FALLBACK_NO_PRODUCT_AUTHORITY"
PRIOR="29cef35f1414491ebd6d16d2085568caaf9b3817869bf4c2f39af06efdc1a86c"
def probe():
    s=source()
    inc=r'''
#include <dart/constraint/BoxedLcpConstraintSolver.hpp>
#include <dart/constraint/DantzigBoxedLcpSolver.hpp>
#include <dart/constraint/PgsBoxedLcpSolver.hpp>
#include <memory>
static void swap_primary(void* self){
 static void* owner=nullptr;
 if(owner){if(owner!=self)abort();return;}
 auto* base=static_cast<dart::constraint::ConstraintSolver*>(self);
 auto* solver=dynamic_cast<dart::constraint::BoxedLcpConstraintSolver*>(base);
 if(!solver)abort();
 auto primary=solver->getBoxedLcpSolver();auto fallback=solver->getSecondaryBoxedLcpSolver();
 auto d=std::dynamic_pointer_cast<const dart::constraint::DantzigBoxedLcpSolver>(primary);
 auto p=std::dynamic_pointer_cast<const dart::constraint::PgsBoxedLcpSolver>(fallback);
 if(!d||!p||base->getCollisionDetector()->getType()!="bullet"||base->getCollisionOption().maxNumContacts!=10000)abort();
 const auto& opt=p->getOption();
 fprintf(stderr,"R04_ORIGINAL primary=%s secondary=%s iterations=%d delta=%.12g relative=%.12g random=%d\n",primary->getType().c_str(),fallback->getType().c_str(),opt.mMaxIteration,opt.mDeltaXThreshold,opt.mRelativeDeltaXTolerance,int(opt.mRandomizeConstraintOrder));
 solver->setBoxedLcpSolver(std::const_pointer_cast<dart::constraint::BoxedLcpSolver>(fallback));
 solver->setSecondaryBoxedLcpSolver(std::const_pointer_cast<dart::constraint::BoxedLcpSolver>(primary));
 if(solver->getBoxedLcpSolver()!=fallback||solver->getSecondaryBoxedLcpSolver()!=primary)abort();
 fprintf(stderr,"R04_EFFECTIVE primary=%s secondary=%s\n",solver->getBoxedLcpSolver()->getType().c_str(),solver->getSecondaryBoxedLcpSolver()->getType().c_str());
 owner=self;
}
'''
    anchor='extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv(void* self)'
    require(s.count(anchor)==1,"source anchor")
    s=s.replace(anchor,inc+anchor)
    a="if(measure){U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);"
    require(s.count(a)==1,"measurement anchor")
    s=s.replace(a,"if(measure){swap_primary(self);U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);")
    return s
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=pathlib.Path);ap.add_argument("--pin",required=True);a=ap.parse_args()
    repo=pathlib.Path(__file__).resolve().parents[1]
    def git(*v):return subprocess.check_output(["git","-C",str(repo),*v],text=True,timeout=10).strip()
    require(git("rev-parse","HEAD")==a.pin and not git("status","--porcelain","--untracked-files=no"),"pin")
    require(os.getuid()!=0 and os.environ.get("WSL_DISTRO_NAME") and not os.environ.get("SMARTDISH_E_OWNER_CONSENT"),"scope")
    lock=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
    x,y=lock.stat(),os.fstat(9);require((x.st_dev,x.st_ino)==(y.st_dev,y.st_ino),"lock");fcntl.flock(9,fcntl.LOCK_EX|fcntl.LOCK_NB)
    prior=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence/i5-collision-screen-ZACLC5/result"
    require(digest(prior/"independent_review.json")==PRIOR,"prior review hash")
    old=json.loads((prior/"independent_review.json").read_text())
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);arm=out/"pgs_primary";arm.mkdir()
    values,index=inputs();data,_=scene_with_detector(values,arm,"bullet");f=arm/"scene.sdf";f.write_bytes(data)
    def norm(p):
        root=E.parse(p).getroot()
        for v in root.findall("./world/plugin"):
            if v.get("name")=="smartdish::A04Observer":v.find("output").text="NORMALIZED"
        return hashlib.sha256(E.tostring(root)).hexdigest()
    require(norm(f)==norm(prior/"bullet/scene.sdf"),"geometry/profile drift")
    cpp=out/"probe.cpp";cpp.write_text(probe());lib=out/"probe.so"
    subprocess.run(["g++","-std=c++17","-O2","-DNDEBUG","-fPIC","-shared","-Wformat=2","-Werror=format","-I"+DROOT+"/include","-I/usr/include/eigen3",str(cpp),"-L"+DROOT+"/lib","-Wl,-rpath,"+DROOT+"/lib","-ldart","-ldl","-o",str(lib)],check=True,timeout=90)
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models"
    env=dict(os.environ,GZ_PARTITION="r04_pgs_screen_"+str(os.getpid()),LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(arm/"trace"),GZ_SIM_RESOURCE_PATH=str(models)+":"+os.environ.get("GZ_SIM_RESOURCE_PATH",""))
    with (arm/"launch.log").open("x") as log:
        p=subprocess.run(["gz","sim","-s","-r","--iterations","3000","--physics-engine","gz-physics-dartsim-plugin",str(f)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=75)
    result=dict(scope=SCOPE,source_sha=a.pin,original_archive=ARCHIVE,prior_review_sha256=PRIOR,normalized_scene_sha256=norm(f),indexed_inputs=index,probe_sha256=digest(lib),probe_cpp_sha256=digest(cpp),dart_sha256=digest(pathlib.Path(DART)),physics_sha256=digest(pathlib.Path(PLUGIN)),exit_code=p.returncode,log_sha256=digest(arm/"launch.log"),steps=3000,motion_authorized=False,product_acceptance=False,owner_acceptance="HOLD")
    log=(arm/"launch.log").read_text(errors="replace")
    result["solver_witness"]=[l for l in log.splitlines() if "R04_" in l]
    try:
        require(p.returncode==0,"gazebo exit")
        require(len(result["solver_witness"])==2 and "R04_EFFECTIVE" in result["solver_witness"][1],"solver witness")
        result["candidate"]=summarize_arm(arm,3000,"bullet")
        require(result["candidate"]["max_contacts"]==10000,"cap changed")
        result["status"]="SCREEN_REVIEW_REQUIRED"
    except Exception as e:result.update(status="HOLD_INCOMPLETE_OR_UNSAFE",error=str(e))
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result),flush=True)
if __name__=="__main__":main()
