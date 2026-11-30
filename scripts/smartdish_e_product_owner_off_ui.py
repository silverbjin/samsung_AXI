"""Manual Owner AI OFF UI, shared RecoveryView; no C client, image subscription,
automated start or approval. The entry verifies actual WSL2 identity first.
"""
import json,time
from pathlib import Path
from smartdish_e_product_owner_scope import owner_request

def result_for(events,state):
    requests=[x for x in events if x["event"]=="request"]
    started=len(requests)==1 and owner_request(requests[0]["body"],ai_enabled=False)
    return dict(completed=state=="COMPLETED" and started,started=started,ai_enabled=False,
        staff_test_click=False,staff_operator_click=False,automatic_click=False,threshold_set_get=False,preview=False)

def view_type():
    from smartdish_service.product_recovery_ui import RecoveryView
    class OwnerOffView(RecoveryView):
        def refresh(self):
            super().refresh()
            self.ai_check.configure(state="disabled")
        def start(self):
            if self.ai.get() or self.table_wait.get()!="10" or self.dropoff_wait.get()!="5":
                self.settings.set("Owner OFF: AI OFF / 적재 10초 / 반납 5초 필요");return
            super().start()
    return OwnerOffView

def run(out):
    import os
    from smartdish_e_product_owner_scope import require_owner,off_mode
    require_owner(os.environ["SMARTDISH_E_SOURCE_SHA"],os.environ["SMARTDISH_E_OWNER_PRODUCT_RUN"])
    if not off_mode():raise RuntimeError("E_OWNER_OFF_UI_SCOPE")
    import tkinter as tk
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    from std_msgs.msg import String
    from ament_index_python.packages import get_package_share_directory
    from smartdish_service.product_recovery_ui import read_layout
    out=Path(out);rclpy.init();node=Node("smartdish_ui")
    root=tk.Tk();qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
    pubs={k:node.create_publisher(String,"/collection/"+k,qos) for k in ("request","staff_confirm")}
    events=[]
    def record(event,body):
        events.append(dict(event=event,steady_s=time.monotonic(),body=body))
        (out/"ui_events.json").write_text(json.dumps(events,indent=2)+"\n")
    def send(topic,body):
        if topic=="request" and owner_request(body,ai_enabled=False):pass
        elif topic=="staff_confirm" and body.get("action")=="ABORT":pass
        else:raise RuntimeError("E_OWNER_OFF_UI_SEND_SCOPE")
        record(topic,body);m=String();m.data=json.dumps(body,allow_nan=False);pubs[topic].publish(m)
    def no_threshold(*args):raise RuntimeError("E_OWNER_OFF_NO_THRESHOLD")
    view=view_type()(root,read_layout(Path(get_package_share_directory("smartdish_service"))/"config/ui_layout.yaml"),send,no_threshold,False)
    root.title("SmartDish — Owner AI OFF 통합 검수")
    view.settings.set("AI OFF · 모델 미로드 · 수동 시작")
    def status(m):
        d=json.loads(m.data);view.on_status(d)
        if d.get("request_id")==view.request_id:record("status",d)
    sub=node.create_subscription(String,"/collection/status",status,qos)
    closed=False
    def close():
        nonlocal closed
        if view.request_id:view.staff("ABORT")
        else:closed=True
        record("operator_window_close",dict(state=view.state))
    root.protocol("WM_DELETE_WINDOW",close)
    result=result_for(events,view.state);deadline=time.monotonic()+700
    try:
        while time.monotonic()<deadline:
            root.update()
            for _ in range(5):rclpy.spin_once(node,timeout_sec=0)
            if view.state=="COMPLETED":
                result=result_for(events,view.state);break
            if closed or view.state in ("ERROR","ABORTED","SAFE_HOLD","SAFE_HOLD_UNVERIFIED","CANCELED"):
                result=result_for(events,view.state)|dict(state=view.state,window_closed=closed);break
            time.sleep(.01)
    finally:
        (out/"ui_result.json").write_text(json.dumps(result,indent=2)+"\n")
        root.destroy();node.destroy_node();rclpy.shutdown()
    if not result["completed"]:raise RuntimeError("E_OWNER_OFF_UI_NOT_COMPLETE:"+str(result))
