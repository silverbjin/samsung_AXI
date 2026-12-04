"""P4 matched Owner GUI stationary diagnostic, no route authority."""
import json,os,re,subprocess
from pathlib import Path
FLAG="SMARTDISH_P4_NATIVE_MODE"
JOIN="SMARTDISH_P4_NATIVE_RELEASE"
LEDGER="docs/reports/smartdish/e/performance/QW_STAGE_STATE.json"
FACTOR="NATIVE_SENSOR_CONTACT"
SCOPE="P4_GUI_AI_OFF_LOADED_ROUTE_PAIR"
def route_requested(env):
    if env.get("SMARTDISH_QW_P4_FACTOR")!=FACTOR:return False
    if (env.get("SMARTDISH_QW_P3_PHASE")!="ROUTE" or env.get("SMARTDISH_QW_P3_ARM")!="B1_LOADED"
        or env.get(FLAG) not in ("A_PYTHON","B_NATIVE") or env.get(JOIN)!=env.get("SMARTDISH_QW_P3_RELEASE_JOIN")
        or not re.fullmatch("[0-9a-f]{40}",env.get(JOIN,""))):
        raise ValueError("P4_NATIVE_ROUTE_SCOPE")
    return True
def route_claim(ledger,frozen,owner,arm,mode):
    z=ledger["qw_to_return_payload_physics"];old=frozen["qw_to_return_payload_physics"];p=z["p4"]
    r=p["native_owner_route_release"];c=r["arms"][mode];ci=r["ci"]
    if not (ledger["next"]["task"]=="P4_SINGLE_FACTOR_OPTIMIZATION" and ledger["next"]["status"]=="P4_NATIVE_ROUTE_PAIR_CLAIMED"
        and arm=="B1_LOADED" and ledger["goal_pass"] is False and ledger["owner_acceptance"]=="HOLD"
        and ledger["motion_authorization"]=="DELEGATED_DEV_OFF_ONLY_FINAL_OWNER_HOLD"
        and z["product_acceptance"] is False and z["goal_rtf"]==.8 and z["p3"]==old["p3"] and set(z["frozen"])==set(old["frozen"])
        and p["owner_authorization"]=="OWNER_APPROVED_P3_FREEZE_P4_TRANSITION_20261203" and p["p3_formal_hold_preserved"] is True
        and z["p3"]["route_runtime_release"]["active_arm"] is None and z["p3"]["final_diagnostic"]["formal_decision"]=="HOLD_INCOMPLETE"
        and p["native_owner_no_goal_review"]["receipt_sha256"]==r["stationary_receipt_sha256"]=="93c3967d3fab61cc26ca4729b69ff0557a50b0e37d916c16f83f508d34277cd2"
        and r["scope"]==SCOPE and r["factor"]==FACTOR and r["source_sha"]==owner["pin"]==r["reviewer_source_sha"]==ci["source_sha"]
        and ci["conclusion"]=="success" and ci["artifact_sha_crc"]=="PASS" and r["local_component_pass"] is True
        and r["product_acceptance"] is False and c["id"] and c["arm"]==arm and c["mode"]==mode
        and c["source_sha"]==owner["pin"] and c["run_id"]==owner["run_id"] and c["scope"]==SCOPE):
        raise ValueError("P4_NATIVE_ROUTE_CLAIM")
    return c
def requested(env):
    if route_requested(env):return env[FLAG]
    mode=env.get(FLAG)
    if mode is None:
        if env.get(JOIN):raise ValueError("P4_NATIVE_UNDECLARED")
        return None
    if (mode not in ("A_PYTHON","B_NATIVE") or env.get("SMARTDISH_QW_P3_PHASE")!="NO_GOAL"
        or any(env.get(k) for k in ("SMARTDISH_QW_P3_ARM","SMARTDISH_QW_P3_RELEASE_JOIN","SMARTDISH_QW_P4_FACTOR"))
        or not re.fullmatch("[0-9a-f]{40}",env.get(JOIN,""))):
        raise ValueError("P4_NATIVE_NO_GOAL_SCOPE")
    return mode
def admit(env,pin,run):
    mode=requested(env)
    if mode is None:return None
    if (env.get("SMARTDISH_E_MODEL_MODE")!="off" or env.get("SMARTDISH_E_SOURCE_SHA")!=pin
        or env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")!=run or env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST"
        or env.get("GZ_PARTITION")!="smartdish_a04_owner_"+run or not env.get("WSL_DISTRO_NAME")
        or env.get("SMARTDISH_E_OWNER_RELEASE_SHA")!=pin or env.get("CI")=="true"
        or not 80<=int(env["ROS_DOMAIN_ID"])<=179):
        raise ValueError("P4_NATIVE_OWNER_SCOPE")
    join=env[JOIN]
    def git(*args):return subprocess.check_output(["git",*args],text=True,timeout=10).strip()
    if git("rev-parse","HEAD")!=pin:raise ValueError("P4_NATIVE_PIN")
    ledger=json.loads(git("show",join+":"+LEDGER))
    if route_requested(env):
        from smartdish_qw_p4_mppi import FROZEN_HEAD
        frozen=json.loads(git("show",FROZEN_HEAD+":"+LEDGER))
        c=route_claim(ledger,frozen,dict(pin=pin,run_id=run),"B1_LOADED",mode)
        return dict(scope=SCOPE,mode=mode,source_sha=pin,run_id=run,claim_id=c["id"],release_join=join,factor=FACTOR,motion_authorized=False)
    p=ledger["qw_to_return_payload_physics"]["p4"]["native_owner_no_goal_release"]
    c=p["arms"][mode]
    if (ledger["next"]["status"] not in ("P4_NATIVE_OWNER_NO_GOAL_PAIR_CLAIMED","P4_NATIVE_OWNER_NO_GOAL_B_RETRY_CLAIMED") or p["source_sha"]!=pin
        or p["scope"]!="P4_GUI_AI_OFF_STATIONARY_PAIR" or c["run_id"]!=run or c["mode"]!=mode
        or p["motion_authorized"] is not False or ledger["goal_pass"] is not False
        or ledger["owner_acceptance"]!="HOLD"):
        raise ValueError("P4_NATIVE_CLAIM")
    return dict(scope=p["scope"],mode=mode,source_sha=pin,run_id=run,claim_id=c["id"],release_join=join,duration_s=30,motion_authorized=False)
