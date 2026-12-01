"""Separate explicit Owner nominal admission; no CI spoof or new authority."""
import json,os
from pathlib import Path
from smartdish_e_arch_owner_observation import check_observation,require_observation
FLAGS=("SMARTDISH_E_PERF_OWNER_CANDIDATE","SMARTDISH_E_PERF_SCAN_ISOLATED","SMARTDISH_E_PERF_POSE_BRACKET","SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE")
def need(ok,why):
    if not ok:raise ValueError(why)
def check_candidate(env,kernel,tty,owner,*,product,container=False):
    need(product is True and isinstance(owner,dict),"OWNER_PERF_PRODUCT_SCOPE")
    pin,run=owner["pin"],owner["run_id"]
    obs=check_observation(env,kernel,tty,pin,run,container=container)
    need(all(env.get(k)=="1" for k in FLAGS) and env.get("SMARTDISH_E_PERF_PROFILE")=="ACCEPT" and env.get("SMARTDISH_E_ARCH_CONTACT_NATIVE","0")=="0","OWNER_PERF_FLAGS")
    need((owner.get("off") is True)==(obs["mode"]=="off") and (owner.get("fixture") is True)==(obs["mode"]=="fixture"),"OWNER_PERF_MODE")
    return obs
def require_candidate(owner,*,product):
    obs=check_candidate(os.environ,Path("/proc/sys/kernel/osrelease").read_text(),os.isatty(0),owner,product=product,container=Path("/.dockerenv").is_file())
    require_observation(owner["pin"],owner["run_id"])
    return obs
def review_owner(root,source,run,mode):
    from smartdish_e_perf06_startup_review import verify
    from smartdish_e_perf_runtime_binding import verify as verify_profile
    p=root/"session";e=json.loads((p/"evidence.json").read_text())
    r=json.loads((p/"scan_ingress_receipt.json").read_text())
    need(r["scope"]=="OWNER_ISOLATED_SCAN_INPUT_NOT_MOTION_AUTHORITY" and r["source_sha"]==source and r["run_id"]==run and r["motion_authorization"]=="NONE" and e["scan_ingress"]==r,"OWNER_PERF_SCAN_ID")
    need(r["thread_joined"] is True and r["error"] is None and r["unique"]>=3 and r["received"]==r["unique"]+r["invalid"]+r["duplicates"],"OWNER_PERF_SCAN_RECEIPT")
    profile=verify_profile(e,source,run,mode=="off")
    start=verify(root,source,run,owner=True)
    projection="ORIGINAL_OWNER_FULL_CONTACT"
    if (root/"contact_projection/manifest.json").exists():
        need(mode=="off","OWNER_PERF_NATIVE_FORBIDDEN")
        from smartdish_e_arch_contact_admission import verify_receipt
        cfg=json.loads((p/"architecture_shadow/safety_config.json").read_text())
        pr=verify_receipt(root,source,run,Path(__file__).resolve().parents[1],cfg)
        need(pr is not None,"RTF80_NATIVE_OWNER_RECEIPT")
        projection="OWNER_RTF80_NATIVE_CONTACT_REVIEWED"
    return dict(result="OWNER_PERF_INPUT_RECEIPTS_PASS_REVIEW_REQUIRED",source_sha=source,run_id=run,mode=mode,scan=r,startup=start,profile=profile,contact_projection=projection,motion_authorization="NONE",owner_acceptance="REVIEW_REQUIRED")
