"""Revalidate the already returned model bytes; never call Copilot a second time."""
import os,subprocess
from pathlib import Path
from smartdish_mvp_pose_repair import validate,save,REQUEST,remote,TARGET
from smartdish_mvp_ci_relay import artifact,read,head,decode,need,sha,PRODUCT,CONTROLLER,REPO
RUN=47254189996
PIN="71a4fae2b715c2dcf271871eb3a2c7d5499d64e9"
PRODUCT_PIN="b92f86e9708cca3c5a6d16f7701ab7805fa77dad"
def main():
    pin=os.environ["GITHUB_SHA"]
    need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF_NAME"]==CONTROLLER and os.environ["GITHUB_RUN_ATTEMPT"]=="1" and os.environ["GITHUB_EVENT_NAME"]=="push" and head(CONTROLLER)==pin and head(PRODUCT)==PRODUCT_PIN,"CONTEXT")
    meta=read(f"actions/runs/{RUN}")
    need(meta["head_sha"]==PIN and meta["status"]=="completed" and meta["conclusion"]=="failure" and meta["run_attempt"]==1 and meta["head_branch"]==CONTROLLER,"ORIGIN")
    jobs=read(f"actions/runs/{RUN}/jobs?per_page=100")["jobs"]
    need({x["name"]:x["conclusion"] for x in jobs}=={"mvp-pose-gate":"success","mvp-pose-model":"success","mvp-pose-validate":"failure"},"ORIGIN_JOBS")
    gid,gh,g=artifact(RUN,f"mvp-pose-gate-{RUN}")
    mid,mh,m=artifact(RUN,f"mvp-pose-model-{RUN}")
    need(gid==15803192916 and gh=="5afe3b4dfa9b9b62e204511cd04bed41e63fc7828a6f9ee734b0c9b3150e0a23" and mid==15803492714 and mh=="f2d63f58fce1f20282b28b875b2b3491f91141af168dcaf9764d6708900393db","ORIGINAL_HASHES")
    need(set(g)=={"mvp-pose-gate.json"} and set(m)=={"mvp-pose-model.json"},"MEMBERS")
    ctx=decode(g["mvp-pose-gate.json"]);model=decode(m["mvp-pose-model.json"])
    need(ctx["request"]==decode(remote(REQUEST,PIN)) and ctx["request"]["product_head"]==PRODUCT_PIN and ctx["controller_sha"]==PIN and ctx["run_id"]==RUN,"REQUEST")
    need(model["status"]=="MODEL_RESPONSE_RECEIVED" and model["actual_model_call"] is True and model["response"]["status"]=="PATCH" and not model["response"]["patch"].endswith("\n"),"ORIGINAL_RESPONSE")
    proof=validate(ctx,model,"candidate-source",replay=True)
    need(proof["status"]=="MVP_EXACT_CANDIDATE_STATIC_PASS" and proof["final_newline_added"] is True,"RESULT")
    need(head(PRODUCT)==PRODUCT_PIN and head(CONTROLLER)==pin,"HEAD_DRIFT")
    save("mvp-pose-candidate.json",proof|dict(origin_run=RUN,origin_gate_artifact=gid,origin_model_artifact=mid,origin_model_receipt_sha256=sha(m["mvp-pose-model.json"]),additional_model_calls=0,replay=True))
if __name__=="__main__":main()
