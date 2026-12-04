"""CI diagnostic children of the real Product Session, no control interfaces.
The existing live guard stays in charge. Any shadow fault invalidates only this
diagnostic evidence; independent review checks it separately.
"""
import json
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from smartdish_e_arch_identity_channel import pair,send,HeartbeatReceiver,MAX_EVENTS
from smartdish_e_arch_resource_probe import ResourceProbe
from smartdish_e_arch_online_health import OnlineHealth
from smartdish_e_arch_preaccept_parent import PreacceptParent
from smartdish_e_product_mode import AI_TOPICS

COLLECTION=("request","status","nav_goal","nav_result","dish_transfer_request",
    "dish_transfer_result","capture_request","capture_result","ai_check_request",
    "stability","staff_confirm","nav_cancel_request","nav_cancel_result")
DISHES=tuple("smartdish_product_dish_%02d"%i for i in range(3))
POSES=("waffle_pi",*DISHES)
OPTIONAL={"/collection/nav_cancel_request","/collection/nav_cancel_result"}

def manifest(sources,ai_enabled=True):
    if type(ai_enabled) is not bool:raise ValueError("ARCH_MANIFEST_MODE")
    rows=[]
    def add(topic,typ,qos):
        rows.append(dict(topic=topic,type=typ,qos=qos,required=topic not in OPTIONAL and topic not in sources and (ai_enabled or topic not in {"/collection/"+k for k in AI_TOPICS})))
    for topic,typ,qos in (
        ("/scan","sensor_msgs/msg/LaserScan","sensor"),
        ("/odom","nav_msgs/msg/Odometry","sensor"),
        ("/clock","rosgraph_msgs/msg/Clock","sensor"),
        ("/amcl_pose","geometry_msgs/msg/PoseWithCovarianceStamped","sensor"),
        ("/tf","tf2_msgs/msg/TFMessage","sensor"),
        ("/tf_static","tf2_msgs/msg/TFMessage","transient")):
        add(topic,typ,qos)
    for name in POSES:add("/smartdish/product/gz_pose/"+name,"tf2_msgs/msg/TFMessage","sensor")
    for topic in sorted(sources):add(topic,"ros_gz_interfaces/msg/Contacts","sensor")
    for key in COLLECTION:add("/collection/"+key,"std_msgs/msg/String","reliable")
    if len({r["topic"] for r in rows})!=len(rows) or not sources:
        raise ValueError("ARCH_PRODUCT_MANIFEST")
    return rows

