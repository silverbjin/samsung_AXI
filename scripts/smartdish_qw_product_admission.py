"""Deterministic P3 successor request, separate from AI repair.
No motion, claim write, or publication authority; product owner owns admission.
"""
import argparse,json,math,re
from smartdish_qw_copilot_scope import REPO,BRANCH,PRODUCT_BRANCH,HEX,require,goal_first_frozen,HANDOFF_HOLD
from smartdish_qw_terminal import HASH,canonical,sha
from smartdish_qw_ci_collect import decode,read_api
from smartdish_qw_copilot_reconcile import PLAN,remote_bytes
from smartdish_qw_local_relay import head
PRODUCT_PLAN="docs/reports/smartdish/e/performance/QW_STAGE_STATE.json"
ORDER=("B1_LOADED","A1_EMPTY","A2_EMPTY","B2_LOADED")
FINGERPRINT={"host","renderer","packages","robot","world","bridge","params","map","localization","observer","rviz_fps","perf_profile","route_contract"}
TASK="P3_IDENTICAL_RETURN_ROUTE_EMPTY_LOADED"

def evaluate(plan,product,raw_receipt,product_pin,controller_pin,*,active_ci):
    require(all(type(x) is str and HEX.fullmatch(x) for x in (product_pin,controller_pin)),"PIN")
    require(plan["repository"]==REPO and plan["branch"]==BRANCH and plan["activation"] is False,"PLAN")
    n=product["next"];p=product["qw_to_return_payload_physics"]
    r=p["p3"]["route_runtime_release"];joined=r["joined_arms"]
    require(product["owner_acceptance"]=="HOLD" and product["goal_pass"] is False and
            p["product_acceptance"] is False and p["goal_rtf"]==.8 and
            set(p["frozen"])=={"ECM_SHUTDOWN_EXTENSION","640X480","RETAIN_ALL_SENSORS","SAFETY_CONTRACT"} and
            product["motion_authorization"]=="DELEGATED_DEV_OFF_ONLY_FINAL_OWNER_HOLD","PRODUCT_POLICY")
    if goal_first_frozen(plan,product):
        require(type(active_ci) is int and active_ci>=0,"CI_COUNT")
        result=dict(status=HANDOFF_HOLD,repo=REPO,product_sha=product_pin,controller_sha=controller_pin,
                    runtime_sha=r["source_sha"],reviewer_sha=r["reviewer_source_sha"],joined_count=len(joined),
                    next_status=n["status"],active_ci=active_ci,ai_calls=0,dispatch_authorized=False,
                    motion_authorized=False,product_acceptance=False)
        # P3 remains frozen. P4 authorization is a separate, read-only handoff.
        h4=plan.get("product_p4_handoff",{});p4=p.get("p4",{})
        auth="OWNER_APPROVED_P3_FREEZE_P4_TRANSITION_20261203"
        if (n.get("task")=="P4_SINGLE_FACTOR_OPTIMIZATION" and
            h4.get("owner_authorization")==p4.get("owner_authorization")==auth and
            p4.get("p3_formal_hold_preserved") is True and
            p["p3"].get("final_diagnostic",{}).get("formal_decision")=="HOLD_INCOMPLETE" and
            r.get("active_arm") is None and h4.get("baseline_sha")==p4.get("baseline_runtime")==r["source_sha"] and
            p4.get("product_acceptance") is False):
            release=p4.get("mppi_release",{});c=n.get("claim");d=release.get("dispatch",{})
            result.update(p3_frozen=True,p4_owner_authorized=True,p4_status=n["status"])
            if (type(c) is dict and c==release.get("active_claim") and
                c.get("scope")==release.get("scope")=="ONE_P4_GUI_AI_OFF_LOADED_REGRESSION" and
                c.get("source_sha")==release.get("source_sha")==release.get("reviewer_source_sha")==h4.get("runtime_sha") and
                c.get("factor")==release.get("factor")==h4.get("factor")=="MPPI_BATCH_1500" and
                c.get("baseline_sha")==h4.get("baseline_sha") and
                n.get("job") is not None and n["job"]==d.get("job") and
                c.get("id")==d.get("claim_id") and c.get("run_id")==d.get("run_id") and
                d.get("source_sha")==c.get("source_sha") and d.get("product_acceptance") is False):
                result.update(status="WAIT_P4_EXISTING_PRODUCT_CLAIM_TERMINAL_JOIN",p4_claim=c["id"],p4_run=c["run_id"],
                              p4_job=n["job"],p4_runtime_sha=c["source_sha"],retry_index=c.get("retry_index",0))
            else:
                result["status"]="HOLD_P4_PRODUCT_OWNER_HANDOFF_REFRESH_REQUIRED"
        return result
    h=plan["product_b1_handoff"]
    require(r["scope"]=="WSL2_GUI_AI_OFF_SIMULATION_DIAGNOSTIC_ONLY" and r["policy"]=="P3_ROUTE_ADMISSION_V2"
            and r["source_sha"]==h["runtime_sha"] and r["reviewer_source_sha"]==h["runtime_sha"]
            and r["ci"]["source_sha"]==h["runtime_sha"] and r["ci"]["conclusion"]=="success"
            and r["ci"]["artifact_sha_crc"]=="PASS" and r["product_acceptance"] is False and
            r["owner_acceptance"]=="HOLD" and r["goal_pass"] is False and r["order"]==list(ORDER),"RELEASE")
    require(type(raw_receipt) is bytes and sha(raw_receipt)==h["receipt_sha256"],"RECEIPT_HASH")
    b=decode(raw_receipt)
    require(1<=len(joined)<=4 and [x["arm"] for x in joined]==list(ORDER[:len(joined)])
            and len({x["run_id"] for x in joined})==len(joined)
            and len({x["goal_uuid"] for x in joined})==len(joined),"ARM_ORDER")
    first=joined[0]
    require(all(first.get(k)==v for k,v in b.items()) and first["reviewer_sha"]==h["reviewer_sha"]
            and first["full_review_receipt_sha256"]==h["receipt_sha256"]
            and b["source_sha"]==h["runtime_sha"] and b["run_id"]==h["run_id"]
            and b["archive_sha256"]==h["archive_sha256"],"B1_JOIN")
    closed=[x for x in r["completed_arms"] if x.get("run_id")==h["run_id"]]
    require(len(closed)==1 and closed[0]["claim_status"]=="CLOSED_FULL_RAW_JOIN"
            and closed[0]["claim"]["id"]==h["claim_id"],"B1_CLAIM")
    for x in joined:
        require(x["scope"]=="P3_INDEPENDENT_ROUTE_DIAGNOSTIC" and x["source_sha"]==h["runtime_sha"]
                and x["product_acceptance"] is False and x["goal_pass"] is False and x["ai_enabled"] is False
                and x["direct_velocity_commands"]==0 and set(x["fingerprint"])==FINGERPRINT
                and x["fingerprint"]==b["fingerprint"] and x["fingerprint"]["rviz_fps"]==10
                and x["fingerprint"]["perf_profile"]=="ACCEPT" and len(x["route"]["resampled"])==101
                and x["stop_review"]=="RAW_STOP_DWELL_REPLAY_PASS" and x["physical_review"]=="P3_ECM_ROUTE_PASS"
                and x["safety_review"]=="P3_SAFETY_CHAIN_PASS" and x["rtf"]["samples"]>=80
                and .95<=x["rtf"]["native_real_to_steady"]<=1.05
                and x["terminal_scope"] in ("CLEAN_DIAGNOSTIC","POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY"),"JOINED_ARM")
    require(type(active_ci) is int and active_ci>=0,"CI_COUNT")
    result=dict(repo=REPO,product_sha=product_pin,controller_sha=controller_pin,
                runtime_sha=h["runtime_sha"],reviewer_sha=h["reviewer_sha"],
                b1_receipt_sha256=h["receipt_sha256"],joined_count=len(joined),
                next_status=n["status"],active_ci=active_ci,ai_calls=0,
                dispatch_authorized=False,motion_authorized=False,product_acceptance=False)
    if n.get("claim") is not None or n.get("job") is not None or r["active_arm"] is not None:
        return result|dict(status="WAIT_EXISTING_PRODUCT_CLAIM")
    if active_ci:return result|dict(status="WAIT_ACTIVE_PRODUCT_CI")
    if len(joined)==4:return result|dict(status="READY_BAAB_COMPARISON_REQUEST")
    arm=ORDER[len(joined)]
    if n["task"]!=TASK or n.get("arm")!=arm or n.get("source_sha")!=h["runtime_sha"] or n["status"]!="READY_P3_"+arm+"_ADMISSION":
        return result|dict(status="HOLD_PRODUCT_STAGE_NOT_READY")
    request=dict(schema=1,repo=REPO,branch=PRODUCT_BRANCH,product_sha=product_pin,
                 runtime_sha=h["runtime_sha"],reviewer_sha=h["reviewer_sha"],arm=arm,
                 prior_receipt_sha256=h["receipt_sha256"],host=b["fingerprint"]["host"],
                 action="PRODUCT_OWNER_ADMISSION_REQUEST_ONLY",product_acceptance=False)
    return result|dict(status="READY_PRODUCT_OWNER_ADMISSION_REQUEST",request=request,
                       request_sha256=sha(canonical(request)),required=["FRESH_PRODUCT_HEAD_CAS","EXCLUSIVE_PRODUCT_CLAIM","APPROVED_LAUNCHER_OWNS_LOCK","LIVE_SAFETY","INDEPENDENT_RAW_JOIN"])

def inspect(get=read_api):
    a=head(get);p=decode(get("git/ref/heads/"+PRODUCT_BRANCH))["object"]["sha"]
    plan=decode(remote_bytes(PLAN,a,get));product=decode(remote_bytes(PRODUCT_PLAN,p,get))
    raw=b"" if goal_first_frozen(plan,product) else remote_bytes(plan["product_b1_handoff"]["receipt_path"],p,get)
    from urllib.parse import urlencode
    active=0
    for status in ("queued","in_progress","requested","waiting","pending"):
        active+=decode(get("actions/runs?"+urlencode(dict(branch=PRODUCT_BRANCH,status=status,per_page=100))))["total_count"]
    out=evaluate(plan,product,raw,p,a,active_ci=active)
    require(head(get)==a and decode(get("git/ref/heads/"+PRODUCT_BRANCH))["object"]["sha"]==p,"HEAD_DRIFT")
    return out

if __name__=="__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(inspect(),sort_keys=True))
