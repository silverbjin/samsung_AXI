#!/usr/bin/env python3
"""Actual Tk RecoveryView idle read-only fixture; no request or staff publisher."""
import json,signal,sys,time
from pathlib import Path
def main():
    mode=sys.argv[1];out=Path(sys.argv[2]);assert mode in ("BASELINE","PERSISTENT")
    import tkinter as tk,rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    from std_msgs.msg import String
    from ament_index_python.packages import get_package_share_directory
    from smartdish_service.product_recovery_ui import read_layout
    from smartdish_e_product_owner_off_ui import view_type
    from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
    from rclpy.signals import SignalHandlerOptions
    stop=False
    def halt(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,halt);signal.signal(signal.SIGTERM,halt)
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=Node("smartdish_qw02_readonly_ui")
    root=tk.Tk()
    def deny(*args):raise RuntimeError("QW02_READ_ONLY_NO_PUBLICATION")
    view=view_type()(root,read_layout(Path(get_package_share_directory("smartdish_service"))/"config/ui_layout.yaml"),deny,deny,False)
    root.title("SmartDish QW02 read-only UI diagnostic")
    root.protocol("WM_DELETE_WINDOW",halt)
    def status(m):view.on_status(json.loads(m.data))
    sub=node.create_subscription(String,"/collection/status",status,QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE))
    executor=PersistentSafetyExecutor(node) if mode=="PERSISTENT" else None
    n=spins=0;start=time.monotonic();cpu=time.process_time()
    try:
        while not stop:
            root.update();n+=1
            for _ in range(5):
                if executor:executor.spin_once(timeout_sec=0)
                else:rclpy.spin_once(node,timeout_sec=0)
                spins+=1
            time.sleep(.01)
    finally:
        result=dict(mode=mode,loops=n,spins=spins,wall_s=time.monotonic()-start,cpu_s=time.process_time()-cpu,scope="ACTUAL_TK_RECOVERY_VIEW_IDLE_READ_ONLY",request_publications=0,product_acceptance=False)
        out.write_text(json.dumps(result,indent=2)+"\n")
        if executor:executor.close()
        root.destroy();node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
