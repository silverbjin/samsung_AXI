"""Independent event-driven UI evidence review, separate from product acceptance."""
import ast,json,math,sys
from pathlib import Path
from smartdish_qw02_product_rtf_join import review as product_review
POLICY="TK_FILE_EVENT_ROS_BLOCKING_EXECUTOR_V2"
POLLING_CPU=37.801691131999995
POLLING_WALL=218.04091700300341
def need(ok,code):
    if not ok:raise ValueError("EVENT_UI_"+code)
def review_metrics(metrics,events,result):
    need(metrics.get("policy")==POLICY,"POLICY")
    counts=("status_posted","status_delivered","status_pending","file_wakeups","rendered","duplicate_render_skips","events")
    need(all(type(metrics.get(k)) is int and metrics[k]>=0 for k in counts),"COUNTS")
    posted,delivered,pending,wakeups,rendered,skips,n=(metrics[k] for k in counts)
    need(posted==delivered+pending and 0<rendered<=delivered and 0<wakeups and rendered+skips<=delivered,"ACCOUNTING")
    need(n==len(events) and n>0,"JOURNAL_COUNT")
    ts=[e["steady_s"] for e in events]
    need(all(type(x) in (int,float) and math.isfinite(x) for x in ts) and all(a<=b for a,b in zip(ts,ts[1:])),"JOURNAL_ORDER")
    req=[e for e in events if e["event"]=="request"]
    need(len(req)==1 and req[0]["body"]["ai_enabled"] is False,"REQUEST")
    rid=req[0]["body"]["request_id"]
    statuses=[e for e in events if e["event"]=="status" and e["body"].get("request_id")==rid]
    need(len(statuses)>0 and len(statuses)<=delivered,"STATUS_COUNT")
    need(result.get("completed") is True and result.get("started") is True and result.get("ai_enabled") is False and not result.get("event_error"),"PRODUCT_UI_RESULT")
    states=[x["body"].get("state") for x in statuses]
    cursor=0
    for state in ("TO_TABLE","TO_RETURN","TO_HOME","COMPLETED"):
        need(state in states[cursor:],"MISSION_STATE_"+state)
        cursor=states.index(state,cursor)+1
    cpu,wall=(metrics.get(k) for k in ("cpu_s","wall_s"))
    need(all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in (cpu,wall)),"TIMING")
    return dict(policy=POLICY,posted=posted,delivered=delivered,pending_at_shutdown=pending,rendered=rendered,duplicate_skips=skips,render_skip_fraction=skips/(rendered+skips),file_wakeups=wakeups,events=n,matching_statuses=len(statuses),cpu_s=cpu,wall_s=wall,cpu_core_fraction=cpu/wall,historical_polling_core_fraction=POLLING_CPU/POLLING_WALL,normalized_cpu_delta=cpu/wall-POLLING_CPU/POLLING_WALL,comparison_scope="PRIOR_PARTIAL_MISSION_POLLING_VS_FULL_EVENT_UI_NOT_MATCHED_CAUSAL",product_acceptance=False)
def review(pin,run):
    product=product_review(pin,run)
    work=Path.home()/"samsung_AXI_e_product_recovery"/pin
    tree=ast.parse((work/"scripts/smartdish_e_product_owner_off_ui.py").read_text())
    calls=[ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call)]
    need(not any(isinstance(n,ast.While) for n in ast.walk(tree)) and not any(x in calls for x in ("root.update","time.sleep","executor.spin_once","rclpy.spin_once")) and all(x in calls for x in ("root.mainloop","root.createfilehandler","executor.spin")) and calls.count("root.after")==1,"SOURCE_POLLING")
    p=Path.home()/".local/state/smartdish-e-product"/pin/"runs"/run/"a04_live/session"
    events=json.loads((p/"ui_events.json").read_text())
    need(events==[json.loads(l) for l in (p/"ui_events.jsonl").read_text().splitlines()],"JOURNAL_PARITY")
    result=review_metrics(json.loads((p/"ui_loop_metrics.json").read_text()),events,json.loads((p/"ui_result.json").read_text()))
    return dict(product=product,event_ui=result,scope="ACTUAL_GUI_OFF_DIAGNOSTIC_METRICS_NOT_PRODUCT_ACCEPTANCE",goal_pass=False,product_acceptance=False)
if __name__=="__main__":print(json.dumps(review(*sys.argv[1:]),indent=2))
