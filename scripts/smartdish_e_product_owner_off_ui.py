"""Manual Owner AI OFF UI, shared RecoveryView; no C client, image subscription,
automated start by default. Explicit delegated OFF development scope only; never final acceptance.
"""
import json,time
from pathlib import Path
from smartdish_e_product_owner_scope import owner_request

def result_for(events,state,delegated=False):
    requests=[x for x in events if x["event"]=="request"]
    started=len(requests)==1 and owner_request(requests[0]["body"],ai_enabled=False)
    return dict(completed=state=="COMPLETED" and started,started=started,ai_enabled=False,
        staff_test_click=False,staff_operator_click=False,automatic_click=delegated and started,threshold_set_get=False,preview=False,
        operator_scope="SENTINELX_DEV_OFF" if delegated else "MANUAL_OWNER",owner_acceptance="REVIEW_REQUIRED")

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
    delegated_profile=None
    flag=os.environ.get("SMARTDISH_E_SENTINELX_DEV_OFF","0")
    delegated=flag=="1"
    if flag not in ("0","1"):raise RuntimeError("E_SENTINELX_DEV_OFF_SCOPE")
    if delegated:
        import socket
        required=("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER","SMARTDISH_E_RTF05_OFFLINE_TF","SMARTDISH_E_RTF06_TF_INGRESS","SMARTDISH_E_RTF07_PASSIVE_RVIZ")
        if os.geteuid()==0 or socket.gethostname().lower()!="desktop-edhhfag" or any(os.environ.get(k)!="1" for k in required) or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
            raise RuntimeError("E_SENTINELX_DEV_OFF_SCOPE")
        from smartdish_e_sentinelx_off_profile import profile
        delegated_profile=profile(os.environ)
        from smartdish_e_arch_request_transport import snapshot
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
    from smartdish_e_qw02_ui_journal import UiJournal
    from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
    journal=UiJournal(out)
    events=journal.events
    record=journal.record
    def send(topic,body):
        if topic=="request" and owner_request(body,ai_enabled=False):
            if delegated:
                gate=snapshot(node,pubs["request"],require_shadow=True)
                record("request_transport_at_publish",gate)
                if not gate["ready"]:raise RuntimeError("E_SENTINELX_DEV_OFF_REQUEST_TRANSPORT")
        elif topic=="staff_confirm" and body.get("action")=="ABORT":pass
        else:raise RuntimeError("E_OWNER_OFF_UI_SEND_SCOPE")
        record(topic,body);m=String();m.data=json.dumps(body,allow_nan=False);pubs[topic].publish(m)
    def no_threshold(*args):raise RuntimeError("E_OWNER_OFF_NO_THRESHOLD")
    view=view_type()(root,read_layout(Path(get_package_share_directory("smartdish_service"))/"config/ui_layout.yaml"),send,no_threshold,False)
    root.title("SmartDish — Owner AI OFF 통합 검수")
    view.settings.set("AI OFF · 모델 미로드 · SentinelX 개발 검수" if delegated else "AI OFF · 모델 미로드 · 수동 시작")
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
    result=result_for(events,view.state,delegated);deadline=time.monotonic()+700
    invoked=False
    executor=None
    loops=spins=0;start=time.monotonic();cpu=time.process_time()
    try:
        executor=PersistentSafetyExecutor(node)
        while time.monotonic()<deadline:
            root.update();loops+=1
            for _ in range(5):
                executor.spin_once(timeout_sec=0);spins+=1
            if delegated and not invoked and not view.request_id and view.ready and view.state=="IDLE":
                view.select()
                if str(view.start_button.cget("state"))=="normal":
                    gate=snapshot(node,pubs["request"],require_shadow=True)
                    if gate["ready"]:
                        record("sentinelx_dev_off_start",dict(scope="SENTINELX_DEV_OFF",source_sha=os.environ["SMARTDISH_E_SOURCE_SHA"],run_id=os.environ["SMARTDISH_E_OWNER_PRODUCT_RUN"],table_id="T03",ai_enabled=False,owner_acceptance="HOLD",transport=gate,execution_profile=delegated_profile))
                        invoked=True
                        view.start_button.invoke()
                        if not view.request_id:raise RuntimeError("E_SENTINELX_DEV_OFF_START_MISSING")
            if view.state=="COMPLETED":
                result=result_for(events,view.state,delegated);break
            if closed or view.state in ("ERROR","ABORTED","SAFE_HOLD","SAFE_HOLD_UNVERIFIED","CANCELED"):
                result=result_for(events,view.state,delegated)|dict(state=view.state,window_closed=closed);break
            time.sleep(.01)
    finally:
        try:
            journal.close()
            (out/"ui_loop_metrics.json").write_text(json.dumps(dict(policy="PERSISTENT_EXECUTOR_APPEND_JOURNAL_V1",loops=loops,spins=spins,wall_s=time.monotonic()-start,cpu_s=time.process_time()-cpu,events=len(events)),indent=2)+"\n")
            (out/"ui_result.json").write_text(json.dumps(result,indent=2)+"\n")
        finally:
            try:
                if executor is not None:executor.close()
            finally:
                try:root.destroy()
                finally:
                    try:node.destroy_node()
                    finally:rclpy.shutdown()
    if not result["completed"]:raise RuntimeError("E_OWNER_OFF_UI_NOT_COMPLETE:"+str(result))
