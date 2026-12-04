"""Read-only safety inputs for one independently owned ROS executor.

No velocity/action/transfer publisher or lifecycle mutation. The existing
product guard remains authoritative. This is a candidate for G02-05, not an
Owner launcher or a live motion permission API.
"""
from collections import Counter,deque
from copy import deepcopy
from functools import lru_cache
import math,time
from smartdish_a04_motion import contact_category
from smartdish_robot.product_physics import ROBOT
from smartdish_robot.product_gazebo_backend import DISH_NAMES
from smartdish_e_arch_safety_shadow import evaluate,vector
from smartdish_e_arch_registration_shadow import RegistrationWindow,identity_key,KEYS
from smartdish_e_product_cm_lease import CmLease

def expected_loaded_count(leg,p3_arm=None):
    """Only a verified P3 empty arm changes the legacy loaded count."""
    if leg not in ("TO_TABLE","TO_RETURN","TO_HOME") or p3_arm not in (None,"B1_LOADED","B2_LOADED","A1_EMPTY","A2_EMPTY"):
        raise ValueError("ARCH_SAFETY_PAYLOAD_SCOPE")
    return 3 if leg=="TO_RETURN" and p3_arm not in ("A1_EMPTY","A2_EMPTY") else 0

def stamp(t):
    return int(t.sec)*1_000_000_000+int(t.nanosec)

def xyz(v):return [v.x,v.y,v.z]
def quat(v):return [v.x,v.y,v.z,v.w]

class SafetyInputState:
    """Original callback receipt times. Duplicate headers never renew freshness."""
    def __init__(self):
        self.values={}
        self.faults={}
        self.counts=Counter()
        self.contact_seen=False
        self.contact_at=None
        self.contact_fault=None
        self.contact_counts=Counter()
        self.contact_categories=Counter()
        self.active=False
        # A04 contact_category is pure for a fixed source config; use exact
        # original names and topic, never merge reverse pairs or drop hits.
        self._category = lru_cache(maxsize=256)(self._classify)
        self._contact_sources = {}
    def _classify(self,topic,a,b):
        return contact_category(self._contact_sources[topic],a,b)
    def fault(self,code):
        self.faults[code]=self.faults.get(code,0)+1
    def observe(self,name,s,at,body):
        self.counts[name]+=1
        if type(s) is not int or s<=0 or not math.isfinite(at):
            # Sim clock may be zero before starting; never mark zero ready.
            if name=="clock" and s==0 and name not in self.values:return
            self.fault("ARCH_"+name.upper()+"_HEADER_INVALID");return
        prev=self.values.get(name)
        if prev:
            if s<prev["stamp_ns"]:
                self.fault("ARCH_"+name.upper()+"_EPOCH_REVERSED");return
            if s==prev["stamp_ns"]:
                if body!=prev["body"]:self.fault("ARCH_"+name.upper()+"_DUPLICATE_CONFLICT")
                return
            if at<prev["at"]:
                self.fault("ARCH_"+name.upper()+"_RECEIVE_REVERSED");return
        self.values[name]=dict(stamp_ns=s,at=at,body=deepcopy(body),unique=(prev["unique"]+1 if prev else 1))
    def on_clock(self,m,at):
        self.observe("clock",stamp(m.clock),at,{})
    def on_scan(self,m,at):
        # Range +/-Inf are legitimate no-return values. Keep metadata and
        # coverage; do not treat range filtering as a substitute for CM.
        meta=[m.angle_min,m.angle_max,m.angle_increment,m.range_min,m.range_max]
        if not m.header.frame_id or len(m.ranges)<=10 or not vector(meta,5) or m.angle_increment<=0 or m.range_max<=m.range_min:
            self.fault("ARCH_SCAN_INVALID");return
        self.observe("scan",stamp(m.header.stamp),at,dict(frame_id=m.header.frame_id,
            samples=len(m.ranges),metadata=meta,finite_ranges=sum(math.isfinite(v) for v in m.ranges)))
    def on_odom(self,m,at):
        v,w=xyz(m.twist.twist.linear),xyz(m.twist.twist.angular)
        p,q=xyz(m.pose.pose.position),quat(m.pose.pose.orientation)
        if (m.header.frame_id!="odom" or m.child_frame_id!="base_footprint"
            or not vector(v,3) or not vector(w,3) or not vector(p,3) or not vector(q,4) or sum(x*x for x in q)<=0):
            self.fault("ARCH_ODOM_INVALID");return
        self.observe("odom",stamp(m.header.stamp),at,dict(linear=v,angular=w,position=p,orientation=q))
    def on_contact(self,m,topic,source,at):
        self.contact_counts[topic]+=1
        if topic not in self._contact_sources:
            self._contact_sources[topic]=deepcopy(source)
        elif self._contact_sources[topic]!=source:
            self._category.cache_clear()
            self._contact_sources[topic]=deepcopy(source)
            self.contact_fault=self.contact_fault or "ARCH_CONTACT_SOURCE_DRIFT"
        s=stamp(m.header.stamp)
        if self.active and s<=0:
            self.contact_fault=self.contact_fault or "ARCH_CONTACT_HEADER_INVALID"
        if s>0:
            self.contact_seen=True;self.contact_at=at
        for hit in m.contacts:
            cat=self._category(topic,str(hit.collision1.name),str(hit.collision2.name))
            self.contact_categories[cat]+=1
            if self.active and cat in ("UNEXPECTED","UNIDENTIFIED"):
                self.contact_fault=self.contact_fault or "CONTACT_"+cat
    def snapshot(self):
        s,o,c=(self.values.get(n) for n in ("scan","odom","clock"))
        return dict(scan_at=s["at"] if s else None,odom_at=o["at"] if o else None,
            odom_twist=o["body"] if o else None,
            clock_fault=(any(k.startswith("ARCH_CLOCK_") for k in self.faults) if c and c["unique"]>=3 else None),
            clock_observation=deepcopy(c),scan_observation=deepcopy(s),odom_observation=deepcopy(o),
            contact=dict(seen=self.contact_seen,fault=self.contact_fault,at=self.contact_at,
                counts=dict(self.contact_counts),categories=dict(self.contact_categories),
                silence_policy="EVENT_ONLY_NOT_NEGATIVE_EVIDENCE"),
            input_faults=dict(self.faults),callback_counts=dict(self.counts))

