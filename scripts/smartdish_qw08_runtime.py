"""R08 opt-in OFF product qualification. No new motion authority or AI path."""
import hashlib,json,os,threading,time,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from smartdish_qw02_camera_policy import prepare,verify_product_sensor_baseline,TRIGGER
FLAG="SMARTDISH_E_QW08_CAMERA_MODE"
MODES=("BASELINE","TRIGGERED")
IMAGE="/smartdish/tray/image_raw"
def need(ok,code):
    if not ok:raise RuntimeError("QW08_"+code)
def mode(env,owner,ai_off):
    value=env.get(FLAG)
    if value is None:return None
    need(value in MODES and owner is not None and ai_off is True and
         env.get("SMARTDISH_E_MODEL_MODE")=="off" and
         env.get("SMARTDISH_E_SENTINELX_OFF_PROFILE")=="QW03_05_NATIVE" and
         env.get("SMARTDISH_E_SENTINELX_DEV_OFF")=="1","SCOPE")
    return value
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def overlay(robot,bridge,kind):
    need(kind in MODES,"MODE")
    receipt=verify_product_sensor_baseline(robot)
    original=robot.with_name("transfer_robot.qw08_baseline.sdf")
    with original.open("xb") as f:f.write(robot.read_bytes())
    if kind=="TRIGGERED":
        candidate=prepare(ET.parse(original).getroot(),"TRAY_TRIGGERED")
        ET.ElementTree(candidate).write(robot,encoding="utf-8",xml_declaration=True)
        need(not any(x.get("ros_topic_name")==TRIGGER or x.get("gz_topic_name")==TRIGGER for x in bridge),"DUPLICATE_BRIDGE")
        bridge.append(dict(ros_topic_name=TRIGGER,gz_topic_name=TRIGGER,
            ros_type_name="std_msgs/msg/Bool",gz_type_name="gz.msgs.Boolean",direction="ROS_TO_GZ"))
    return receipt|dict(tray_mode=kind,width=640,height=480,source_sdf_sha256=sha(original),
                        candidate_sha256=sha(robot),scope="QW08_OFF_DIAGNOSTIC_ONLY")
def load_identity(runtime,ack):
    need(ack.get("operation")=="LOAD" and ack.get("status")=="ACK" and
         ack.get("tray_count")==3 and ack.get("location")=="ON_ROBOT","LOAD_ACK")
    t=runtime.transfer
    original,receipt=t.journal.load_receipt(ack["request_id"],ack["stack_id"],ack["transfer_id"])
    nav=runtime.nav.last_receipt
    need(original==ack and receipt["evidence"]["navigation"]==nav and
         nav["destination_id"]=="T03" and nav["leg"]=="TO_TABLE" and
         nav["terminal_status"]=="SUCCEEDED" and nav["stop_verified"] is True and
         nav["request_id"]==ack["request_id"] and
         t.arrival_uuid==nav["goal_uuid"] and t.stage=="ON_ROBOT" and
         t.load_request==ack["request_id"],"LOAD_NAV_BINDING")
    return dict(request_id=ack["request_id"],transfer_id=ack["transfer_id"],
                stack_id=ack["stack_id"],arrival_uuid=nav["goal_uuid"],
                load_event_ns=ack["event_sim_ns"],load_receipt_sha256=ack["receipt_sha256"])
def guard(runtime,rid):
    need(runtime.nav.active is None and not runtime.nav.locked and
         not runtime.transfer.locked and not runtime.clock_fault and
         not runtime.physics.callback_error and rid not in runtime.closed_requests and
         runtime.cm_active() is True and runtime.physics.stop.verified(time.monotonic()),"STOP_OR_AUTHORITY")
