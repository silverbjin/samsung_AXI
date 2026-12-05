#!/usr/bin/env python3
"""I5 actual Contact Publish/serialization boundary with isolated ROS bridge A/B.
Original archived physics and contact sensors; no product mission or motion."""
import argparse,csv,hashlib,json,os,pathlib,signal,statistics,subprocess,sys,time,xml.etree.ElementTree as E
from smartdish_mvp_i5_dart_archive_geometry import BASE,RUN,ARCHIVE,inputs,scene,require,digest
from smartdish_mvp_i5_gz_system_boundary import source as system_source,review as system_review,ROOT,PLUG
from smartdish_mvp_i5_dart_fixture import DART
TOPICS=["/smartdish/a04/contact/c000","/smartdish/a04/contact/c025"]
TRANSPORT="/opt/ros/jazzy/opt/gz_transport_vendor/lib/libgz-transport13.so"
FIELDS=("sensor_calls","sensor_cpu_ns","sensor_raw_ns","pub_calls","pub_fail","pub_cpu_ns","pub_raw_ns","ser_calls","ser_fail","ser_cpu_ns","ser_raw_ns")
def probe():
    src=system_source()
    src=src.replace("static thread_local unsigned nesting[3]{};", "static thread_local unsigned nesting[3]{},publishing=0,sensor=0,serializing=0; static thread_local U cc[11]{};")
    src=src.replace("if(info.paused||info.dt<=decltype(info.dt)::zero())","if(info.paused||info.dt<=decltype(info.dt)::zero())")
    src=src.replace("U before=s.seq,w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);","if(i==2)for(auto &v:cc)v=0; U raw=now(CLOCK_MONOTONIC_RAW),before=s.seq,w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);")
    src=src.replace("U dc=now(CLOCK_THREAD_CPUTIME_ID)-c,dw=now(CLOCK_MONOTONIC)-w;\n --nesting[i];","U dc=now(CLOCK_THREAD_CPUTIME_ID)-c,dw=now(CLOCK_MONOTONIC)-w; U dr=now(CLOCK_MONOTONIC_RAW)-raw;\n --nesting[i];")
    src=src.replace(r"world_calls\n",r"world_calls,raw_ns,"+",".join(FIELDS)+r"\n")
    # system trace is TSV, not CSV
    src=src.replace(r"world_calls,raw_ns,"+",".join(FIELDS)+r"\n",r"world_calls\traw_ns\t"+r"\t".join(FIELDS)+r"\n")
    src=src.replace(r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\n",r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu"+r"\t%llu"*11+r"\n")
    src=src.replace("(unsigned long long)(s.seq-before))<0","(unsigned long long)(s.seq-before),(unsigned long long)dr,"+",".join(f"(unsigned long long)(i==2?cc[{i}]:0)" for i in range(11))+")<0")
    src+=r'''
template<class F> static F findfn(const char* sym,const char* path=nullptr){
 void* p=dlsym(RTLD_NEXT,sym);
 if(!p&&path){void* h=dlopen(path,RTLD_LAZY|RTLD_NOLOAD);if(h)p=dlsym(h,sym);}
 if(!p){fprintf(stderr,"unresolved %s\n",sym);abort();}
 return reinterpret_cast<F>(p);
}
extern "C" void _ZN13ContactSensor7PublishEv(void* self){
 using F=void(*)(void*); static F f=findfn<F>("_ZN13ContactSensor7PublishEv","/opt/ros/jazzy/opt/gz_sim_vendor/lib/gz-sim-8/plugins/libgz-sim-contact-system.so");
 if(!nesting[2]){f(self);return;} if(sensor++)abort();
 U w=now(CLOCK_MONOTONIC_RAW),c=now(CLOCK_THREAD_CPUTIME_ID);
 f(self);cc[1]+=now(CLOCK_THREAD_CPUTIME_ID)-c;cc[2]+=now(CLOCK_MONOTONIC_RAW)-w;++cc[0];--sensor;
}
extern "C" bool _ZN2gz9transport3v134Node9Publisher7PublishERKN6google8protobuf7MessageE(void* self,const void* msg){
 using F=bool(*)(void*,const void*); static F f=findfn<F>("_ZN2gz9transport3v134Node9Publisher7PublishERKN6google8protobuf7MessageE","/opt/ros/jazzy/opt/gz_transport_vendor/lib/libgz-transport13.so");
 if(!sensor)return f(self,msg);if(publishing++)abort();
 U w=now(CLOCK_MONOTONIC_RAW),c=now(CLOCK_THREAD_CPUTIME_ID);
 bool ok=f(self,msg);cc[5]+=now(CLOCK_THREAD_CPUTIME_ID)-c;cc[6]+=now(CLOCK_MONOTONIC_RAW)-w;++cc[3];cc[4]+=!ok;--publishing;return ok;
}
extern "C" bool _ZNK6google8protobuf11MessageLite16SerializeToArrayEPvi(const void* self,void* data,int n){
 using F=bool(*)(const void*,void*,int);static F f=findfn<F>("_ZNK6google8protobuf11MessageLite16SerializeToArrayEPvi");
 if(!publishing||serializing)return f(self,data,n);++serializing;
 U w=now(CLOCK_MONOTONIC_RAW),c=now(CLOCK_THREAD_CPUTIME_ID);
 bool ok=f(self,data,n);cc[9]+=now(CLOCK_THREAD_CPUTIME_ID)-c;cc[10]+=now(CLOCK_MONOTONIC_RAW)-w;++cc[7];cc[8]+=!ok;--serializing;return ok;
}
extern "C" bool _ZNK6google8protobuf11MessageLite17SerializeToStringEPNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE(const void* self,void* data){
 using F=bool(*)(const void*,void*);static F f=findfn<F>("_ZNK6google8protobuf11MessageLite17SerializeToStringEPNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE");
 if(!publishing||serializing)return f(self,data);++serializing;
 U w=now(CLOCK_MONOTONIC_RAW),c=now(CLOCK_THREAD_CPUTIME_ID);
 bool ok=f(self,data);cc[9]+=now(CLOCK_THREAD_CPUTIME_ID)-c;cc[10]+=now(CLOCK_MONOTONIC_RAW)-w;++cc[7];cc[8]+=!ok;--serializing;return ok;
}
'''
    return src
