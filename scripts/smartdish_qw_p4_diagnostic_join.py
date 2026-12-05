"""Read-only P4 PA02 raw JOIN. No event envelope, claim, ACK or dispatch authority."""
import argparse,json,pathlib
from smartdish_qw_terminal import canonical,sha
from smartdish_qw_local_spool import file_sha,atomic_json
from smartdish_qw_copilot_scope import require,HEX

def evaluate(plan,product,summary,qa_bytes,execution_bytes,archive,product_pin,controller_pin):
    require(all(HEX.fullmatch(x) for x in (product_pin,controller_pin)),"PIN")
    require(plan["activation"] is False and product["owner_acceptance"]=="HOLD" and product["goal_pass"] is False,"POLICY")
    p=product["qw_to_return_payload_physics"]
    require(p["p3"]["final_diagnostic"]["formal_decision"]=="HOLD_INCOMPLETE" and p["p4"]["p3_formal_hold_preserved"] is True,"P3_FREEZE")
    require(product["next"]["claim"] is None and product["next"]["job"] is None,"ACTIVE_PRODUCT")
    require(p["p4"]["pa02_boundary_diagnostic"]==summary,"PRODUCT_SUMMARY")
    require(summary["scope"]=="ACTUAL_ISOLATED_INSTRUMENTED_NO_MOTION_DIAGNOSTIC_NOT_PRODUCT" and summary["product_motion"] is False and summary["product_acceptance"] is False,"SCOPE")
    require(sha(qa_bytes)==summary["receipt_sha256"] and sha(execution_bytes)==summary["execution_sha256"] and file_sha(archive)==summary["archive_sha256"],"RAW_HASH")
    qa=json.loads(qa_bytes);ex=json.loads(execution_bytes)
    counts=dict(expected=4096,attempted=4096,published=4096,callback=4096,committed=4096,accepted=4096)
    require(qa["counts"]==summary["counts"]==counts and qa["all_ordered_equal"] is True and qa["first_divergent_boundary"]=="NONE" and len(qa["per_topic"])==36,"COMPLETENESS")
    require(ex["source_pin"]==summary["source_pin"] and ex["exclusive_lock"] is True and ex["exit_code"]==0 and ex["execution_origin"]=="CHAT_TOOL_SENTINELX_DIAGNOSTIC","EXECUTION")
    require(summary["root_cause"]=="UNKNOWN" and summary["first_fault"]=="NOT_REPRODUCED" and summary["claim_id"] is None and summary["run_id"] is None,"ATTRIBUTION")
    require(summary["ai_calls"]==0 and summary["actual_event_driven_cycles"]==0,"CYCLE")
    return dict(status="PA02_ACTUAL_DIAGNOSTIC_RAW_JOIN_DIRECT_ONLY",product_pin=product_pin,controller_pin=controller_pin,source_pin=summary["source_pin"],archive_sha256=summary["archive_sha256"],receipt_sha256=summary["receipt_sha256"],execution_origin=ex["execution_origin"],counts=counts,root_cause="UNKNOWN",terminal_envelope="HOLD_SCOPE_AND_PREISSUED_IDENTITY_MISSING",ack=False,dispatch_authorized=False,actual_event_driven_cycles=0,actual_ai_repair_count=0,actual_product_local_qa=0,product_acceptance=False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("repo",type=pathlib.Path);ap.add_argument("raw",type=pathlib.Path);ap.add_argument("archive",type=pathlib.Path);ap.add_argument("product_pin");ap.add_argument("controller_pin");ap.add_argument("output",type=pathlib.Path);a=ap.parse_args()
    def read(p):return json.loads(p.read_text())
    product=read(a.repo/"docs/reports/smartdish/e/performance/QW_STAGE_STATE.json");plan=read(a.repo/"docs/plans/qw_copilot_continuation/PLAN_STATE.json")
    summary=read(a.repo/"docs/reports/smartdish/e/performance/evidence/p4_pa02_boundary/summary.json")
    result=evaluate(plan,product,summary,(a.raw/"independent_review.json").read_bytes(),(a.raw/"execution.json").read_bytes(),a.archive,a.product_pin,a.controller_pin)
    require(not a.output.exists(),"EXISTING_RECEIPT");atomic_json(a.output,result);print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
