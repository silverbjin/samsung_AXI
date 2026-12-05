#!/usr/bin/env python3
"""I5 full Owner server-only probe; no new motion authority."""
import hashlib,json,os,pathlib,subprocess
from smartdish_mvp_i5_gui_stationary import probe
from smartdish_mvp_i5_gz_system_boundary import ROOT
from smartdish_mvp_i5_dart_fixture import DART,PLUGIN
PURPOSE="I5_FULL_OWNER_ACTUAL_SERVER_PHASE_ATTRIBUTION"
PRIOR_SOURCE="5bdaa70b2b133dc02ea644912f817b33e6c02169"
PRIOR_ARCHIVE="aef4d6eac912e1fa5083b6b97a317ae5d633c7e0111224fe99f08de3b2fb0746"
PRIOR_REVIEW="f78816af7891f7864cf993fac935a363dfec3f180a2348238bbcddd9d6ddf2ee"
GUI_REVIEW="5c3d413bf4eac88b1b815d0b1fa602807124f3c68884f946cff5fc86965f1ecf"
SPEC=dict(purpose=PURPOSE,prior_archive_sha256=PRIOR_ARCHIVE,prior_review_sha256=PRIOR_REVIEW,gui_review_sha256=GUI_REVIEW,sched_stride=100,server_only=True,physical_hold_preserved=True,localization_startup="EXPLICIT_MANAGER_ONCE",startup_red_review_sha256="2271e67ed1376f08d1a1404f9a2a45ea04a71e623893aac42e9cf5d15ac3ea5c")
ENV=("SMARTDISH_I5_SERVER_PROBE_SO","SMARTDISH_I5_SERVER_PROBE_TRACE","SMARTDISH_I5_SERVER_PROBE_DART")
def need(ok,code):
    if not ok:raise ValueError("I5_FULL_OWNER_"+code)
def sha(p):
    with pathlib.Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def check_probe_release(spec,ledger,row,parent,run):
    need(spec==SPEC,"SPEC")
    p=ledger["integrated_profile"];i=p["i5"];prior=p["i3_preparation"]["integrated_route_wiring"]["terminal_join"]
    need(p["native_ingress"]=="LIVE_ROUTE_DIAGNOSTIC_PASS" and prior["source_sha"]==PRIOR_SOURCE and prior["proof"]["archive_sha256"]==PRIOR_ARCHIVE and prior["proof"]["independent_review_sha256"]==PRIOR_REVIEW and prior["proof"]["result"]=="PASS","PRIOR_ROUTE")
    need(i["gui_rx_stationary"]["review_sha256"]==GUI_REVIEW and i["gui_rx_stationary"]["full_owner_runtime"] is False and i["next_detail"]=="FULL_OWNER_ACTUAL_PHASE_SERVER_PROBE_AND_SCHEDULER_ADMISSION","GUI_REVIEW")
    red=i["full_owner_startup_red"]
    need(red["review_sha256"]==SPEC["startup_red_review_sha256"] and red["status"]=="CLOSED_STARTUP_RED_NO_GOAL_ARCHIVE_VERIFIED" and red["goals"]==0 and red["missing"]==["amcl","map","tf"] and red["product_acceptance"] is False,"STARTUP_RED")
    c=ledger["next"]["claim"]
    need(c["purpose"]==PURPOSE and c["tested_source_sha"]==parent and c["run_id"]==run and c["probe_scope"]==spec and c["product_acceptance"] is False and c["component_run"]==row["component_run"] and c["component_receipt_sha256"]==row["component_receipt_sha256"],"CLAIM")
    need(ledger["goal_pass"] is False and ledger["owner_acceptance"]=="HOLD" and ledger["product_acceptance"] is False,"HOLD")