class Observer:
    """Independent DDS executor: records original received image metadata and digest.
    Loss reports are checked; this is DDS coverage, not proof of native GZ losslessness."""
    def __init__(self,out):
        import rclpy
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.qos import QoSProfile,ReliabilityPolicy
        from rclpy.event_handler import SubscriptionEventCallbacks
        from sensor_msgs.msg import Image
        from rosgraph_msgs.msg import Clock
        from smartdish_robot.product_contract import canonical_rgb
        self.out=out;self.file=(out/"qw08_observer.jsonl").open("x")
        self.node=rclpy.create_node("smartdish_qw08_independent_camera_observer")
        self.executor=SingleThreadedExecutor();self.executor.add_node(self.node)
        self.end=threading.Event();self.error=None;self.lost=0
        self.clock=0;self.frames={};self.last=0;self.heartbeat=0;self.sequence=0
        def row(kind,**data):
            self.sequence+=1
            self.file.write(json.dumps(dict(kind=kind,seq=self.sequence,steady_ns=time.monotonic_ns(),**data),allow_nan=False)+"\n")
            self.file.flush()
        def clock(m):
            ns=m.clock.sec*10**9+m.clock.nanosec
            need(ns>=self.clock,"OBSERVER_CLOCK_REVERSE")
            self.clock=ns
        def image(m):
            ns=m.header.stamp.sec*10**9+m.header.stamp.nanosec
            rgb=canonical_rgb(m.width,m.height,m.encoding,m.step,m.data)
            h=hashlib.sha256(rgb).hexdigest()
            need(ns>self.last and m.header.frame_id=="smartdish_tray_optical","OBSERVER_IMAGE_ORDER")
            self.last=ns;self.frames[ns]=h
            row("frame",sim_ns=ns,frame_id=m.header.frame_id,width=m.width,height=m.height,bytes=len(rgb),rgb_sha256=h)
        def lost(event):
            self.lost+=int(event.total_count_change);row("lost",count=self.lost)
        q=QoSProfile(depth=16,reliability=ReliabilityPolicy.RELIABLE)
        self.image_sub=self.node.create_subscription(Image,IMAGE,image,q,event_callbacks=SubscriptionEventCallbacks(message_lost=lost))
        self.clock_sub=self.node.create_subscription(Clock,"/clock",clock,q)
        def work():
            try:
                while not self.end.is_set():
                    self.executor.spin_once(timeout_sec=.1)
                    now=time.monotonic_ns()
                    if now-self.heartbeat>=1_000_000_000:
                        row("heartbeat",sim_ns=self.clock,image_publishers=self.image_sub.get_publisher_count(),
                            clock_publishers=self.clock_sub.get_publisher_count(),lost=self.lost)
                        self.heartbeat=now
            except BaseException as exc:self.error=repr(exc)
        self.thread=threading.Thread(target=work,name="qw08-observer",daemon=True);self.thread.start()
    def ready(self):
        return self.error is None and self.lost==0 and self.clock>0 and self.image_sub.get_publisher_count()==1 and self.clock_sub.get_publisher_count()==1 and time.monotonic_ns()-self.heartbeat<3_000_000_000
    def close(self):
        self.end.set();self.thread.join(3.)
        need(not self.thread.is_alive(),"OBSERVER_JOIN")
        self.executor.shutdown();self.node.destroy_node();self.file.close()
        return dict(scope="INDEPENDENT_DDS_RECEIVE_ONLY",joined=True,error=self.error,reported_lost=self.lost,
                    frames=len(self.frames),rows=self.sequence,trace_sha256=sha(self.out/"qw08_observer.jsonl"))
class TriggerDiscovery:
    """Bounded read-only GZ endpoint discovery without blocking A/STOP callbacks."""
    def __init__(self,out,spawn=subprocess.Popen,now=time.monotonic):
        self.out=out;self.spawn=spawn;self.now=now
        self.proc=None;self.log=None;self.path=None;self.attempts=0
        self.proven=False;self.started=None;self.terminated=False;self.killed=False
    def poll(self):
        if self.proven:return True
        if self.proc is None:
            need(self.attempts<3,"GZ_TRIGGER_DISCOVERY_EXHAUSTED")
            self.attempts+=1;self.path=self.out/("qw08_trigger_discovery_%d.txt"%self.attempts)
            self.log=self.path.open("x")
            self.started=self.now();self.terminated=False;self.killed=False
            try:self.proc=self.spawn(["gz","topic","-i","-t",TRIGGER],stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True)
            except BaseException:
                self.log.close();self.log=None;raise
            return False
        rc=self.proc.poll()
        if rc is None:
            age=self.now()-self.started
            if age>=8 and not self.terminated:self.proc.terminate();self.terminated=True
            if age>=10 and not self.killed:self.proc.kill();self.killed=True
            need(age<12,"GZ_TRIGGER_DISCOVERY_CHILD_UNJOINED")
            return False
        self.log.close();self.log=None;self.proc=None
        raw=self.path.read_text(errors="replace")
        # A publisher advertisement alone is not proof of a GZ subscriber.
        subscribers=raw.partition("Subscribers")[2]
        self.proven=rc==0 and not self.terminated and "gz.msgs.Boolean" in subscribers
        with (self.out/"qw08_trigger_discovery.jsonl").open("a") as f:
            f.write(json.dumps(dict(attempt=self.attempts,exit=rc,terminated=self.terminated,
                        sha256=sha(self.path),subscriber_proven=self.proven))+"\n")
        if self.proven:
            with (self.out/"qw08_trigger_topic.txt").open("x") as f:f.write(raw)
        return self.proven
    def close(self):
        if self.proc is not None:
            try:
                if self.proc.poll() is None:
                    self.proc.terminate()
                    try:self.proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=2)
            finally:
                if self.log is not None:self.log.close()
            self.proc=None;self.log=None