class SessionShadow:
    def __init__(self,root,source,run,sources,*,geometry=None,safety=False,negative_case=None,preaccept=False,ai_enabled=True,owner_observation=None,p3_release=None):
        self.root=Path(root).resolve()
        self.source=source;self.run=run;self.sources=sources
        self.children={};self.errors=[];self.started_ns=None
        self.geometry=geometry;self.safety=safety;self.socket=None;self.health=None;self.nav_events=[];self.resource=None;self.perf=None
        self.negative_case=negative_case;self.ai_enabled=ai_enabled;self.owner_observation=owner_observation
        self.p3_release=p3_release
        if p3_release is not None and (not safety or ai_enabled or preaccept or negative_case is not None or owner_observation is None or owner_observation["mode"]!="off" or p3_release["source_sha"]!=source or p3_release["run_id"]!=run):raise ValueError("ARCH_P3_SHADOW_SCOPE")
        if owner_observation is not None and (not safety or negative_case is not None or preaccept):raise ValueError("ARCH_OWNER_SHADOW_SCOPE")
        self.nominal_transition=os.environ.get("SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW")=="1"
        if self.nominal_transition and (not safety or preaccept or negative_case is not None):raise ValueError("ARCH_NOMINAL_TRANSITION_SCOPE_CONFLICT")
        self.online=OnlineHealth(source,run) if negative_case=="child_loss" or preaccept else None
        self.preaccept=PreacceptParent(source,run,lambda row:send(self.socket,row)) if preaccept else None
    def start(self):
        self.started_ns=time.monotonic_ns()
        try:
            from smartdish_e_arch_contact_admission import requested,admit,verify,seal_owner
            native=None
            if requested(os.environ):
                if not self.safety or self.preaccept or self.negative_case is not None or not self.nominal_transition:
                    raise ValueError("ARCH_CONTACT_PROJECTION_SESSION_SCOPE")
                owner_native=self.owner_observation is not None
                root=self.root.parent.parent;repo=Path(__file__).resolve().parents[1]
                if owner_native:
                    if self.ai_enabled or self.owner_observation["mode"]!="off":raise ValueError("RTF80_NATIVE_OWNER_MODE")
                    seal_owner(root,self.source,self.run,repo)
                else:admit(root,self.source,self.run)
                native=verify(root,self.source,self.run,repo,owner=owner_native)
            self.root.mkdir(parents=True,exist_ok=False)
            config=self.root/"manifest.json"
            config.write_text(json.dumps(manifest(self.sources,self.ai_enabled),indent=2)+"\n")
            def spawn(name,script,args,pass_fds=()):
                log=(self.root/(name+".log")).open("x")
                try:
                    p=subprocess.Popen([sys.executable,"-u",str(Path(__file__).with_name(script)),*args],
                        stdout=log,stderr=subprocess.STDOUT,pass_fds=pass_fds)
                except BaseException:
                    log.close()
                    raise
                self.children[name]=(p,log)
            from smartdish_e_rtf04_owner_native import requested as recorder_requested,ci_requested,admit as admit_recorder,admit_ci,CI_SCOPE,SCOPE
            owner_rec=recorder_requested(os.environ);ci_rec=ci_requested(os.environ)
            from smartdish_e_rtf05_runtime import requested as tf_requested
            offline_tf=tf_requested(os.environ)
            if offline_tf and (not (owner_rec or ci_rec) or self.ai_enabled or not self.safety or not self.nominal_transition or self.preaccept or self.negative_case is not None):
                raise ValueError("RTF05_SESSION_SCOPE")
            if owner_rec or ci_rec:
                if owner_rec==ci_rec or (self.owner_observation is not None)!=owner_rec or self.ai_enabled or not self.safety or not self.nominal_transition or self.preaccept or self.negative_case is not None:
                    raise ValueError("RTF04_NATIVE_SESSION_SCOPE")
                from smartdish_e_rtf80_native_lifecycle import NativeChild
                rows=manifest(self.sources,False);root=self.root.parent.parent;repo=Path(__file__).resolve().parents[1]
                binary=admit_ci(root,repo,self.source,self.run,rows) if ci_rec else admit_recorder(root,repo,self.source,self.run,self.owner_observation,rows)
                raw=self.root/"raw"
                command=[str(binary),str(raw),self.source,self.run,*[v for x in rows for v in (x["topic"],x["type"],x["qos"])]]
                child=NativeChild(raw,rows,self.source,self.run,command,scope=CI_SCOPE if ci_rec else SCOPE)
                child.start()
                # Existing common close path signals both observer children
                # once, joins both and records exit evidence. Conversion runs
                # only after the entire product supervisor has exited cleanly.
                self.children["recorder"]=(child.proc,child.log)
            else:
                spawn("recorder","smartdish_e_arch_recorder_node.py",["--manifest",str(config),
                    "--out",str(self.root/"raw"),"--source-sha",self.source,"--run-id",self.run,"--gzip"])
            if self.safety:
                gp=self.root.parent/"static/geometry.json";cp=self.root.parent/"static/contact_sources.json"
                if json.loads(gp.read_text())!=self.geometry or json.loads(cp.read_text())!=self.sources:
                    raise ValueError("ARCH_SAFETY_STATIC_SOURCE_DRIFT")
                cfg=self.root/"safety_config.json"
                config_data=dict(source_sha=self.source,run_id=self.run,
                    geometry_path=str(gp),geometry_sha256=hashlib.sha256(gp.read_bytes()).hexdigest(),
                    contact_sources_path=str(cp),contact_sources_sha256=hashlib.sha256(cp.read_bytes()).hexdigest())
                if self.owner_observation is not None:config_data["owner_observation"]=self.owner_observation
                if self.p3_release is not None:config_data["p3_release"]=self.p3_release
                if native is not None:config_data["contact_projection"]=native
                if offline_tf:config_data["tf_evidence_mode"]="OFFLINE_AFTER_CLEAN_SUPERVISOR"
                from smartdish_qw_p4_native_owner import admit
                p4=admit(os.environ,self.source,self.run)
                if p4 is not None:config_data["p4_native_release"]=p4
                from smartdish_mvp_i3_live_route import admit_native as i3_admit,require_binary
                i3=i3_admit(os.environ,self.source,self.run)
                if i3 is not None:
                    if p4 is not None or self.p3_release is not None or self.ai_enabled or self.owner_observation is None or native is None or not self.nominal_transition:raise ValueError("MVP_I3_SHADOW_SCOPE")
                    require_binary(self.root.parent.parent/"native_ingress/p4_native_ingress",i3)
                    config_data["mvp_i3_native_release"]=i3
                cfg.write_text(json.dumps(config_data,indent=2)+"\n")
                self.socket,child=pair()
                try:
                    spawn("tf","smartdish_e_arch_safety_process.py",["--tf-out",str(self.root/"tf"),
                        "--safety-out",str(self.root/"safety"),"--config",str(cfg),"--identity-fd",str(child.fileno())]+(["--preaccept-shadow"] if self.preaccept else [])+(["--nominal-transition-shadow"] if self.nominal_transition else []),(child.fileno(),))
                finally:child.close()
                self.health=HeartbeatReceiver(self.socket,self.root,self.source,self.run,offer=self.online.offer if self.online else None,prepare_offer=self.preaccept.offer if self.preaccept else None)
                self.resource=ResourceProbe(self.root,self.source,self.run)
                self.start_performance_probe()
            else:
                spawn("tf","smartdish_e_arch_tf_probe_node.py",["--out",str(self.root/"tf"),"--history",
                    *[v for name in DISHES for v in ("--dish",name)]])
        except Exception as exc:self.errors.append("START:"+repr(exc))
    def start_performance_probe(self):
        # Optional, diagnostic-only, explicit Owner OFF request. Existing
        # authority and required shadow children are unchanged.
        if os.environ.get("SMARTDISH_E_PERF_NATIVE")!="1":return
        try:
            if (self.owner_observation is None or self.ai_enabled or self.negative_case is not None
                or self.preaccept is not None or os.environ.get("GZ_PARTITION")!="smartdish_a04_owner_"+self.run):
                raise ValueError("PERF_OWNER_OFF_SCOPE")
            from smartdish_e_perf_probe import ProbeChild
            topics=[] if os.environ.get("SMARTDISH_E_RTF80_MEASURE")=="1" else [t for t in ("/smartdish/a04/contact/c000","/smartdish/a04/contact/c025") if t in self.sources]
            self.perf=ProbeChild(self.root,self.source,self.run,"restaurant",topics)
            self.perf.start()
        except Exception as exc:
            # Missing optional diagnostics will HOLD performance review,
            # not grant motion or suppress an existing required fault.
            (self.root/"perf_native_start_error.json").write_text(json.dumps(dict(
                scope="OPTIONAL_PERF_DIAGNOSTIC_NOT_ACCEPTANCE",source_sha=self.source,
                run_id=self.run,status="PERF_DIAGNOSTIC_HOLD",error=type(exc).__name__))+"\n")
    def startup_ready(self):
        from smartdish_e_arch_startup_data import read_pair,atomic
        if self.errors or set(self.children)!={"recorder","tf"} or any(p.poll() is not None for p,_ in self.children.values()):
            raise RuntimeError("ARCH_STARTUP_DATA_CHILD")
        if self.health is None or self.health.error:
            raise RuntimeError("ARCH_STARTUP_DATA_HEALTH")
        row=read_pair(self.root,self.source,self.run)
        if row is None:return False
        if self.owner_observation is not None:row["scope"]="OWNER_NOMINAL_OBSERVATION_STARTUP_ONLY"
        atomic(self.root/"startup_admitted.json",row)
        return True
    def nav_event(self,kind,body,at,extra,ids=None):
        if not self.safety:return
        try:
            if self.socket is None or len(self.nav_events)>=MAX_EVENTS:raise RuntimeError("ARCH_CHANNEL_NOT_READY_OR_CAPACITY")
            row=dict(source_sha=self.source,run_id=self.run,seq=len(self.nav_events)+1,kind=kind,
                steady_ns=round(at*1e9),request_id=body["request_id"],leg=body["leg"],goal_uuid=body["goal_uuid"],**extra)
            if kind=="accepted":row["loaded_ids"]=list(ids or [])
            self.nav_events.append(row)
            if self.preaccept is not None:self.preaccept.nav_event(row)
            if self.online is not None:self.online.event(row)
            send(self.socket,row)
        except Exception as exc:
            self.errors.append("NAV_EVENT:"+repr(exc))
            if self.online is not None and self.online.injection is None:
                self.online.gate.fail("ARCH_HEALTH_EVENT_TRANSPORT",time.monotonic_ns())
    def additive_tick(self,active,displacement,old_guard):
        if self.online is None:return None
        d=self.online.poll()
        if d["fault"] is not None:return d
        if (self.online.injection is None and active is not None and active.uuid is not None
            and active.terminal is None and active.request["leg"]=="TO_TABLE"
            and d["status"]=="FRESH_SHADOW_ONLY" and displacement>.35):
            p=self.children["tf"][0]
            if p.poll() is not None:
                self.online.gate.fail("ARCH_HEALTH_CHILD_EXIT_BEFORE_INJECTION",time.monotonic_ns())
                return self.online.poll()
            # Only this explicitly scoped CI negative case can signal the
            # read-only observer; no Gazebo, Nav2 or controller signal.
            self.online.injection=dict(kind="SIGTERM_SAFETY_CHILD_ONLY",pid=p.pid,steady_ns=time.monotonic_ns(),
                identity=d["identity"],displacement_m=displacement,old_guard=old_guard,pre_fault_health=d)
            p.send_signal(signal.SIGTERM)
        return d
    def close(self):
        if self.perf is not None:self.perf.request_stop()
        rows={}
        for name,(p,log) in self.children.items():
            try:
                early=p.poll()
                if early is None:p.send_signal(signal.SIGINT)
                rows[name]=dict(pid=p.pid,early_exit=early,forced=False)
            except Exception as exc:self.errors.append(name+":SIGNAL:"+repr(exc))
        for name,(p,log) in self.children.items():
            try:
                row=rows.setdefault(name,dict(pid=p.pid,early_exit=None,forced=False))
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    row["forced"]=True;p.kill();p.wait(timeout=3)
                row["exit"]=p.returncode
            except Exception as exc:self.errors.append(name+":WAIT:"+repr(exc))
            finally:log.close()
        if self.health is not None:
            try:
                h=self.health.close()
                if not h["stopped"] or h["error"]:self.errors.append("HEALTH_READER:"+str(h))
            except Exception as exc:self.errors.append("HEALTH_CLOSE:"+repr(exc))
        if self.preaccept is not None:
            try:(self.root/"preaccept_parent.json").write_text(json.dumps(self.preaccept.receipt(),indent=2)+"\n")
            except Exception as exc:self.errors.append("PREACCEPT_CLOSE:"+repr(exc))
        if self.socket is not None:self.socket.close()
        if self.online is not None:
            try:(self.root/"online_health.json").write_text(json.dumps(self.online.receipt(),indent=2)+"\n")
            except Exception as exc:self.errors.append("ONLINE_HEALTH_RECEIPT:"+repr(exc))
        if self.resource is not None:
            try:
                r=self.resource.close()
                if not r["stopped"] or r["error"] or not r["samples"]:self.errors.append("RESOURCE_PROBE:"+str(r))
            except Exception as exc:self.errors.append("RESOURCE_CLOSE:"+repr(exc))
        if self.perf is not None:
            try:self.perf.close()
            except Exception as exc:
                (self.root/"perf_native_close_error.json").write_text(json.dumps(dict(scope="OPTIONAL_PERF_DIAGNOSTIC_NOT_ACCEPTANCE",status="PERF_DIAGNOSTIC_HOLD",error=type(exc).__name__)))
        if self.safety:
            try:(self.root/"identity_sent.json").write_text(json.dumps(self.nav_events,indent=2)+"\n")
            except Exception as exc:self.errors.append("IDENTITY_RECEIPT:"+repr(exc))
        receipt=dict(scope="REAL_PRODUCT_SHADOW_ONLY_EXISTING_GUARD_UNCHANGED",
            source_sha=self.source,run_id=self.run,started_ns=self.started_ns,
            closed_ns=time.monotonic_ns(),children=rows,errors=self.errors,
            motion_authorization="NONE",status="REVIEW_REQUIRED")
        try:
            tmp=self.root/"processes.tmp"
            tmp.write_text(json.dumps(receipt,indent=2)+"\n")
            os.replace(tmp,self.root/"processes.json")
        except Exception as exc:self.errors.append("RECEIPT:"+repr(exc))
        return receipt
