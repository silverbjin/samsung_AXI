"""RTF06 product-only dedicated TF receiver, existing buffer and motion authority unchanged."""
import json,os
from pathlib import Path
FLAG="SMARTDISH_E_RTF06_TF_INGRESS"
def need(ok,reason):
    if not ok:raise ValueError(reason)
def requested(env):
    v=env.get(FLAG,"0");need(v in ("0","1"),"RTF06_FLAG");return v=="1"
def admit(env,source,run,*,owner,product,ai_off):
    from smartdish_e_rtf05_runtime import requested as previous,require_scope
    need(requested(env) and product and ai_off and previous(env),"RTF06_SCOPE")
    require_scope(env,source,run,owner=owner is not None,container=Path("/.dockerenv").is_file(),session=True)
    if owner is not None:
        from smartdish_e_perf_owner_admission import require_candidate
        require_candidate(owner,product=True)
def check(ingress):
    try:ingress.check()
    except Exception as exc:
        ingress.health_fault=str(exc)
        raise
def seal(ingress,source,run,*,owner):
    # Check before joining: unexpected dead threads cannot look like clean shutdown.
    try:check(ingress)
    except Exception:pass
    r=ingress.close()
    return dict(r,scope="OWNER_OFF_TF_INGRESS" if owner else "CI_OFF_TF_INGRESS",source_sha=source,run_id=str(run),health_fault=getattr(ingress,"health_fault",None),buffer_policy="ORIGINAL_BUFFER_EXACT_STAMPS",motion_authorization="NONE")
def audit(root,source,run,*,owner):
    p=Path(root)/"session";e=json.loads((p/"evidence.json").read_text());r=p/"tf_ingress_receipt.json"
    if not e.get("tf_ingress_requested"):
        need(not r.exists() and "tf_ingress" not in e,"RTF06_UNDECLARED");return None
    q=json.loads(r.read_text());need(q==e["tf_ingress"] and q["source_sha"]==source and q["run_id"]==str(run) and q["scope"]==("OWNER_OFF_TF_INGRESS" if owner else "CI_OFF_TF_INGRESS") and q["motion_authorization"]=="NONE" and q["buffer_policy"]=="ORIGINAL_BUFFER_EXACT_STAMPS" and q["thread_joined"] is True and q["error"] is None and q["health_fault"] is None and e["first_error"] is None and e["ai_enabled"] is False,"RTF06_RECEIPT")
    need(e["navigate_to_pose_goals_sent"]==3 and e["moving"]["nav_quiescent"] is True,"RTF06_MISSION")
    return dict(q,result="RTF06_ACTUAL_OFF_TF_INGRESS_PASS",goal_pass=False,owner_acceptance="HOLD")