class Phase:
    def __init__(self,kind,out,source,run,node):
        from std_msgs.msg import Bool
        from rclpy.qos import QoSProfile,ReliabilityPolicy
        self.kind=kind;self.out=out;self.source=source;self.run=run;self.node=node
        self.observer=Observer(out);self.Bool=Bool;self.done=None;self.attempted=False
        self.pub=node.create_publisher(Bool,TRIGGER,QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE)) if kind=="TRIGGERED" else None
        self.discovery=TriggerDiscovery(out) if kind=="TRIGGERED" else None
    def ready(self,physics):
        if not self.observer.ready() or self.node.count_publishers(IMAGE)!=1:return False
        if self.kind=="BASELINE":return physics.cache.select(0,time.monotonic()) is not None
        if self.observer.frames or physics.cache.frames:raise RuntimeError("QW08_UNSOLICITED_STARTUP_FRAME")
        if self.pub.get_subscription_count()!=1 or self.node.count_publishers(TRIGGER)!=1:return False
        return self.discovery.poll()
    def capture(self,runtime,ack,deadline):
        if self.done is not None:
            need(self.done["load_receipt_sha256"]==ack["receipt_sha256"],"DUPLICATE_LOAD")
            return
        need(not self.attempted,"RETRY_FORBIDDEN");self.attempted=True
        ident=load_identity(runtime,ack);rid=ident["request_id"]
        guard(runtime,rid)
        deadline=min(deadline,time.monotonic()+5.)
        minimum=ident["load_event_ns"]
        if self.kind=="TRIGGERED":
            need(self.ready(runtime.physics),"TRANSPORT_NOT_READY")
            while runtime.clock[-1]<minimum and time.monotonic()<deadline:
                runtime.physics.spin();guard(runtime,rid)
            need(runtime.clock[-1]>=minimum and time.monotonic()<deadline,"TRIGGER_CLOCK")
            minimum=runtime.clock[-1]
            trigger=dict(ident,kind="trigger",phase="POST_LOAD",destination="T03",
                         sim_ns=minimum,steady_ns=time.monotonic_ns(),
                         trigger_id=hashlib.sha256(ack["transfer_id"].encode()).hexdigest())
            with (self.out/"qw08_trigger.json").open("x") as f:json.dump(trigger,f,indent=2)
            guard(runtime,rid)
            self.pub.publish(self.Bool(data=True))
        while time.monotonic()<deadline:
            runtime.physics.spin();guard(runtime,rid)
            need(self.observer.ready(),"OBSERVER_NOT_READY")
            frame=runtime.physics.cache.select(minimum,time.monotonic())
            if frame and self.observer.frames.get(frame.stamp_ns)==frame.rgb_sha256:
                need(len(frame.rgb)==921600 and time.monotonic()<deadline,"FRAME_SIZE_OR_DEADLINE")
                with (self.out/"qw08_loaded.rgb").open("xb") as f:f.write(frame.rgb)
                self.done=dict(ident,mode=self.kind,source_sha=self.source,run_id=self.run,
                    stamp_ns=frame.stamp_ns,rgb_sha256=frame.rgb_sha256,width=640,height=480,bytes=921600,
                    received_steady_ns=time.monotonic_ns(),scope="PHYSICAL_WITNESS_NOT_AI_CAPTURE")
                with (self.out/"qw08_capture.json").open("x") as f:json.dump(self.done,f,indent=2)
                return
        raise RuntimeError("QW08_FRESH_FRAME_TIMEOUT")
    def close(self):
        try:
            if self.discovery is not None:self.discovery.close()
        finally:
            result=self.observer.close()
        return result
