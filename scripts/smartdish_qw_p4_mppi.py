"""P4 single-factor MPPI regression; reuses the existing guarded route machinery."""
import argparse,copy,hashlib,json,math,re
from pathlib import Path
from smartdish_qw06_profile_candidate import candidate,verify
from smartdish_qw_to_return_p3_gate import geometry_match,FINGERPRINT_KEYS
BASELINE="7ad6a887ebcc5717909bbda1ab20af732fc7d6c6"
FROZEN_HEAD="a04867ac78384c0b1089b2828b4cce6d6e57a671"
BASELINE_RUN="20261203T065106Z-300006"
BASELINE_PARAMS="424a1e15861feb460e773884929cbe5c5cd0050748e283c74c4ed9e13227722b"
BASELINE_RECEIPT_SHA="9d60c6452f139a2479ac29b6c25df8e4d29b949c2e1bb72cf936823ec481e148"
FACTOR="MPPI_BATCH_1500"
FLAG="SMARTDISH_QW_P4_FACTOR"
TASK="P4_SINGLE_FACTOR_OPTIMIZATION"
ARM="B1_LOADED" # internal transport label, not a new P3 experiment
SCOPE="ONE_P4_GUI_AI_OFF_LOADED_REGRESSION"
WINDOWS=("TO_TABLE","TO_RETURN","TO_HOME","ALL_ACTIVE")
def need(ok,code):
    if not ok:raise ValueError("P4_"+code)
def requested(env):
    v=env.get(FLAG)
    if v is not None:
        need(v==FACTOR and env.get("SMARTDISH_QW_P3_PHASE")=="ROUTE"
             and env.get("SMARTDISH_QW_P3_ARM")==ARM
             and re.fullmatch("[0-9a-f]{40}",env.get("SMARTDISH_QW_P3_RELEASE_JOIN","")) is not None,"SCOPE")
    return v
def verify_diff(paths):
    allowed={"scripts/smartdish_qw_p4_mppi.py","scripts/smartdish_qw_to_return_p3_runtime.py",
             "scripts/smartdish_a04_no_goal.py","scripts/smartdish_qw_to_return_p3_review.py",
             "scripts/smartdish_qw_qualification.py","tests/test_smartdish_qw_p4_mppi.py",
             ".github/smartdish/qw_qualification/request.json"}
    need(all(p in allowed or p.startswith("docs/") for p in paths),"MIXED_RUNTIME_FACTOR")
    return True
def release_claim(ledger,frozen,owner,arm):
    z=ledger["qw_to_return_payload_physics"];old=frozen["qw_to_return_payload_physics"]
    p=z["p4"];r=p["mppi_release"];c=ledger["next"]["claim"];ci=r["ci"]
    need(ledger["next"]["task"]==TASK and ledger["next"]["status"]=="P4_MPPI_ARM_CLAIMED"
         and ledger["next"].get("job") is None and arm==ARM
         and ledger["goal_pass"] is False and ledger["owner_acceptance"]=="HOLD"
         and ledger["motion_authorization"]=="DELEGATED_DEV_OFF_ONLY_FINAL_OWNER_HOLD"
         and z["product_acceptance"] is False and z["goal_rtf"]==.8
         and set(z["frozen"])==set(old["frozen"]) and z["p3"]==old["p3"]
         and p["owner_authorization"]=="OWNER_APPROVED_P3_FREEZE_P4_TRANSITION_20261203"
         and p["p3_formal_hold_preserved"] is True and p["baseline_runtime"]==BASELINE
         and z["p3"]["route_runtime_release"]["active_arm"] is None
         and z["p3"]["final_diagnostic"]["formal_decision"]=="HOLD_INCOMPLETE","RELEASE_POLICY")
    need(r["scope"]==SCOPE and r["source_sha"]==owner["pin"]==r["reviewer_source_sha"]
         and r["baseline_sha"]==BASELINE and r["factor"]==FACTOR
         and r["product_acceptance"] is False and ci["source_sha"]==owner["pin"]
         and ci["conclusion"]=="success" and ci["artifact_sha_crc"]=="PASS"
         and r["local_component_pass"] is True,"RELEASE_CI")
    need(c["id"] and c["scope"]==SCOPE and c["factor"]==FACTOR and c["baseline_sha"]==BASELINE
         and c["source_sha"]==owner["pin"] and c["run_id"]==owner["run_id"] and c["arm"]==ARM
         and r["active_claim"]==c,"CLAIM")
    return c
def normalized_digest(config,recovery):
    c=copy.deepcopy(config);p=c["bt_navigator"]["ros__parameters"]
    need(p["default_nav_to_pose_bt_xml"]==recovery["generated_path"]
         and re.fullmatch("[0-9a-f]{64}",recovery["generated_sha256"]) is not None,"BT_ID")
    p["default_nav_to_pose_bt_xml"]="SHA256:"+recovery["generated_sha256"]
    return hashlib.sha256(json.dumps(c,sort_keys=True,allow_nan=False).encode()).hexdigest()
