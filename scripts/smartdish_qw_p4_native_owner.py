"""P4 matched Owner GUI stationary diagnostic, no route authority."""
import json,os,re,subprocess
from pathlib import Path
FLAG="SMARTDISH_P4_NATIVE_MODE"
JOIN="SMARTDISH_P4_NATIVE_RELEASE"
LEDGER="docs/reports/smartdish/e/performance/QW_STAGE_STATE.json"
def requested(env):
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
    p=ledger["qw_to_return_payload_physics"]["p4"]["native_owner_no_goal_release"]
    c=p["arms"][mode]
    if (ledger["next"]["status"] not in ("P4_NATIVE_OWNER_NO_GOAL_PAIR_CLAIMED","P4_NATIVE_OWNER_NO_GOAL_B_RETRY_CLAIMED") or p["source_sha"]!=pin
        or p["scope"]!="P4_GUI_AI_OFF_STATIONARY_PAIR" or c["run_id"]!=run or c["mode"]!=mode
        or p["motion_authorized"] is not False or ledger["goal_pass"] is not False
        or ledger["owner_acceptance"]!="HOLD"):
        raise ValueError("P4_NATIVE_CLAIM")
    return dict(scope=p["scope"],mode=mode,source_sha=pin,run_id=run,claim_id=c["id"],release_join=join,duration_s=30,motion_authorized=False)