def source():
    s=probe()
    snippet=r'''
static void sched_sample(const Info& info){
 if(info.iterations%100)return;
 U raw=now(CLOCK_MONOTONIC_RAW),cpu=now(CLOCK_THREAD_CPUTIME_ID);
 unsigned long long run=0,wait=0,slices=0;
 FILE* p=fopen("/proc/thread-self/schedstat","r");
 int n=p?fscanf(p,"%llu %llu %llu",&run,&wait,&slices):0;if(p)fclose(p);
 static thread_local FILE* q=nullptr;
 if(!q){
  char path[4096];const char* base=getenv("I5_TRACE");if(!base)abort();
  int npath=snprintf(path,sizeof(path),"%s.sched.%ld.%ld.tsv",base,long(getpid()),long(syscall(SYS_gettid)));
  if(npath<0||npath>=int(sizeof(path)))abort();q=fopen(path,"wx");if(!q)abort();
  fputs("iteration\tsim_ns\ttid\traw_ns\tcpu_ns\truntime_ns\twait_ns\ttimeslices\tread_ok\tread_cpu_ns\tread_raw_ns\n",q);
 }
 U dc=now(CLOCK_THREAD_CPUTIME_ID)-cpu,dr=now(CLOCK_MONOTONIC_RAW)-raw;
 auto sim=std::chrono::duration_cast<std::chrono::nanoseconds>(info.simTime).count();
 if(fprintf(q,"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu\t%llu\t%d\t%llu\t%llu\n",(unsigned long long)info.iterations,(long long)sim,long(syscall(SYS_gettid)),(unsigned long long)raw,(unsigned long long)cpu,run,wait,slices,n==3,(unsigned long long)dc,(unsigned long long)dr)<0)abort();
 fflush(q);
}
'''
    target="static void call(unsigned i,"
    need(s.count(target)==1,"SOURCE")
    s=s.replace(target,snippet+target)
    s=s.replace(" U raw_entry=now(CLOCK_MONOTONIC_RAW),before=s.seq,"," if(i==0)sched_sample(info);\n U raw_entry=now(CLOCK_MONOTONIC_RAW),before=s.seq,")
    need("if(i==0)sched_sample(info);" in s,"INSERT")
    s=s.replace(r"raw_elapsed_ns\n",r"raw_elapsed_ns\tworld_seq\n")
    s=s.replace(r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\n",r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\n")
    s=s.replace("(unsigned long long)(now(CLOCK_MONOTONIC_RAW)-raw_entry))<0","(unsigned long long)(now(CLOCK_MONOTONIC_RAW)-raw_entry),(unsigned long long)s.seq)<0")
    s=s.replace("if(fprintf(syslog(i,kind),","FILE* q=syslog(i,kind);\n if(fprintf(q,")
    s=s.replace("(unsigned long long)s.seq)<0)abort();","(unsigned long long)s.seq)<0)abort();\n if(info.iterations%1000==0)fflush(q);")
    s=s.replace("if(fprintf(output(),","FILE* q=output();\n if(fprintf(q,")
    s=s.replace("(unsigned long long)s.w)<0)abort();","(unsigned long long)s.w)<0)abort();\n if(s.seq%1000==0)fflush(q);")
    return s
def compile_probe(out):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False)
    cpp=out/"probe.cpp";cpp.write_text(source());lib=out/"probe.so"
    subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared","-Wformat=2","-Werror=format","-I"+ROOT+"/include/gz/sim8",str(cpp),"-ldl","-o",str(lib)],check=True,timeout=60)
    return lib
def prepare_launch(out,route,env):
    need(route.get("i5_server_probe")==SPEC and route["motion_authorization"]=="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY" and route["product_acceptance"] is False,"ROUTE")
    need(env.get("SMARTDISH_E_MODEL_MODE")=="off" and env.get("SMARTDISH_MVP_I3_LIVE_ROUTE")=="1" and env.get("SMARTDISH_E_SOURCE_SHA")==route["source_sha"] and env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")==route["run_id"],"ENV")
    need(not env.get("LD_PRELOAD") and not any(k in env for k in ENV),"ENV_CONFLICT")
    path=pathlib.Path(out).resolve()/"i5_server_probe"
    lib=compile_probe(path)
    e=dict(env);e.update(zip(ENV,(str(lib),str(path/"trace"),DART)))
    receipt=dict(scope=PURPOSE,source_sha=route["source_sha"],run_id=route["run_id"],claim_id=route["claim_id"],spec=SPEC,probe_sha256=sha(lib),cpp_sha256=sha(path/"probe.cpp"),dart_sha256=sha(DART),physics_plugin_sha256=sha(PLUGIN),motion_authorization="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY",product_acceptance=False)
    (path/"probe_manifest.json").write_text(json.dumps(receipt,indent=2)+"\n")
    return e,receipt
