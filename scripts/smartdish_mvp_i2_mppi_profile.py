"""I2 pure configuration evidence adapter, no motion or release authority."""
import copy,re,hashlib,json
from pathlib import Path
from smartdish_qw06_profile_candidate import candidate,verify
from smartdish_qw_p4_mppi import normalized_digest,live_batch_receipt
SCOPE="MVP_I2_MPPI_CONFIGURATION_ONLY_NOT_QUALIFICATION"
def need(ok,code):
    if not ok:raise ValueError(code)
def prepare(base,recovery,source,run):
    need(re.fullmatch("[0-9a-f]{40}",source or "") is not None and re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run or "") is not None,"I2_IDENTITY")
    config=candidate(base)
    record=dict(scope=SCOPE,source_sha=source,run_id=run,baseline_batch=2000,candidate_batch=1500,
                baseline_params=normalized_digest(base,recovery),candidate_params=normalized_digest(config,recovery),
                product_acceptance=False,motion_authorization="NONE")
    return config,record
def review(config,recovery,record,source,run,actual):
    before=copy.deepcopy(config)
    f=before["controller_server"]["ros__parameters"]["FollowPath"]
    need(type(f["batch_size"]) is int and f["batch_size"]==1500,"I2_BATCH")
    f["batch_size"]=2000
    verify(before,config)
    expected,receipt=prepare(before,recovery,source,run)
    need(expected==config and receipt==record,"I2_PROFILE_DRIFT")
    return dict(profile=receipt,live=live_batch_receipt(receipt,actual),scope=SCOPE,physical_qa="NOT_RUN",product_acceptance=False)

# Explicit I2 Owner diagnostic; legacy P3/P4 and ECM A/B scopes are never reused.
I2_SCOPE="OWNER_WSL2_GUI_MVP_I2_MPPI1500_PHYSICAL_DIAGNOSTIC_ONLY"
BASELINE_SOURCE="846eb0055fb16d8eaebd6cbc913592fc24774e1e"
BASELINE_RUN="20261204T064200Z-306005"
BASELINE_ARCHIVE="5abc7cde0e0c634e89afe5740375e0e322e70379578e68a6f4bf2ff0913a2c20"
BASELINE_PARAMS="424a1e15861feb460e773884929cbe5c5cd0050748e283c74c4ed9e13227722b"
CANDIDATE_PARAMS="2d09be1e912f2b07862a27caa68ae6d28f380f8d3fdfe9c781a77e6102987ca5"
STRICT_STEP="ce644b25725ed5a71149023b65ae366ed2d1899a8c8ee2204ad766dd51d4564d"
INDEPENDENT_B="dcd0d6bf5b2a04dfbe25fbc0089acf818e9c2e851593b43c4bd10708e1003233"
EVIDENCE="docs/reports/smartdish/e/performance/evidence/"
BASELINE_PHYSICAL=EVIDENCE+"mvp_i1_e_20261204T064200Z-306006/i2_baseline_physical.json"
CONFIG_PREFLIGHT=EVIDENCE+"mvp_ecm_recovery/i2_original_config_preflight.json"
EQUIVALENCE_RECEIPT=EVIDENCE+"mvp_i2_admission/baseline_runtime_equivalence.json"

