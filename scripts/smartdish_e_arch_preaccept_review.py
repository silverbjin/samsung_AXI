"""Read-only historical gap audit; current observer starts accepted-bound.
No pre-accept safety PASS or motion permission is issued.
"""
import argparse,json,tempfile
from pathlib import Path
def need(ok,code):
    if not ok:raise ValueError(code)
def rows(p):return [json.loads(x) for x in p.open()]
def audit(root,source,run):
    p=Path(root)/"session";e=json.loads((p/"evidence.json").read_text())
    need(e["source_sha"]==source and str(e["run_id"])==run and e["verdict"]=="PASS","PREACCEPT_SOURCE")
    nav=rows(p/"raw_stop/nav_events.jsonl")
    a=rows(p/"product_receipts/a_runtime_events.jsonl")
    h=rows(p/"architecture_shadow/health_received.jsonl")
    accepted=[x for x in nav if x["kind"]=="accepted"]
    need(len(accepted)==3,"PREACCEPT_GOAL_COUNT")
    out=[]
    for x in accepted:
        d=[v for v in a if v["event"]=="GOAL_DISPATCHED_AFTER_READY" and all(v["body"][k]==x[k] for k in ("request_id","leg"))]
        p=[v for v in a if v["event"]=="GOAL_PENDING_READY" and all(v["body"][k]==x[k] for k in ("request_id","leg"))]
        hb=[v for v in h if v["row"]["identity"]["goal_uuid"]==x["goal_uuid"]]
        need(len(d)==len(p)==1 and hb,"PREACCEPT_EVENT_COVERAGE")
        send=round(d[0]["steady_s"]*1e9);accept=x["steady_ns"];first=hb[0]
        need(round(p[0]["steady_s"]*1e9)<=send<=accept<=first["row"]["steady_ns"]<=first["received_ns"],"PREACCEPT_ORDER")
        need(all(first["row"]["identity"][k]==x[k] for k in ("source_sha","run_id","request_id","leg","goal_uuid")),"PREACCEPT_IDENTITY")
        out.append(dict(leg=x["leg"],goal_uuid=x["goal_uuid"],dispatch_event_ns=send,accepted_ns=accept,first_sample_ns=first["row"]["steady_ns"],
            first_receive_ns=first["received_ns"],dispatch_event_to_accept_ms=(accept-send)/1e6,accept_to_first_receive_ms=(first["received_ns"]-accept)/1e6,
            dispatch_event_to_first_receive_ms=(first["received_ns"]-send)/1e6))
    return dict(source_sha=source,run_id=run,result="PREACCEPT_BOUNDARY_GAP_MEASURED",legs=out,
        scope="HISTORICAL_DIAGNOSTIC_NOT_PREACCEPT_SAFETY_PASS",dispatch_event_note="A event after actual send, not exact send timestamp",
        existing_live_guard="UNCHANGED",pre_accept_safety="NOT_PROVEN",motion_authorization="NONE")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,receipt=intake(a.tar,a.sidecar,d);r=audit(root,a.source_sha,a.run_id)|receipt
    a.out.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