class LiveSafetyInputs:
    """Must be called by the owning executor only; no control outputs."""
    def __init__(self,node,geom,sources,source_sha,run_id,*,contact_projection=None,retry_original_pairs=False,p3_arm=None,native_diagnostic=None):
        from rclpy.qos import qos_profile_sensor_data
        from rclpy.clock import Clock,ClockType
        from sensor_msgs.msg import LaserScan
        from nav_msgs.msg import Odometry
        from rosgraph_msgs.msg import Clock as ClockMsg
        from ros_gz_interfaces.msg import Contacts
        from lifecycle_msgs.srv import GetState
        from smartdish_e_arch_tf_inputs import LatestPoseTf
        self.node=node;self.geom=geom;self.sources=dict(sources)
        if not self.sources:raise ValueError("ARCH_CONTACT_CONFIG_EMPTY")
        self.source_sha=source_sha;self.run_id=str(run_id)
        self.pose=LatestPoseTf(node,[ROBOT,*DISH_NAMES])
        self.state=SafetyInputState()
        self.retry_original_pairs=retry_original_pairs
        expected_loaded_count("TO_TABLE",p3_arm)
        self.p3_arm=p3_arm
        self.seq=0;self.identity=None;self.registration=None;self.closed=set();self.ids=None
        self.identity_fault=None
        self.cm_rows=deque(maxlen=4096)
        self.cm_lease=CmLease(self.cm_rows.append)
        self.cm=node.create_client(GetState,"/collision_monitor/get_state")
        self.get_state=GetState;self.future=None;self.future_seq=None
        self.subs=[]
        self.native_input=None
        if native_diagnostic is not None:
            if p3_arm is not None and not (p3_arm=="B1_LOADED" and (native_diagnostic.get("owner_release") or {}).get("factor")=="NATIVE_SENSOR_CONTACT"):
                raise ValueError("ARCH_NATIVE_DIAGNOSTIC_SCOPE")
            from p4_native_sensor_contact.product_input import make_native_input
            self.native_input=make_native_input(self.state,self.sources,contact_projection,**native_diagnostic)
        else:
            for topic,typ,fn in (("/scan",LaserScan,self.state.on_scan),("/odom",Odometry,self.state.on_odom),("/clock",ClockMsg,self.state.on_clock)):
                self.subs.append(node.create_subscription(typ,topic,lambda m,cb=fn:cb(m,time.monotonic()),qos_profile_sensor_data))
            for topic,source in self.sources.items():
                if contact_projection is None:
                    self.subs.append(node.create_subscription(Contacts,topic,lambda m,t=topic,s=source:self.state.on_contact(m,t,s,time.monotonic()),qos_profile_sensor_data))
                else:
                    def projected(raw,t=topic,s=source):
                        at=time.monotonic()
                        try:m=contact_projection.decode(raw)
                        except Exception:
                            self.state.fault("ARCH_CONTACT_PROJECTION_DECODE")
                            self.state.contact_fault=self.state.contact_fault or "ARCH_CONTACT_PROJECTION_DECODE"
                            raise
                        self.state.on_contact(m,t,s,at)
                    self.subs.append(node.create_subscription(Contacts,topic,projected,qos_profile_sensor_data,raw=True))
        self.timer=node.create_timer(.4,self.poll_cm,clock=Clock(clock_type=ClockType.STEADY_TIME))
    def drain_native(self):
        if self.native_input is not None:
            from p4_native_sensor_contact.ingress_reader import IngressFault
            try:self.native_input.drain()
            except IngressFault:
                # The transport already recorded a sticky input fault. The
                # unchanged snapshot evaluation reports it as FAIL.
                pass
    def poll_cm(self):
        if self.future is not None and self.future.done():
            try:s=int(self.future.result().current_state.id)
            except Exception as exc:self.cm_lease.response(self.future_seq,None,repr(exc))
            else:self.cm_lease.response(self.future_seq,s)
            self.future=None;self.future_seq=None
        if self.future is None and self.cm.service_is_ready():
            seq=self.cm_lease.request()
            try:self.future=self.cm.call_async(self.get_state.Request());self.future_seq=seq
            except Exception as exc:self.cm_lease.response(seq,None,repr(exc))
    def bind(self,identity,ids):
        try:key=identity_key(identity)
        except (ValueError,TypeError):self.identity_fault="ARCH_SAFETY_ID_INVALID";return False
        if key[:2]!=(self.source_sha,self.run_id) or self.identity is not None or key in self.closed:
            self.identity_fault="ARCH_SAFETY_ID_MISMATCH";return False
        if not isinstance(ids,(list,tuple)) or len(ids) not in (0,3) or any(type(i) is not int or i<=0 for i in ids) or len(set(ids))!=len(ids):
            self.identity_fault="ARCH_SAFETY_LOADED_ID_INVALID";return False
        if len(ids)!=expected_loaded_count(identity["leg"],getattr(self,"p3_arm",None)):
            self.identity_fault="ARCH_SAFETY_LOADED_LEG_MISMATCH";return False
        self.identity=dict(zip(KEYS,key));self.ids=list(ids);self.registration=RegistrationWindow(self.identity,retry_original_pairs=self.retry_original_pairs)
        self.state.active=True
        return True
    def close_goal(self,identity):
        if self.identity is None or identity!=self.identity:
            self.identity_fault="ARCH_SAFETY_ID_MISMATCH";return False
        self.closed.add(identity_key(identity));self.identity=None;self.registration=None;self.ids=None
        self.state.active=False
        return True
    def graph(self):
        def names(topic):return [p.node_name for p in self.node.get_publishers_info_by_topic(topic)]
        cm=self.cm_lease.snapshot()
        return dict(cm_active=cm["cm_active"],cmd_vel=names("/cmd_vel"),
            cmd_vel_smoothed=names("/cmd_vel_smoothed"),clock_publishers=self.node.count_publishers("/clock"),
            cm_lease=cm,contact_publishers={t:self.node.count_publishers(t) for t in self.sources})
    def snapshot(self):
        # Snapshot is assembled on the one independent executor. No I/O here.
        p=self.pose.snapshot(ROBOT);now=p["now_steady_s"];raw=self.state.snapshot();graph=self.graph()
        inp=raw|dict(graph=graph,robot=p["latest"].get(ROBOT),dishes={n:p["latest"].get(n) for n in DISH_NAMES},
            previous_pose_stamps=p["previous_pose_stamps"],tf_exact=(p.get("current") or {}).get("tf_exact"),loaded_ids=self.ids)
        if not all(n==1 for n in graph["contact_publishers"].values()):
            inp["contact"]=raw["contact"]|dict(seen=False)
        verdict=evaluate(inp,self.geom,now)
        def extra(code,status,metric=None):
            verdict["checks"][code]=dict(status=status,metric=metric)
            if status!="PASS":verdict["faults_or_missing"].append(code)
        extra("ARCH_REQUIRED_SENSOR_INPUT_HEALTH","FAIL" if raw["input_faults"] or p["fault_counts"] else "PASS",
              {"sensor":raw["input_faults"],"pose":p["fault_counts"]})
        extra("ARCH_SAFETY_IDENTITY","FAIL" if self.identity_fault else "PASS" if self.identity else "MISSING",self.identity_fault)
        extra("ARCH_CONTACT_GRAPH","PASS" if all(n==1 for n in graph["contact_publishers"].values()) else "MISSING",graph["contact_publishers"])
        if verdict["faults_or_missing"]:verdict["status"]="FAULT_OR_MISSING"
        self.seq+=1
        if self.registration is not None and self.retry_original_pairs:
            p["historical"]={str(s):self.pose.probe(s) for s in self.registration.pending_stamps(p,now)}
        registration=self.registration.observe(self.identity,p,now) if self.registration is not None else None
        return dict(scope="ACTUAL_DDS_INPUT_SHADOW_NOT_MOTION_AUTHORITY",source_sha=self.source_sha,run_id=self.run_id,
            health_seq=self.seq,steady_s=now,identity=self.identity,inputs=inp,pose_tf=p,
            registration_candidate=registration,verdict=verdict,motion_authorization="NONE",existing_live_guard="UNCHANGED")
