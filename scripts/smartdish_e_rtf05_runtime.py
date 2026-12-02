"""RTF05 explicit opt-in; keep live safety rows and reconstruct after shutdown."""
import hashlib,json,os,tempfile
from pathlib import Path
from smartdish_e_rtf05_offline_tf import reconstruct,need
from smartdish_e_rtf04_owner_native import clean_children,check_ci,exact_ci_root,exact_root,requested as owner_native,ci_requested
FLAG="SMARTDISH_E_RTF05_OFFLINE_TF"
MODE="OFFLINE_AFTER_CLEAN_SUPERVISOR"
def requested(env):
    v=env.get(FLAG,"0");need(v in ("0","1"),"RTF05_FLAG");return v=="1"
def require_scope(env,source,run,*,owner,container,session):
    need(requested(env),"RTF05_NOT_REQUESTED")
    if owner:
        need(not container and owner_native(env) and not ci_requested(env) and env.get("SMARTDISH_E_MODEL_MODE")=="off" and env.get("SMARTDISH_E_OWNER_CONSENT")=="YES-E-OFF-TEST-GO" and env.get("SMARTDISH_E_SOURCE_SHA")==source and env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")==run and env.get("SMARTDISH_E_RTF80_MEASURE")=="1","RTF05_OWNER_SCOPE")
    else:check_ci(env,source,run,container=container,session=session)
def js(p):return json.loads(Path(p).read_text())
def evidence_mode(root):
    a=Path(root)/"session/architecture_shadow"
    c=js(a/"safety_config.json");r=js(a/"safety/writer_receipt.json")
    need(c.get("tf_evidence_mode")==r.get("tf_evidence_mode"),"RTF05_MODE_DRIFT")
    need(c.get("tf_evidence_mode") in (None,MODE),"RTF05_MODE")
    return a,c.get("tf_evidence_mode")==MODE
def finish(root,source,run,*,ci):
    a,selected=evidence_mode(root)
    need(selected==requested(os.environ),"RTF05_FINISH_MODE")
    if not selected:return None
    require_scope(os.environ,source,run,owner=not ci,container=Path("/.dockerenv").is_file(),session=False)
    if ci:exact_ci_root(root,source,run,session=False)
    else:exact_root(root,source,run)
    clean_children(root,source,run)
    return reconstruct(a/"safety",a/"tf",source=source,run=run)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def audit(root,source,run,*,mode: str):
    a,selected=evidence_mode(root)
    tf=a/"tf"
    if not selected:
        need(not (tf/"offline_receipt.json").exists(),"RTF05_UNDECLARED")
        return None
    need(mode=="off","RTF05_ARCHIVE_OFF_ONLY");clean_children(root,source,run)
    actual=js(tf/"offline_receipt.json")
    with tempfile.TemporaryDirectory() as tmp:
        independent=reconstruct(a/"safety",Path(tmp),source=source,run=run)
        need(actual==independent and sha(tf/"history.jsonl")==independent["history_sha256"] and sha(tf/"snapshot.json")==independent["snapshot_sha256"],"RTF05_ARCHIVE_PARITY")
    return dict(independent,result="RTF05_ACTUAL_OFF_TF_EVIDENCE_PARITY_PASS",scope="OFFLINE_EVIDENCE_ONLY",runtime_activation=True,goal_pass=False)
