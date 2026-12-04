"""I2 pure configuration evidence adapter, no motion or release authority."""
import copy,re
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
