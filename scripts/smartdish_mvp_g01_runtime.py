"""MVP G01 runtime wiring candidate; CI-only until independent live admission.
A owns the single trigger and capture receipt; D owns CAPTURING authority.
QW08 diagnostic observer/discovery are reused, not its automatic LOAD capture.
"""
import json
import time
from pathlib import Path
from smartdish_mvp_g01_camera import CapturePermit, overlay_candidate, need, FRONT_TOPICS
from smartdish_qw08_runtime import Phase, guard

FLAG = "SMARTDISH_E_MVP_PROFILE"
PROFILE = "MVP_LIGHT"
VERDICT = "E_MVP_G01_RUNTIME_CANDIDATE_NOT_ACCEPTANCE"

def requested(env, *, product, owner, p3, ci_fixture, container):
    value = env.get(FLAG)
    if value is None or value == "QA_FULL":
        return False
    need(value == PROFILE and product and owner is None and not p3 and not ci_fixture
         and container and env.get("CI") == "true" and env.get("GITHUB_ACTIONS") == "true"
         and env.get("GITHUB_REF_NAME") == "feat/smartdish-mvp-runtime-lightweight"
         and not env.get("WSL_DISTRO_NAME")
         and not any(env.get(k) for k in ("SMARTDISH_E_QW08_CAMERA_MODE",
              "SMARTDISH_E_ARCH_NEGATIVE_L2","SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE",
              "SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE","SMARTDISH_E_ARCH_PREACCEPT_L2")),
         "RUNTIME_SCOPE")
    return True

def apply_overlay(robot, bridge):
    data, rows, receipt = overlay_candidate(robot, bridge)
    original = robot.with_name("transfer_robot.mvp_qa_full.sdf")
    with original.open("xb") as f:
        f.write(robot.read_bytes())
    robot.write_bytes(data)
    bridge[:] = rows
    return receipt

class MVPPhase(Phase):
    def __init__(self, out, source, run, node, ai_off):
        super().__init__("TRIGGERED",out,source,run,node)
        self.ai_off = ai_off
        self.permit = CapturePermit("AI_OFF" if ai_off else "AI_ON_FIXTURE")
        self.pending = self.request = self.result = None
        self.runtime = self.authorize = self.store = self.result_pub = None
        self.trigger_count = 0

    def ready(self, physics):
        need(not any(self.node.count_publishers(t) for t in FRONT_TOPICS if t.startswith("/")),
             "FRONT_PUBLISHER_PRESENT")
        return super().ready(physics)

    def capture(self, *args):
        raise RuntimeError("MVP_G01_LEGACY_LOAD_TRIGGER_FORBIDDEN")

    def bind(self, runtime, authorize):
        from std_msgs.msg import String
        from rclpy.qos import QoSProfile, ReliabilityPolicy
        from smartdish_robot.product_capture import CaptureStore
        from smartdish_robot.product_contract import parse_capture
        self.runtime, self.authorize = runtime, authorize
        if not self.ai_off:
            qos = QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
            self.store = CaptureStore(runtime.root/"captures",runtime.transfer.journal)
            self.result_pub = self.node.create_publisher(String,"/collection/capture_result",qos)
            self.String = String
            self.sub = self.node.create_subscription(String,"/collection/capture_request",
                lambda m:self.enqueue(parse_capture(m.data)),qos)

    def enqueue(self, req):
        need(not self.ai_off,"OFF_CAPTURE_FORBIDDEN")
        if self.request is not None:
            need(req == self.request,"CAPTURE_REQUEST_CONFLICT")
            return
        self.request = dict(req)
        self.pending = self.request

    def monitor(self):
        need(self.observer.error is None and self.observer.lost == 0,"OBSERVER_FAULT")
        need(len(self.observer.frames) <= self.trigger_count and
             len(self.runtime.physics.cache.frames) <= self.trigger_count,"UNSOLICITED_OR_EXTRA_FRAME")

    @staticmethod
    def _guard(runtime,rid):
        if getattr(runtime.physics,"odom_ingress",None) is not None:runtime.physics.sync_odom()
        guard(runtime,rid)

    def tick(self):
        self.monitor()
        if self.pending is None:
            return
        runtime, req = self.runtime, self.pending
        need(runtime.armed and runtime.current_request_id == req["request_id"],"RUNTIME_REQUEST")
        self._guard(runtime,req["request_id"])
        if self.permit.identity is None:
            remaining = self.authorize(req)
            need(type(remaining) in (int,float) and 0 < remaining <= 5.,"D_CAPTURE_AUTHORITY")
            need(self.ready(runtime.physics),"TRIGGER_NOT_READY")
            ack,_ = runtime.transfer.journal.load_receipt(req["request_id"],req["stack_id"],req["transfer_id"])
            self._guard(runtime,req["request_id"])
            now=time.monotonic()
            ident=self.permit.reserve(runtime,ack,req,phase="CAPTURING",sim_ns=runtime.clock[-1],
                                       now=now,deadline=now+remaining)
            need(ident is not None and self.store.reserve(req) is None,"CAPTURE_RESERVATION")
            with (self.out/"mvp_trigger.json").open("x") as f:
                json.dump(dict(ident,source_sha=self.source,run_id=self.run),f,indent=2)
            self._guard(runtime,req["request_id"])
            need(self.authorize(req)>0 and time.monotonic()<self.permit.deadline,"TRIGGER_DEADLINE")
            self._guard(runtime,req["request_id"])
            self.trigger_count=1
            self.pub.publish(self.Bool(data=True))
            return
        now=time.monotonic()
        need(now<self.permit.deadline and self.authorize(req)>0,"CAPTURE_DEADLINE")
        need(self.observer.ready(),"OBSERVER_NOT_READY")
        frame=runtime.physics.cache.select(self.permit.trigger_sim_ns,now)
        if frame is None or frame.stamp_ns not in self.observer.frames:
            return
        self._guard(runtime,req["request_id"])
        self.permit.verify_frame(runtime,frame,independent_sha256=self.observer.frames[frame.stamp_ns],now=now)
        result=self.store.complete(req,frame,now)
        self._guard(runtime,req["request_id"])
        need(self.authorize(req)>0 and time.monotonic()<self.permit.deadline,"CAPTURE_ACK_DEADLINE")
        self._guard(runtime,req["request_id"])
        need(time.monotonic()<self.permit.deadline,"CAPTURE_ACK_DEADLINE")
        m=self.String();m.data=json.dumps(result,sort_keys=True,allow_nan=False)
        runtime.event("capture_result",result)
        self.result_pub.publish(m)
        self.result=result;self.pending=None

    def finish_mission(self):
        self.monitor()
        expected=0 if self.ai_off else 1
        need(self.trigger_count==len(self.observer.frames)==len(self.runtime.physics.cache.frames)==expected
             and (self.result is None if self.ai_off else self.permit.completed and self.result is not None),
             "MISSION_CAMERA_COUNTS")
        return dict(profile=PROFILE,trigger_count=self.trigger_count,dds_frames=len(self.observer.frames),
                    packed_rgb_bytes=0 if self.ai_off else 921600,native_gz_quiet="NOT_VERIFIED",
                    product_acceptance=False)

    def close(self):
        result=super().close()
        result.update(trigger_count=self.trigger_count,profile=PROFILE)
        need(result["reported_lost"]==0 and result["error"] is None and result["frames"]<=self.trigger_count,
             "TERMINAL_CAMERA_OBSERVATION")
        return result
