"""MVP CI only: original StopMonitor Odom input, dedicated read-only ingress.

A's existing owning thread still applies EVERY received sample to the same
StopMonitor and raw witness. No latest-only overwrite, restamp or motion output.
"""
from collections import deque
import threading
import time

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

    def fault(self,reason):
        with self.lock:
            self.error=self.error or str(reason)

    def report_loss(self,count):
        with self.lock:
            self.lost+=int(count)
            if count:
                self.error=self.error or "MVP_STOP_ODOM_DDS_LOSS"

    def observe(self,msg,at):
        with self.lock:
            self.received+=1
            if self.error:return
            if len(self.rows)>=self.capacity:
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
                        pending=len(self.rows),max_depth=self.max_depth,reported_lost=self.lost,error=self.error)

class StopOdomIngress:
    def __init__(self):
        from rclpy import create_node
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.qos import qos_profile_sensor_data
        from rclpy.event_handler import SubscriptionEventCallbacks
        from nav_msgs.msg import Odometry
        self.inbox=OdomInbox()
        self.node=create_node("smartdish_mvp_stop_odom_ingress")
        self.executor=SingleThreadedExecutor()
        self.stop=threading.Event()
        self.thread=None
        try:
            self.sub=self.node.create_subscription(Odometry,"/odom",self.callback,
                qos_profile_sensor_data,event_callbacks=SubscriptionEventCallbacks(
                    message_lost=lambda e:self.inbox.report_loss(e.total_count_change)))
            if not self.executor.add_node(self.node):
                raise RuntimeError("MVP_STOP_ODOM_EXECUTOR_ADD")
            self.thread=threading.Thread(target=self.work,name="mvp-stop-odom",daemon=True)
            self.thread.start()
        except BaseException:
            self.executor.shutdown(timeout_sec=2.)
            self.node.destroy_node()
            raise

    def callback(self,msg):
        self.inbox.observe(msg,time.monotonic())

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
        return self.inbox.summary()|dict(thread_joined=joined,
            scope="MVP_CI_STOP_ODOM_INPUT_NOT_NEW_MOTION_AUTHORITY",
            receive_clock="ORIGINAL_CALLBACK_MONOTONIC",motion_authorization="NONE")
