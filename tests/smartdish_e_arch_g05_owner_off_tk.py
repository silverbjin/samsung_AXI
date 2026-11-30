"""Actual Tk widgets with a fixture send callback; no DDS/Gazebo/Owner impersonation."""
import json,os,sys,tkinter as tk
from pathlib import Path
repo=Path(sys.argv[1]).resolve();out=Path(sys.argv[2])
sys.path[:0]=[str(repo/"scripts"),str(repo/"src/smartdish_service")]
from smartdish_e_product_owner_off_ui import view_type,result_for
from smartdish_e_product_owner_scope import owner_request
from smartdish_service.product_recovery_ui import read_layout
def need(v,c):
    if not v:raise RuntimeError(c)
root=tk.Tk();events=[]
def send(topic,body):events.append(dict(event=topic,body=body))
def no_threshold(*args):raise RuntimeError("OFF_THRESHOLD_CALLBACK")
try:
    view=view_type()(root,read_layout(repo/"src/smartdish_service/config/ui_layout.yaml"),send,no_threshold,False)
    root.update()
    need(not events and str(view.ai_check.cget("state"))=="disabled" and str(view.threshold_button.cget("state"))=="disabled","OFF_INITIAL")
    view.start_button.invoke();need(not events,"OFF_NOT_READY")
    view.select();view.start_button.invoke();need(not events,"OFF_READY_REQUIRED")
    view.on_status(dict(profile="OWNER_PRODUCT_RECOVERY",schema_version=2,state="IDLE",stack_id="fixture-stack"))
    root.update()
    view.ai.set(True);view.start();need(not events,"OFF_AI_FORCED_DENIED")
    view.ai.set(False);view.table_wait.set("11");view.start();need(not events,"OFF_WAIT_FIXED")
    view.table_wait.set("10");view.refresh();root.update()
    need(str(view.start_button.cget("state"))=="normal","OFF_START_ENABLED")
    # Only test code clicks this actual widget; production has no automatic click.
    view.start_button.invoke();root.update()
    need(len(events)==1 and owner_request(events[0]["body"],ai_enabled=False),"OFF_MANUAL_REQUEST")
    view.start_button.invoke();view.staff("APPROVE_CONTINUE")
    need(len(events)==1,"OFF_DUPLICATE_OR_APPROVAL")
    rid=events[0]["body"]["request_id"]
    view.on_status(dict(profile="OWNER_PRODUCT_RECOVERY",schema_version=2,state="COMPLETED",request_id=rid,stack_id="fixture-stack"))
    result=result_for(events,view.state)
    need(result["completed"] and result["started"] and result["automatic_click"] is False and result["ai_enabled"] is False,"OFF_COMPLETION")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(result="G05_ACTUAL_TK_OWNER_OFF_WIDGET_FIXTURE_PASS",scope="TK_WIDGET_FIXTURE_NOT_OWNER_DDS_OR_PHYSICS",
        source_sha=os.environ["G05_FUNCTIONAL_PIN"],validation_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
        request_count=len(events),model_loaded=False,manual_fixture_click=True,owner_actual="NOT_RUN",motion_authorization="NONE"),indent=2)+"\n")
    print("G05_ACTUAL_TK_OWNER_OFF_WIDGET_FIXTURE_PASS")
finally:root.destroy()
