"""MVP CI only: original StopMonitor Odom input, dedicated read-only ingress.

A's existing owning thread still applies EVERY received sample to the same
StopMonitor and raw witness. No latest-only overwrite, restamp or motion output.
"""
from collections import deque
import threading
import time
from pathlib import Path

class OdomInbox:
    def __init__(self,capacity=256):
        if type(capacity) is not int or not 1<=capacity<=4096:
            raise ValueError("MVP_STOP_ODOM_CAPACITY")
        self.capacity=capacity
        self.lock=threading.Lock()
        self.rows=deque()
        self.error=None
        self.received=0
        self.drained=0
        self.max_depth=0
        self.lost=0
        # Distinct callback accounting; never treat post-fault rejection as DDS loss.
        self.discarded_after_fault=0
        self.overflow_rejected=0
        self.last_receive_steady_ns=None
        self.first_loss_event=None
        self.loss_event_count=0

    def fault(self,reason):
        with self.lock:
            self.error=self.error or str(reason)

    def report_loss(self,count,total_count=None,steady_ns=None):
        # Timestamp the original RMW event callback, not the later owner fault.
        at=time.monotonic_ns() if steady_ns is None else steady_ns
        with self.lock:
            self.lost+=int(count)
            if count:
                self.loss_event_count+=1
                if self.first_loss_event is None:
                    self.first_loss_event=dict(
                        steady_ns=at,total_count=total_count,total_count_change=int(count),
                        received=self.received,drained=self.drained,pending=len(self.rows),
                        previous_error=self.error,last_receive_steady_ns=self.last_receive_steady_ns)
                self.error=self.error or "MVP_STOP_ODOM_DDS_LOSS"

    def observe(self,msg,at):
        with self.lock:
            self.received+=1
            self.last_receive_steady_ns=int(at*1e9)
            if self.error:
                self.discarded_after_fault+=1
                return
            if len(self.rows)>=self.capacity:
                self.overflow_rejected+=1
                self.error="MVP_STOP_ODOM_OVERFLOW"
                return
            # Message owned by this subscription; no other writer.
            self.rows.append((msg,at))
            self.max_depth=max(self.max_depth,len(self.rows))

    def take(self):
        with self.lock:
            if self.error:raise RuntimeError(self.error)
            rows=tuple(self.rows)
            self.rows.clear()
            self.drained+=len(rows)
            return rows

    def summary(self):
        with self.lock:
            return dict(capacity=self.capacity,received=self.received,drained=self.drained,
                        pending=len(self.rows),max_depth=self.max_depth,reported_lost=self.lost,error=self.error,
                        discarded_after_fault=self.discarded_after_fault,overflow_rejected=self.overflow_rejected,
                        loss_event_count=self.loss_event_count,
                        first_loss_event=None if self.first_loss_event is None else dict(self.first_loss_event),
                        callback_accounting_exact=self.received==self.drained+len(self.rows)+self.discarded_after_fault+self.overflow_rejected)

class OdomBoundaryTrace:
    """Opt-in bounded evidence; no new subscriber or authority."""
    def __init__(self,stride=32,limit=128):
        self.stride=stride;self.samples=deque(maxlen=limit)
        self.pending_take=None;self.last=None;self.first_loss=None
        self.takes=0;self.callbacks=0;self.unmatched=0;self.sample_overwritten=0
        self.max_take_wall_ns=0;self.max_take_to_callback_ns=0;self.trace_cpu_ns=0

    def taken(self,begin,end):
        self.takes+=1
        if self.pending_take is not None:self.unmatched+=1
        self.pending_take=(begin,end)
        self.max_take_wall_ns=max(self.max_take_wall_ns,end-begin)

    def callback(self,info,at):
        cpu=time.thread_time_ns()
        self.callbacks+=1
        pending=self.pending_take;self.pending_take=None
        if pending is None:self.unmatched+=1
        else:self.max_take_to_callback_ns=max(self.max_take_to_callback_ns,at-pending[1])
        def raw(key):
            v=info.get(key) if isinstance(info,dict) else None
            return v if type(v) is int and 0<=v<2**64-1 else None
        row=dict(callback_index=self.callbacks,callback_steady_ns=at,
            take_begin_steady_ns=pending[0] if pending else None,
            take_end_steady_ns=pending[1] if pending else None,
            rmw_source_timestamp=raw("source_timestamp"),rmw_received_timestamp=raw("received_timestamp"),
            publication_sequence_number=raw("publication_sequence_number"),
            reception_sequence_number=raw("reception_sequence_number"))
        self.last=row
        if self.callbacks==1 or self.callbacks%self.stride==0:
            try:
                v=Path("/proc/thread-self/schedstat").read_text().split()
                row=dict(row,thread_schedstat=[int(x) for x in v] if len(v)==3 else None)
            except (OSError,ValueError):row=dict(row,thread_schedstat=None)
            if len(self.samples)==self.samples.maxlen:self.sample_overwritten+=1
            self.samples.append(row)
        self.trace_cpu_ns+=time.thread_time_ns()-cpu

    def lost(self):
        if self.first_loss is None:self.first_loss=dict(last_callback=self.last)

    def summary(self):
        return dict(scope="JAZZY_DEDICATED_STOP_EXECUTOR_TAKE_AND_CALLBACK",
            publisher_gid="NOT_EXPOSED_BY_INSTALLED_RCLPY_MESSAGE_INFO",
            rmw_timestamp_clock="RAW_RMW_FIELD_NOT_MONOTONIC_CONVERTED",
            sequence_scope="NOT_RTPS_JOIN_WITHOUT_PUBLISHER_ID",
            takes=self.takes,callbacks=self.callbacks,unmatched=self.unmatched,
            pending_take=self.pending_take,max_take_wall_ns=self.max_take_wall_ns,
            max_take_to_callback_ns=self.max_take_to_callback_ns,first_loss=self.first_loss,
            last=self.last,samples=list(self.samples),sample_overwritten=self.sample_overwritten,
            trace_cpu_ns=self.trace_cpu_ns)