def admission(row,source,run,root):
    """Read the exact release and existing evidence. Not a new motion authority."""
    spec=row.get("i2_mppi")
    if spec is None:
        need(type(row.get("mppi_batch",2000)) is int and row.get("mppi_batch",2000)==2000,"I2_RELEASE_REQUIRED")
        return None
    need(re.fullmatch("[0-9a-f]{40}",source or "") is not None and source!=BASELINE_SOURCE
         and re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run or "") is not None and run!=BASELINE_RUN,"I2_RUNTIME_ID")
    need(row.get("scope")==I2_SCOPE and row.get("sentinelx_profile")=="MVP_LIGHT_INTEGRATED"
         and row.get("run_id")==run and row.get("ecm_comparison") is None
         and row.get("local_dispatch_authorized") is True and row.get("product_acceptance") is False
         and row.get("owner_acceptance")=="HOLD" and row.get("strict_b")=="NOT_RUN"
         and type(row.get("mppi_batch")) is int and row["mppi_batch"]==1500
         and row.get("native_ingress")=="HOLD_FULL_ROUTE"
         and row.get("odom_boundary")=="I1_SHARED_ORIGINAL_ODOM","I2_RELEASE_SCOPE")
    need(isinstance(spec,dict) and set(spec)=={"baseline_source_sha","baseline_run_id","baseline_archive_sha256",
        "baseline_params","candidate_params","detailed_ecm","equivalence_receipt_sha256"},"I2_RELEASE_FIELDS")
    need(spec["baseline_source_sha"]==BASELINE_SOURCE and spec["baseline_run_id"]==BASELINE_RUN
         and spec["baseline_archive_sha256"]==BASELINE_ARCHIVE and spec["baseline_params"]==BASELINE_PARAMS
         and spec["candidate_params"]==CANDIDATE_PARAMS and spec["detailed_ecm"] is True,"I2_BASELINE_BINDING")
    root=Path(root)
    physical=json.loads((root/BASELINE_PHYSICAL).read_text())
    need(physical["source_sha"]==BASELINE_SOURCE and physical["run_id"]==BASELINE_RUN
         and physical["archive_sha256"]==BASELINE_ARCHIVE and physical["strict_step_receipt_sha256"]==STRICT_STEP
         and physical["independent_b_receipt_sha256"]==INDEPENDENT_B
         and physical["status"]=="PHYSICAL_REPLAY_PASS_BASELINE_REUSE_CANDIDATE"
         and physical["product_acceptance"] is False and physical["full_product_b"]=="NOT_RUN","I2_BASELINE_PHYSICAL")
    pre=json.loads((root/CONFIG_PREFLIGHT).read_text())
    need(pre["scope"]==SCOPE and pre["source_sha"]==BASELINE_SOURCE and pre["run_id"]==BASELINE_RUN
         and pre["reference_archive_sha256"]==BASELINE_ARCHIVE and pre["baseline_params"]==BASELINE_PARAMS
         and pre["candidate_params"]==CANDIDATE_PARAMS and pre["product_acceptance"] is False,"I2_BASELINE_CONFIG")
    proof_path=root/EQUIVALENCE_RECEIPT
    need(proof_path.is_file() and not proof_path.is_symlink(),"I2_EQUIVALENCE_MISSING")
    raw=proof_path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==spec["equivalence_receipt_sha256"],"I2_EQUIVALENCE_SHA")
    proof=json.loads(raw)
    need(proof.get("scope")=="MVP_I2_BASELINE_RUNTIME_EQUIVALENCE_ONLY"
         and proof.get("baseline_source_sha")==BASELINE_SOURCE and proof.get("baseline_run_id")==BASELINE_RUN
         and proof.get("baseline_archive_sha256")==BASELINE_ARCHIVE
         and proof.get("candidate_tested_source_sha")==row.get("tested_source_sha")
         and re.fullmatch("[0-9a-f]{40}",proof.get("candidate_tested_source_sha") or "") is not None
         and proof.get("candidate_tested_source_sha")!=source
         and proof.get("decision")=="RUNTIME_EQUIVALENCE_VERIFIED"
         and proof.get("observer_semantic_parity")=="PASS"
         and re.fullmatch("[0-9a-f]{64}",proof.get("observer_parity_receipt_sha256") or "") is not None
         and proof.get("product_acceptance") is False,"I2_EQUIVALENCE_HOLD")
    return dict(scope=I2_SCOPE,source_sha=source,run_id=run,**spec,product_acceptance=False,motion_authorization="NONE")

def apply_runtime(config,recovery,admitted):
    need(admitted["scope"]==I2_SCOPE and admitted["detailed_ecm"] is True
         and admitted["baseline_params"]==BASELINE_PARAMS and admitted["candidate_params"]==CANDIDATE_PARAMS,"I2_RUNTIME_SCOPE")
    c,r=prepare(config,recovery,admitted["source_sha"],admitted["run_id"])
    need(r["baseline_params"]==BASELINE_PARAMS and r["candidate_params"]==CANDIDATE_PARAMS,"I2_RUNTIME_PARAMS")
    return c,r

def review_runtime(config,recovery,record,admitted,actual):
    need(admitted["scope"]==I2_SCOPE and admitted["detailed_ecm"] is True
         and admitted["baseline_params"]==record["baseline_params"]==BASELINE_PARAMS
         and admitted["candidate_params"]==record["candidate_params"]==CANDIDATE_PARAMS,"I2_RUNTIME_PARAMS")
    return review(config,recovery,record,admitted["source_sha"],admitted["run_id"],actual)
