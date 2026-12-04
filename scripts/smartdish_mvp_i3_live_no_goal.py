"""MVP-specific live stationary receiver admission; no navigation authority."""
import hashlib,json,os,re,subprocess
from pathlib import Path
from smartdish_mvp_i3_live_admission import prepare,LEDGER,COMBINED,PARITY_RESULT
FLAG="SMARTDISH_MVP_I3_LIVE_NO_GOAL"
RELEASE="docs/reports/smartdish/e/performance/MVP_I3_LIVE_NO_GOAL_RELEASE.json"
SCOPE="MVP_I3_OWNER_GUI_OFF_NATIVE_STATIONARY_ONLY"
HEX40=re.compile("[a-f0-9]{40}")
HEX64=re.compile("[a-f0-9]{64}")
RUN=re.compile("[0-9]{8}T[0-9]{6}Z-[0-9]+")
FORBIDDEN=("SMARTDISH_P4_NATIVE_MODE","SMARTDISH_P4_NATIVE_RELEASE","SMARTDISH_QW_P4_FACTOR","SMARTDISH_QW_P3_ARM","SMARTDISH_QW_P3_RELEASE_JOIN","SMARTDISH_MVP_I3_DIAGNOSTIC_DEPTH","SMARTDISH_E_MVP_OWNER_ECM_DIAG")
def need(ok,why):
    if not ok:raise ValueError("MVP_I3_STATIONARY_"+why)
def requested(env):
    if FLAG not in env:return False
    need(env[FLAG]=="1" and env.get("SMARTDISH_QW_P3_PHASE")=="NO_GOAL" and not any(env.get(k) for k in FORBIDDEN),"FLAG")
    return True
def check_env(env,pin,run):
    need(requested(env) and HEX40.fullmatch(pin or "") and RUN.fullmatch(run or ""),"IDENTITY")
    need(env.get("SMARTDISH_E_SOURCE_SHA")==pin==env.get("SMARTDISH_E_OWNER_RELEASE_SHA") and env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")==run and env.get("GZ_PARTITION")=="smartdish_a04_owner_"+run,"ENV_ID")
    domain=env.get("ROS_DOMAIN_ID","")
    need(env.get("SMARTDISH_E_MODEL_MODE")=="off" and env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and bool(env.get("WSL_DISTRO_NAME")) and env.get("CI")!="true" and domain.isdecimal() and 80<=int(domain)<=179,"ENV_SCOPE")
def check_release(row,ledger,prior,pin,run,parent):
    need(row["scope"]==SCOPE and row["tested_source_sha"]==parent and HEX40.fullmatch(parent or "") and pin!=parent and row["run_id"]==run,"RELEASE_ID")
    need(row["component_conclusion"]=="success" and row["component_artifact_verified"] is True and type(row["component_run"]) is int and row["component_run"]>0 and HEX64.fullmatch(row["component_receipt_sha256"]),"CI")
    need(row["isolated_review_sha256"]==COMBINED and row["offline_parity_sha256"]==PARITY_RESULT and prior["isolated_review_sha256"]==COMBINED and prior["offline_parity_sha256"]==PARITY_RESULT,"PRIOR")
    need(type(row["mppi_batch"]) is int and row["mppi_batch"]==1500 and type(row["depth"]) is int and row["depth"]==16 and row["settle_s"]==.25 and row["duration_s"]==30 and HEX64.fullmatch(row["native_binary_sha256"]),"PROFILE")
    need(row["local_dispatch_authorized"] is True and row["motion_authorized"] is False and row["product_acceptance"] is False and row["owner_acceptance"]=="HOLD","AUTHORITY")
    c=ledger["next"]["claim"]
    need(ledger["next"]["status"]=="MVP_I3_LIVE_NO_GOAL_CLAIMED" and ledger["next"]["job"] is None and c["id"]==row["claim_id"] and c["run_id"]==run and c["tested_source_sha"]==parent and c["scope"]==SCOPE and c["motion_authorized"] is False,"CLAIM")
    return dict(scope=SCOPE,mode="B_NATIVE",source_sha=pin,run_id=run,claim_id=c["id"],tested_source_sha=parent,depth=16,settle_s=.25,duration_s=30,mppi_batch=1500,native_binary_sha256=row["native_binary_sha256"],motion_authorized=False,product_acceptance=False)
def admit(env,pin,run,root=None):
    if not requested(env):return None
    check_env(env,pin,run);need(os.geteuid()!=0,"UID")
    root=Path(root or Path(__file__).resolve().parents[1])
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=10).strip()
    need(git("rev-parse","HEAD")==pin and not git("status","--porcelain","--untracked-files=no"),"PIN")
    parent=git("rev-parse","HEAD^")
    need(set(git("diff","--name-only","HEAD^","HEAD").splitlines())<={RELEASE,LEDGER},"DIFF")
    f=root/RELEASE;need(f.is_file() and not f.is_symlink(),"RELEASE_FILE")
    return check_release(json.loads(f.read_bytes()),json.loads((root/LEDGER).read_bytes()),prepare(root),pin,run,parent)
def require_binary(binary,release):
    p=Path(binary);need(p.is_file() and not p.is_symlink(),"BINARY")
    with p.open("rb") as f:need(hashlib.file_digest(f,"sha256").hexdigest()==release["native_binary_sha256"],"BINARY_SHA")
    return p