def stop_ingress_qos(reliable=False,history_depth=None):
    from rclpy.qos import QoSProfile,ReliabilityPolicy,qos_profile_sensor_data
    q=qos_profile_sensor_data
    depth=q.depth if history_depth is None else history_depth
    if type(depth) is not int or depth not in (q.depth,32) or (depth!=q.depth and not reliable):raise ValueError("STOP_ODOM_HISTORY_DEPTH")
    if not reliable:return q
    # P00 D05: bounded reader history only; original FIFO and all fail-closed checks unchanged.
    return QoSProfile(history=q.history,depth=depth,reliability=ReliabilityPolicy.RELIABLE,
        durability=q.durability,lifespan=q.lifespan,deadline=q.deadline,
        liveliness=q.liveliness,liveliness_lease_duration=q.liveliness_lease_duration,
        avoid_ros_namespace_conventions=q.avoid_ros_namespace_conventions)

def check_stop_ingress_fault(physical):
    # Preserve existing exact cancellation path; the outer session owns terminal handling.
    if getattr(physical,"odom_ingress",None) is not None and physical.callback_error:
        raise RuntimeError("E_STOP_INGRESS_LATCHED:"+str(physical.callback_error))

class StopOdomIngress:
    def __init__(self,diagnostics=False,reliable=False,history_depth=None):
        from rclpy import create_node
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.event_handler import SubscriptionEventCallbacks
        from nav_msgs.msg import Odometry
        if reliable and not diagnostics:raise ValueError("D02_DIAGNOSTIC_REQUIRED")
        self.reliable=reliable
        qos=stop_ingress_qos(reliable,history_depth)
        self.history_depth=qos.depth
        self.inbox=OdomInbox()
        self.node=create_node("smartdish_mvp_stop_odom_ingress")
        self.boundary=OdomBoundaryTrace() if diagnostics else None
        if diagnostics:
            boundary=self.boundary
            # Jazzy private take hook: diagnostic executor only, delegates unchanged.
            class DiagnosticExecutor(SingleThreadedExecutor):
                def _take_subscription(self,sub):
                    begin=time.monotonic_ns()
                    result=super()._take_subscription(sub)
                    end=time.monotonic_ns()
                    if result is not None:boundary.taken(begin,end)
                    return result
            self.executor=DiagnosticExecutor()
        else:self.executor=SingleThreadedExecutor()
        self.stop=threading.Event()
        self.thread=None
        try:
            self.sub=self.node.create_subscription(Odometry,"/odom",self.diagnostic_callback if diagnostics else self.callback,
                qos,event_callbacks=SubscriptionEventCallbacks(
                    message_lost=self.on_message_lost))
            if not self.executor.add_node(self.node):
                raise RuntimeError("MVP_STOP_ODOM_EXECUTOR_ADD")
            self.thread=threading.Thread(target=self.work,name="mvp-stop-odom",daemon=True)
            self.thread.start()
        except BaseException:
            self.executor.shutdown(timeout_sec=2.)
            self.node.destroy_node()
            raise

    def on_message_lost(self,event):
        at=time.monotonic_ns()
        self.inbox.report_loss(event.total_count_change,event.total_count,at)
        if self.boundary is not None and event.total_count_change:self.boundary.lost()

    def callback(self,msg):
        self.inbox.observe(msg,time.monotonic())

    def diagnostic_callback(self,msg,info):
        at=time.monotonic_ns()
        self.inbox.observe(msg,at/1e9)
        self.boundary.callback(info,at)

    def work(self):
        try:
            while not self.stop.is_set():
                self.executor.spin_once(timeout_sec=.02)
        except BaseException as exc:
            self.inbox.fault("MVP_STOP_ODOM_EXECUTOR:"+type(exc).__name__)

    def take(self):
        if self.thread is None or not self.thread.is_alive():
            self.inbox.fault("MVP_STOP_ODOM_THREAD_DEAD")
        return self.inbox.take()

    def close(self):
        self.stop.set()
        self.thread.join(5.)
        joined=not self.thread.is_alive()
        if joined:
            self.executor.remove_node(self.node)
            joined=bool(self.executor.shutdown(timeout_sec=2.))
            if joined:self.node.destroy_node()
        receipt=self.inbox.summary()|dict(thread_joined=joined,
            scope="MVP_CI_STOP_ODOM_INPUT_NOT_NEW_MOTION_AUTHORITY",
            receive_clock="ORIGINAL_CALLBACK_MONOTONIC",motion_authorization="NONE",
            requested_reliability="RELIABLE" if self.reliable else "BEST_EFFORT",requested_history_depth=self.history_depth)
        if self.boundary is not None:receipt["dds_boundary"]=self.boundary.summary() if joined else {"error":"THREAD_NOT_JOINED"}
        return receipt
