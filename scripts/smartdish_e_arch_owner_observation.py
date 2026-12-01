"""Owner-only nominal read-only observation, distinct from CI admission."""
import os
from pathlib import Path
from smartdish_e_product_owner_scope import check_identity,require_owner
OWNER_OBSERVATION="OWNER_WSL2_NOMINAL_SHADOW_ONLY"
FLAGS=("SMARTDISH_E_ARCH_OWNER_OBSERVATION","SMARTDISH_E_ARCH_LIVE_SHADOW","SMARTDISH_E_ARCH_SAFETY_SHADOW","SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW")
FORBIDDEN=("GITHUB_ACTIONS","GITHUB_SHA","GITHUB_RUN_ID","SMARTDISH_E_CI_PRODUCT_OFF","SMARTDISH_E_CI_SYNTHETIC_L2","SMARTDISH_E_COLD_SLOT","SMARTDISH_E_ARCH_NEGATIVE_L2","SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE","SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE","SMARTDISH_E_ARCH_PREACCEPT_L2","SMARTDISH_E_ARCH_PREACCEPT_CHILD_FIXTURE","SMARTDISH_E_ARCH_PROCESS_FIXTURE")
def check_observation(env,kernel,tty,pin,run,*,container=False,preaccept=False,nominal=True):
    check_identity(env,kernel,tty,pin,run)
    if (container or preaccept or not nominal or any(env.get(k) for k in FORBIDDEN) or
        any(env.get(k)!="1" for k in FLAGS) or env.get("SMARTDISH_E_OWNER_RELEASE_SHA")!=pin or
        env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST" or
        env.get("SMARTDISH_E_SESSION_TOKEN")!="smartdish-e-owner-"+run or
        env.get("SMARTDISH_E_MODEL_MODE") not in ("off","fixture","private") or
        not 80<=int(env["ROS_DOMAIN_ID"])<=179):
        raise RuntimeError("ARCH_OWNER_OBSERVATION_SCOPE")
    return dict(scope=OWNER_OBSERVATION,source_sha=pin,run_id=run,mode=env["SMARTDISH_E_MODEL_MODE"],
        nominal_transition=True,preaccept=False,motion_authorization="NONE",existing_live_guard="UNCHANGED")
def require_observation(pin,run,*,preaccept=False,nominal=True):
    r=check_observation(os.environ,Path("/proc/sys/kernel/osrelease").read_text(),os.isatty(0),pin,run,
        container=Path("/.dockerenv").is_file(),preaccept=preaccept,nominal=nominal)
    require_owner(pin,run)
    return r
def expected_receipt(pin,run,mode):
    if mode not in ("off","fixture","private"):raise ValueError("ARCH_OWNER_MODE")
    return dict(scope=OWNER_OBSERVATION,source_sha=pin,run_id=run,mode=mode,nominal_transition=True,preaccept=False,
        motion_authorization="NONE",existing_live_guard="UNCHANGED")