def profile_record(config,recovery,release):
    need(release["stage"]=="P4" and release["factor"]==FACTOR and release["arm"]==ARM,"PROFILE_RELEASE")
    before=copy.deepcopy(config)
    f=before["controller_server"]["ros__parameters"]["FollowPath"]
    need(type(f["batch_size"]) is int and f["batch_size"]==1500,"BATCH")
    f["batch_size"]=2000
    verify(before,config)
    bh=normalized_digest(before,recovery)
    need(bh==BASELINE_PARAMS,"BASELINE_PARAMS_DRIFT")
    return dict(factor=FACTOR,baseline_sha=BASELINE,baseline_params=bh,
                candidate_params=normalized_digest(config,recovery),baseline_batch=2000,candidate_batch=1500,
                source_sha=release["source_sha"],run_id=release["run_id"],release_join=release["release_join"],
                product_acceptance=False)
def apply_profile(config,recovery,release):
    c=candidate(config)
    return c,profile_record(c,recovery,release)
def live_batch_receipt(profile,batch):
    need(type(batch) is int and batch==profile["candidate_batch"]==1500,"LIVE_BATCH_DRIFT")
    return dict(source_sha=profile["source_sha"],run_id=profile["run_id"],parameter="FollowPath.batch_size",
                actual=batch,expected=1500,match=True)
def review_profile(e,release,config,params_digest):
    p=profile_record(config,e["nav_recovery_policy"],release)
    need(e["p4_profile"]==p and p["candidate_params"]==params_digest,"PROFILE_EVIDENCE")
    need(e["p4_live_batch"]==live_batch_receipt(p,1500),"LIVE_BATCH_EVIDENCE")
    return p
def compare(b,c):
    need(b["scope"]=="P3_INDEPENDENT_ROUTE_DIAGNOSTIC" and b["source_sha"]==BASELINE and b["run_id"]==BASELINE_RUN
         and c["scope"]=="P4_INDEPENDENT_LOADED_ROUTE_DIAGNOSTIC" and c["source_sha"]!=BASELINE
         and c["run_id"]!=b["run_id"] and c["goal_uuid"]!=b["goal_uuid"],"IDENTITY")
    for a in (b,c):
        need(a["mode"]=="LOADED" and a["product_acceptance"] is False and a["ai_enabled"] is False
             and a["stop_review"]=="RAW_STOP_DWELL_REPLAY_PASS" and a["physical_review"]=="P3_ECM_ROUTE_PASS"
             and a["safety_review"]=="P3_SAFETY_CHAIN_PASS" and a["direct_velocity_commands"]==0
             and len(set(a["loaded_entity_ids"]))==3 and len(a["loaded_entity_ids"])==3
             and all(type(i) is int and i>0 for i in a["loaded_entity_ids"])
             and set(a["all_metrics"])==set(WINDOWS),"SAFETY")
        for m in a["all_metrics"].values():
            need(m["samples"]>=80 and .95<=m["native_real_to_steady"]<=1.05 and math.isfinite(m["native_rtf"]) and m["native_rtf"]>0,"METRIC")
    p=c["p4_profile"]
    need(p["factor"]==FACTOR and p["baseline_sha"]==BASELINE and p["baseline_params"]==b["fingerprint"]["params"]==BASELINE_PARAMS
         and p["candidate_params"]==c["fingerprint"]["params"] and p["candidate_params"]!=BASELINE_PARAMS
         and p["source_sha"]==c["source_sha"] and p["run_id"]==c["run_id"],"PROFILE")
    need(set(b["fingerprint"])==set(c["fingerprint"])==set(FINGERPRINT_KEYS)
         and all(b["fingerprint"][k]==c["fingerprint"][k] for k in FINGERPRINT_KEYS if k!="params"),"FINGERPRINT")
    route=geometry_match(b["route"],c["route"])
    delta={k:(c["all_metrics"][k]["native_rtf"]-b["all_metrics"][k]["native_rtf"])*100 for k in WINDOWS}
    rtf80=all(c["all_metrics"][k]["native_rtf"]>=.8 for k in WINDOWS)
    decision=("HOLD_ROUTE_MISMATCH" if not route["matched"] else "HOLD_OTHER_WINDOW_REGRESSION" if any(v < -3 for k,v in delta.items() if k!="TO_RETURN")
              else "CANDIDATE_EFFECT_REQUIRES_REPEAT" if delta["TO_RETURN"]>=3 else "SUBTHRESHOLD_PARK")
    return dict(scope="P4_SINGLE_FACTOR_MATCHED_DIAGNOSTIC_NOT_PRODUCT",factor=FACTOR,baseline_run=b["run_id"],candidate_run=c["run_id"],
                geometry=route,fingerprint_match_except_authorized_params=True,delta_pp=delta,rtf80_measured=rtf80,
                decision=decision,product_acceptance=False,goal_pass=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--pin",required=True);p.add_argument("--run",required=True);p.add_argument("--baseline-receipt",type=Path,required=True);a=p.parse_args()
    raw=a.baseline_receipt.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==BASELINE_RECEIPT_SHA,"BASELINE_RECEIPT_HASH")
    from smartdish_qw_to_return_p3_review import archive
    result=archive(a.pin,a.run,ARM,p4=True)
    print(json.dumps(dict(receipt=result,comparison=compare(json.loads(raw),result)),allow_nan=False))
if __name__=="__main__":main()
