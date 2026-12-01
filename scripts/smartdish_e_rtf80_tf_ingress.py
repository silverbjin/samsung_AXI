"""Dedicated TF ingress candidate. Preserve Jazzy TransformListener QoS and stamps."""
import json
import threading
from pathlib import Path

class IsolatedTFIngress:
    def __init__(self, buffer, *, node_name="smartdish_e_tf_ingress"):
        from rclpy import create_node
        from rclpy.executors import SingleThreadedExecutor
        from tf2_ros import TransformListener
        self.node = create_node(node_name)
        self.executor = SingleThreadedExecutor()
        self.stop = threading.Event()
        self.error = None
        self.listener = None
        try:
            self.listener = TransformListener(buffer, self.node, spin_thread=False)
            if not self.executor.add_node(self.node):
                raise RuntimeError("TF_INGRESS_EXECUTOR_ADD")
            self.thread = threading.Thread(target=self._work, daemon=True)
            self.thread.start()
        except BaseException:
            self.executor.shutdown(timeout_sec=2.)
            self.node.destroy_node()
            raise

    def _work(self):
        try:
            while not self.stop.is_set():
                self.executor.spin_once(timeout_sec=.02)
        except BaseException as exc:
            self.error = type(exc).__name__

    def check(self):
        if self.error or not self.thread.is_alive():
            raise RuntimeError("TF_INGRESS_FAILED:" + str(self.error))

    def close(self):
        self.stop.set()
        self.thread.join(5.)
        joined = not self.thread.is_alive()
        if joined:
            self.executor.remove_node(self.node)
            joined = bool(self.executor.shutdown(timeout_sec=2.))
            self.listener.unregister()
            self.node.destroy_node()
        return dict(thread_joined=joined, error=self.error,
                    motion_authorization="NONE",
                    scope="TF_INGRESS_CANDIDATE_NOT_PRODUCT_AUTHORITY")
