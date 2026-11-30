"""Actual Owner Tk UI. No automatic start, threshold or staff approval."""
import json,os,time,sys,uuid
from pathlib import Path
from smartdish_e_product_owner_scope import require_owner,owner_request,fixture_mode,off_mode
def main():
    require_owner(os.environ["SMARTDISH_E_SOURCE_SHA"],os.environ["SMARTDISH_E_OWNER_PRODUCT_RUN"])
    if off_mode():
        if len(sys.argv)!=3 or sys.argv[2]!="--ai-off":raise RuntimeError("E_OWNER_OFF_UI_ARG")
        from smartdish_e_product_owner_off_ui import run
        return run(Path(sys.argv[1]))
    if len(sys.argv)!=2:raise RuntimeError("E_OWNER_ON_UI_ARG")
    import tkinter as tk
    import rclpy
    from rclpy.node import Node
    from rclpy.parameter_client import AsyncParameterClient
    from rclpy.qos import QoSProfile,ReliabilityPolicy
    from std_msgs.msg import String
    from sensor_msgs.msg import Image
    from ament_index_python.packages import get_package_share_directory
    from smartdish_service.product_recovery_ui import RecoveryView,read_layout
    from smartdish_service.product_recovery_thresholds import ThresholdTransaction
    from smartdish_service.product_admission import product_ai_on_authorized
    if not fixture_mode() and not product_ai_on_authorized(True,owner_gazebo_integration=True):raise RuntimeError("E_OWNER_UI_ADMISSION")
    out=Path(sys.argv[1]);rclpy.init();node=Node("smartdish_ui")
    root=tk.Tk();qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
    pubs={k:node.create_publisher(String,"/collection/"+k,qos) for k in ("request","staff_confirm")}
    txn=ThresholdTransaction(AsyncParameterClient(node,"/smartdish_stability_inference"));events=[]
    def record(event,body):
        events.append(dict(event=event,steady_s=time.monotonic(),body=body))
        (out/"ui_events.json").write_text(json.dumps(events,indent=2)+"\n")
    threshold_receipt=None
    def request_thresholds(values,done):
        nonlocal threshold_receipt
        threshold_receipt=None;txid=uuid.uuid4().hex
        record("threshold_set_requested",dict(transaction_id=txid,values=list(values)))
        def complete(ok,actual):
            nonlocal threshold_receipt
            record("threshold_set_get_result",dict(transaction_id=txid,requested=list(values),actual=actual,confirmed=ok is True))
            if ok and actual==values:threshold_receipt=dict(transaction_id=txid,values=list(actual))
            done(ok,actual)
        txn.request(values,complete)
    def send(topic,body):
        if topic=="request" and not owner_request(body):raise RuntimeError("E_OWNER_FIXED_SCENARIO")
        if topic=="request" and fixture_mode():
            if threshold_receipt is None:raise RuntimeError("E_UI_THRESHOLD_RECEIPT_MISSING")
            body=body|{"ui_threshold_receipt":threshold_receipt}
        record(topic,body);m=String();m.data=json.dumps(body,allow_nan=False);pubs[topic].publish(m)
    class OwnerView(RecoveryView):
        def refresh(self):
            super().refresh()
            self.ai_check.configure(state="disabled")
        def start(self):
            if not self.ai.get() or not self.threshold_confirmed or self.table_wait.get()!="10" or self.dropoff_wait.get()!="5":
                self.settings.set("Owner 인수: AI ON, C 기준 적용, 적재 10초 / 반납 5초 필요")
                return
            if fixture_mode() and (threshold_receipt is None or threshold_receipt["values"]!=[0.,0.]):
                self.settings.set("통합 검수 전용: C 실제 SET/GET 0.00 / 0.00 필요");return
            super().start()
    view=OwnerView(root,read_layout(Path(get_package_share_directory("smartdish_service"))/"config/ui_layout.yaml"),send,request_thresholds,True)
    if fixture_mode():
        root.title("SmartDish — SYNTHETIC MODEL / 통합 테스트 전용")
        import tkinter.ttk as ttk
        ttk.Label(root,text="테스트 모델: 고정 UNSTABLE 출력 · 실제 AI 품질 판단 아님").pack(side="top")
    def status(m):
        d=json.loads(m.data);view.on_status(d)
        if d.get("request_id")==view.request_id:record("status",d)
    node.create_subscription(String,"/collection/status",status,qos)
    node.create_subscription(String,"/collection/capture_result",lambda m:view.on_capture(json.loads(m.data)),qos)
    def frame(m):
        if view.frame_cache.add(m):view.render_preview()
    node.create_subscription(Image,"/smartdish/tray/image_raw",frame,qos)
    closed=False
    def close():
        nonlocal closed
        if view.request_id:view.staff("ABORT")
        else:closed=True
        record("operator_window_close",dict(state=view.state))
    root.protocol("WM_DELETE_WINDOW",close)
    result={"completed":False};threshold=False;preview=False
    deadline=time.monotonic()+700
    try:
        while time.monotonic()<deadline:
            root.update()
            for _ in range(5):rclpy.spin_once(node,timeout_sec=0)
            txn.poll()
            if view.threshold_confirmed and not threshold:
                record("threshold_set_get",dict(confirmed=True));threshold=True
            if view.state=="NEEDS_CONFIRMATION" and view.photo is not None and not preview:
                record("preview_ready",dict(capture_id=view.capture_id,text=view.preview_text.get()));preview=True
            if view.state=="COMPLETED":
                requests=[x for x in events if x["event"]=="request"]
                approvals=[x for x in events if x["event"]=="staff_confirm" and x["body"]["action"]=="APPROVE_CONTINUE"]
                result=dict(completed=True,started=len(requests)==1,staff_operator_click=len(approvals)==1,
                            preview=preview and view.photo is not None,threshold_set_get=threshold,automatic_click=False)
                break
            if closed or view.state in ("ERROR","ABORTED","SAFE_HOLD","SAFE_HOLD_UNVERIFIED","CANCELED"):
                result=dict(completed=False,state=view.state,details=view.details.get(),window_closed=closed);break
            time.sleep(.01)
    finally:
        (out/"ui_result.json").write_text(json.dumps(result,indent=2)+"\n")
        root.destroy();node.destroy_node();rclpy.shutdown()
    if not all(result.get(k) for k in ("completed","started","staff_operator_click","preview","threshold_set_get")):
        raise RuntimeError("E_OWNER_UI_NOT_COMPLETE:"+str(result))
if __name__=="__main__":main()
