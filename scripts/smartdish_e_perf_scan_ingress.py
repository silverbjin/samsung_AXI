"""Scoped CI Scan receiver with original timestamps, no control outputs.
One dedicated ROS executor owns the subscription. Only the main control
thread copies immutable receipts. Never restamp, replay or refresh duplicates.
"""
import math,os,threading,time,json
from pathlib import Path
from dataclasses import dataclass
FLAG="SMARTDISH_E_PERF_SCAN_ISOLATED"
def enabled():return os.environ.get(FLAG)=="1"
def admit(*,product,owner):
    if owner is not None:
        from smartdish_e_perf_owner_admission import require_candidate
        require_candidate(owner,product=product)
        return
    if not (product and owner is None and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
        and Path("/.dockerenv").is_file() and not os.environ.get("WSL_DISTRO_NAME")
        and os.environ.get("ROS_DOMAIN_ID") in ("198","199") and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
        and os.environ.get("SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE")=="1"
        and os.environ.get("SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW")=="1"
        and os.environ.get("SMARTDISH_E_ARCH_CONTACT_NATIVE")=="1"
        and os.environ.get("GZ_PARTITION","").startswith("smartdish_a04_e_")
        and not any(os.environ.get(k) for k in ("SMARTDISH_E_ARCH_NEGATIVE_L2","SMARTDISH_E_ARCH_PREACCEPT_L2","SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE","SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE"))):
        raise RuntimeError("PERF_SCAN_SCOPE")
@dataclass(frozen=True)
class Receipt:
    seq:int
    stamp_ns:int
    receive_s:float
    msg:object
class ScanInbox:
    def __init__(self):
        self.lock=threading.Lock();self.latest=None;self.error=None
        self.invalid=0;self.duplicates=0;self.received=0
        self.max_gap_s=0.
    def fault(self,reason):
        with self.lock:self.error=self.error or reason
    def observe(self,msg,at):
        # Original callback entry time supplied exactly once by owning executor.
        with self.lock:
            self.received+=1
            if self.error:return
            s=msg.header.stamp.sec*1_000_000_000+msg.header.stamp.nanosec
            if not msg.header.frame_id or s<=0 or not 0<=msg.header.stamp.nanosec<1_000_000_000 or not math.isfinite(at) or len(msg.ranges)<=10 or not any(math.isfinite(x) for x in msg.ranges):
                self.invalid+=1;return
            last=self.latest
            if last is not None:
                if s<last.stamp_ns or at<last.receive_s:
                    self.error="PERF_SCAN_EPOCH_OR_RECEIPT_REVERSED";return
                if s==last.stamp_ns:
                    self.duplicates+=1
                    if msg!=last.msg:self.error="PERF_SCAN_DUPLICATE_CONFLICT"
                    return
                self.max_gap_s=max(self.max_gap_s,at-last.receive_s)
            self.latest=Receipt(1 if last is None else last.seq+1,s,at,msg)
    def read(self):
        with self.lock:
            if self.error:raise RuntimeError(self.error)
            return self.latest
    def summary(self):
        with self.lock:return dict(received=self.received,unique=0 if self.latest is None else self.latest.seq,
            invalid=self.invalid,duplicates=self.duplicates,error=self.error,max_gap_s=self.max_gap_s,
            last_stamp_ns=None if self.latest is None else self.latest.stamp_ns,
            last_receive_s=None if self.latest is None else self.latest.receive_s)
class ScanReceiver:
    def __init__(self,source,run,out,*,owner=False):
        from rclpy import create_node
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.qos import qos_profile_sensor_data
        from sensor_msgs.msg import LaserScan
        self.inbox=ScanInbox();self.source=source;self.run=str(run);self.out=Path(out);self.owner=owner
        self.node=create_node("smartdish_e_scan_ingress")
        self.sub=self.node.create_subscription(LaserScan,"/scan",self.callback,qos_profile_sensor_data)
        self.executor=SingleThreadedExecutor()
        if not self.executor.add_node(self.node):raise RuntimeError("PERF_SCAN_EXECUTOR_ADD")
        self.stop=threading.Event()
        self.thread=threading.Thread(target=self.work,daemon=True);self.thread.start()
    def callback(self,msg):self.inbox.observe(msg,time.monotonic())
    def work(self):
        try:
            while not self.stop.is_set():self.executor.spin_once(timeout_sec=.02)
        except BaseException as exc:self.inbox.fault("PERF_SCAN_EXECUTOR:"+type(exc).__name__)
    def sync(self,state):
        r=self.inbox.read()
        if r is not None:
            state["scan"]=r.seq;state["times"]["scan"]=r.receive_s;state["scan_msg"]=r.msg
        return r
    def close(self):
        self.stop.set();self.thread.join(5.)
        joined=not self.thread.is_alive()
        if joined:
            self.executor.remove_node(self.node)
            joined=bool(self.executor.shutdown(timeout_sec=2.))
            self.node.destroy_node()
        row=self.inbox.summary()|dict(scope="OWNER_ISOLATED_SCAN_INPUT_NOT_MOTION_AUTHORITY" if self.owner else "CI_ISOLATED_SCAN_INPUT_NOT_MOTION_AUTHORITY",
            source_sha=self.source,run_id=self.run,thread_joined=joined,motion_authorization="NONE")
        p=self.out/"scan_ingress_receipt.json";p.write_text(json.dumps(row,indent=2,allow_nan=False)+"\n")
        return row
