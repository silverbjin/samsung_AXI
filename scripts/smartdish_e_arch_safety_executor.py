"""One persistent single-threaded executor; unchanged callback and timeout contract."""
class PersistentSafetyExecutor:
    def __init__(self,node,factory=None):
        if factory is None:
            from rclpy.executors import SingleThreadedExecutor
            factory=SingleThreadedExecutor
        self.node=node
        self.executor=factory(context=node.context)
        self.closed=False
        try:
            if not self.executor.add_node(node):raise RuntimeError("ARCH_SAFETY_EXECUTOR_ADD")
        except BaseException:
            self.executor.shutdown(timeout_sec=2)
            raise
    def spin_once(self,timeout_sec=.02):
        if self.closed:raise RuntimeError("ARCH_SAFETY_EXECUTOR_CLOSED")
        self.executor.spin_once(timeout_sec=timeout_sec)
    def close(self):
        if self.closed:return
        self.closed=True
        try:self.executor.remove_node(self.node)
        finally:
            if not self.executor.shutdown(timeout_sec=2):
                raise RuntimeError("ARCH_SAFETY_EXECUTOR_SHUTDOWN")