def receiver(out):
    import rclpy
    from ros_gz_interfaces.msg import Contacts
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    rclpy.init();n=rclpy.create_node("i5_contact_diagnostic")
    f=(out/"received.tsv").open("w",buffering=65536)
    f.write("topic\tmono_raw_ns\tcdr_bytes\n")
    def callback(t):
        def cb(data):f.write(f"{t}\t{time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)}\t{len(data)}\n")
        return cb
    subs=[n.create_subscription(Contacts,t,callback(t),QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT),raw=True) for t in TOPICS]
    (out/"receiver.ready").write_text("READY")
    try:
        while rclpy.ok():rclpy.spin_once(n,timeout_sec=.1)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    finally:
        f.close();n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
def stop(p):
    if p is None:return
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGINT)
        try:p.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
def review(arm,steps,enabled):
    r=system_review(arm,steps,True)
    post=[]
    for p in arm.glob("trace.contact_post.*.tsv"):
        with p.open() as f:post.extend({k:int(v) for k,v in a.items()} for a in csv.DictReader(f,delimiter="\t"))
    post.sort(key=lambda x:x["iteration"]);require(len(post)==steps,"post rows")
    for x in post:
        require(x["pub_calls"]<=x["sensor_calls"] and x["pub_fail"]==x["ser_fail"]==0,"publish count/fail")
        require(x["ser_cpu_ns"]<=x["pub_cpu_ns"]<=x["sensor_cpu_ns"]<=x["cpu_ns"],"publish nesting cpu")
        require(x["ser_raw_ns"]<=x["pub_raw_ns"]<=x["sensor_raw_ns"]<=x["raw_ns"],"publish nesting raw")
    ss=post[steps//2:]
    r["contact_publish"]={k:statistics.mean(x[k] for x in ss)/(1000 if k.endswith("_ns") else 1) for k in FIELDS}
    r["contact_publish"]["post_raw_us"]=statistics.mean(x["raw_ns"] for x in ss)/1000
    r["contact_publish"]["post_cpu_gt_raw_rows"]=sum(x["cpu_ns"]>x["raw_ns"] for x in ss)
    r["contact_publish"]["post_raw_gt_mono_pct"]=(statistics.mean(x["raw_ns"] for x in ss)/statistics.mean(x["wall_ns"] for x in ss)-1)*100
    if enabled:
        p=arm/"received.tsv";require(p.is_file(),"receiver file")
        with p.open() as f:received=list(csv.DictReader(f,delimiter="\t"))
        r["subscriber"]={t:{"received":sum(x["topic"]==t for x in received),"cdr_bytes":sum(int(x["cdr_bytes"]) for x in received if x["topic"]==t)} for t in TOPICS}
        require(all(x["received"]>=steps//2 for x in r["subscriber"].values()),"subscriber coverage")
        r["subscriber_sha256"]=digest(p)
        r["bridge_log_sha256"]=digest(arm/"bridge.log")
    return r
def main():
    ap=argparse.ArgumentParser();ap.add_argument("output",type=pathlib.Path);ap.add_argument("--steps",type=int,default=4000);ap.add_argument("--receiver",action="store_true");a=ap.parse_args()
    if a.receiver:return receiver(a.output)
    require(2000<=a.steps<=10000,"steps")
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    values,index=inputs();cpp=out/"probe.cpp";cpp.write_text(probe());lib=out/"probe.so"
    subprocess.run(["g++","-std=c++17","-O2","-fPIC","-shared","-Wformat=2","-Werror=format","-I"+ROOT+"/include/gz/sim8",str(cpp),"-ldl","-o",str(lib)],check=True)
    # Extract the original contact-only bridge entries without changing any topic or type.
    import yaml
    original=BASE/"runs"/RUN/"a04_live/session/static/live_bridge.yaml"
    bridge_rows=[x for x in yaml.safe_load(original.read_text()) if x["gz_topic_name"].startswith("/smartdish/a04/contact/")]
    require(len(bridge_rows)==28 and all(x["direction"]=="GZ_TO_ROS" for x in bridge_rows),"bridge contract")
    cfg=out/"contact_bridge.yaml";cfg.write_text(yaml.safe_dump(bridge_rows))
    result={"scope":"I5_MATCHED_CONTACT_SUBSCRIBER_HEADLESS_PHYSICAL_HOLD","source_sha":os.environ["I5_SOURCE_PIN"],"original_run":RUN,"original_archive":ARCHIVE,"indexed_inputs":index,"original_bridge_sha256":digest(original),"contact_bridge_sha256":digest(cfg),"probe_sha256":digest(lib),"steps":a.steps,"arms":[],"formal_baab":"HOLD_INCOMPLETE","product_acceptance":False,"owner_acceptance":"HOLD"}
    models=BASE/"install/turtlebot3_gazebo/share/turtlebot3_gazebo/models";norm={}
    for name,enabled in (("A_no_bridge",False),("B_bridge",True),("B2_bridge",True),("A2_no_bridge",False)):
        arm=out/name;arm.mkdir();data,pose=scene(values,True,arm);sdf=arm/"scene.sdf";sdf.write_bytes(data)
        root=E.fromstring(data)
        for p in root.find("world").findall("plugin"):
            if p.get("name")=="smartdish::A04Observer":p.find("output").text="NORMALIZED"
        norm[name]=hashlib.sha256(E.tostring(root)).hexdigest()
        env=os.environ.copy();env.pop("LD_PRELOAD",None);env["GZ_SIM_RESOURCE_PATH"]=str(models)+":"+env.get("GZ_SIM_RESOURCE_PATH","");env.update(GZ_PARTITION=f"i5_contact_{os.getpid()}_{name}",ROS_DOMAIN_ID=str(100+os.getpid()%90),ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
        bridge=sub=None
        try:
            if enabled:
                with (arm/"receiver.log").open("w") as f:sub=subprocess.Popen([sys.executable,__file__,str(arm),"--receiver"],env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
                with (arm/"bridge.log").open("w") as f:bridge=subprocess.Popen(["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-p","config_file:="+str(cfg)],env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
                for _ in range(100):
                    if (arm/"receiver.ready").exists() and "c027" in (arm/"bridge.log").read_text(errors="replace"):break
                    require(sub.poll() is None and bridge.poll() is None,"bridge startup");time.sleep(.1)
                else:raise RuntimeError("bridge readiness timeout")
                time.sleep(1)
            penv=env|dict(LD_PRELOAD=str(lib),I5_DART=DART,I5_TRACE=str(arm/"trace"))
            with (arm/"launch.log").open("w") as f:
                p=subprocess.run(["gz","sim","-s","-r","--iterations",str(a.steps),"--physics-engine","gz-physics-dartsim-plugin",str(sdf)],env=penv,stdout=f,stderr=subprocess.STDOUT,timeout=80)
            require(p.returncode==0,"gazebo exit")
            if enabled:time.sleep(.5)
        finally:stop(bridge);stop(sub)
        r={"arm":name,"bridge_enabled":enabled,"exit_code":p.returncode,"scene_sha256":digest(sdf),"launch_sha256":digest(arm/"launch.log")}
        (arm/"terminal.json").write_text(json.dumps(r,indent=2));r.update(review(arm,a.steps,enabled));result["arms"].append(r);(out/"receipt.json").write_text(json.dumps(result,indent=2))
    require(len(set(norm.values()))==1,"scene mismatch");result["normalized_scene_sha256"]=next(iter(norm.values()))
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
