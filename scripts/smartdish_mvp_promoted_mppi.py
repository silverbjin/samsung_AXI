"""Reuse approved MPPI1500 for a future integrated MVP configuration.
This is configuration preparation only. It does not create an execution release.
"""
import re
from smartdish_mvp_i2_mppi_profile import prepare, review, BASELINE_PARAMS, CANDIDATE_PARAMS

I2_SOURCE="34a27362e104d8c4b358b11e023f23012c19010d"
I2_ARCHIVE="c2918715b0baf5c2bcb8010353a6c0f5de369c355f8c3d7fd35cdce8891c7b11"
SCOPE="MVP_MANUALLY_PROMOTED_MPPI_CONFIGURATION_ONLY"
def need(ok,why):
    if not ok:raise ValueError("MVP_PROMOTED_MPPI_"+why)
def approval(ledger):
    p=ledger["integrated_profile"]
    m=p["i2_runtime_admission"]["manual_promotion"]
    need(ledger["goal_pass"] is False and ledger["owner_acceptance"]=="HOLD","LEDGER")
    need(p["mppi1500"]=="OWNER_MANUAL_PROMOTION_APPROVED_DEVELOPMENT_PROFILE_ONLY"
         and m["decision"]=="OWNER_APPROVED_MPPI1500"
         and m["source_sha"]==I2_SOURCE and m["archive_sha256"]==I2_ARCHIVE,"APPROVAL")
    need(m["historical_physical"]=="FAIL_TRAY_SUPPORT_STEP_UNPROVEN"
         and m["waived_gate"]=="I2_PROMOTION_ONLY_EVERY_1MS_POSITIVE_TRAY_SUPPORT"
         and m["runtime_safety_unchanged"] is True and m["full_product_qa_unchanged"] is True
         and m["owner_acceptance"]=="HOLD" and m["new_motion_authorized"] is False,"SCOPE")
    return dict(decision=m["decision"],source_sha=I2_SOURCE,archive_sha256=I2_ARCHIVE,
                historical_physical=m["historical_physical"],waived_gate=m["waived_gate"])
def prepare_promoted(base,recovery,ledger,source,run):
    a=approval(ledger)
    need(isinstance(source,str) and re.fullmatch("[a-f0-9]{40}",source) and source!=I2_SOURCE,"SOURCE")
    config,record=prepare(base,recovery,source,run)
    need(record["baseline_params"]==BASELINE_PARAMS and record["candidate_params"]==CANDIDATE_PARAMS,"PARAM_DRIFT")
    return config,dict(scope=SCOPE,approval=a,profile=record,product_acceptance=False,motion_authorization="NONE")
def review_promoted(config,recovery,ledger,record,source,run,actual):
    need(record["scope"]==SCOPE and record["approval"]==approval(ledger)
         and record["product_acceptance"] is False and record["motion_authorization"]=="NONE","RECEIPT")
    p=record["profile"]
    need(p["baseline_params"]==BASELINE_PARAMS and p["candidate_params"]==CANDIDATE_PARAMS,"PARAM_DRIFT")
    result=review(config,recovery,p,source,run,actual)
    return dict(scope=SCOPE,approval=record["approval"],configuration=result,product_acceptance=False,motion_authorization="NONE")
