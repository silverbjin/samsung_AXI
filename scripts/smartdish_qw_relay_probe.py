"""Inert relay transport proof. No AI, product dispatch or acceptance authority."""
import argparse
import json
import os
import subprocess
import time
from smartdish_qw_copilot_scope import REPO, BRANCH, HEX, require
from smartdish_qw_ci_collect import collect, decode

WORKFLOW = ".github/workflows/smartdish-qw-terminal-relay.yml"
REQUEST = ".github/smartdish/qw_copilot/relay_probe_request.json"
HISTORICAL_RUN = 47011034000
HISTORICAL_SHA = "0a0687e26811aac5f2ba9d8b8961776f66c14beb"
PRODUCT_BRANCH = "feat/smartdish-rtf-qw-recovery"

def number(value):
    require(type(value) is str and value.isascii() and value.isdecimal() and
            0 < int(value) < 10**16, "RUN_ID")
    return int(value)

def api(path, body=None):
    cmd = ["gh", "api", "-X", "GET" if body is None else "POST", "repos/"+REPO+"/"+path]
    if body is not None: cmd += ["--input", "-"]
    return subprocess.check_output(cmd, input=None if body is None else json.dumps(body).encode(),
                                   timeout=25, stderr=subprocess.DEVNULL)

def marker(run):
    return "refs/heads/ci/qw-copilot-relay-"+str(run)+"-1"

def verify_run(meta, run, source, event):
    require(type(source) is str and HEX.fullmatch(source), "SOURCE")
    require(meta["id"]==run and meta["run_attempt"]==1 and meta["head_sha"]==source and
            meta["head_branch"]==BRANCH and meta["head_repository"]["full_name"]==REPO and
            meta["repository"]["full_name"]==REPO and meta["path"].split("@")[0]==WORKFLOW
            and meta["event"]==event, "RUN_IDENTITY")

def claim_and_dispatch(run, source, get=api):
    verify_run(decode(get("actions/runs/"+str(run))),run,source,"push")
    jobs=decode(get("actions/runs/"+str(run)+"/attempts/1/jobs"))
    require(any(j["name"]=="verify-probe" and j["conclusion"]=="success" for j in jobs["jobs"]),
            "PROBE_NOT_VERIFIED")
    head=decode(get("git/ref/heads/"+BRANCH))
    require(head["object"]["sha"]==source,"STALE_HEAD")
    # Atomic create-only ref; on an ambiguous response never POST again.
    try:
        created=decode(get("git/refs",{"ref":marker(run),"sha":source}))
    except subprocess.CalledProcessError:
        old=decode(get("git/ref/"+marker(run).removeprefix("refs/")))
        require(old["object"]["sha"]==source,"CLAIM_CONFLICT")
        return {"status":"DUPLICATE_OR_UNCERTAIN_HOLD","run_id":run,"source_sha":source,
                "product_acceptance":False}
    require(created["ref"]==marker(run) and created["object"]["sha"]==source,"CLAIM_MISMATCH")
    # Check HEAD again after claiming; receiver also checks its exact checkout.
    require(decode(get("git/ref/heads/"+BRANCH))["object"]["sha"]==source,"STALE_AFTER_CLAIM")
    get("actions/workflows/smartdish-qw-terminal-relay.yml/dispatches",
        {"ref":BRANCH,"inputs":{"producer_run":str(run),"producer_sha":source}})
    return {"status":"INERT_DISPATCH_ACCEPTED","run_id":run,"source_sha":source,
            "product_acceptance":False}

def receive(run,source,current,current_sha,get=api):
    require(current_sha==source,"RECEIVER_PIN_DRIFT")
    verify_run(decode(get("actions/runs/"+str(current))),current,source,"workflow_dispatch")
    parent=decode(get("actions/runs/"+str(run)))
    verify_run(parent,run,source,"push")
    require(parent["status"]=="completed" and parent["conclusion"]=="success","PRODUCER_NOT_GREEN")
    require(decode(get("git/ref/"+marker(run).removeprefix("refs/")))["object"]["sha"]==source,
            "CLAIM_MISMATCH")
    jobs=decode(get("actions/runs/"+str(run)+"/attempts/1/jobs"))["jobs"]
    require(all(any(j["name"]==name and j["conclusion"]=="success" for j in jobs)
                for name in ("verify-probe","dispatch-probe")),"PRODUCER_JOBS")
    return {"status":"INERT_RECEIVER_VERIFIED","producer_run":run,"receiver_run":current,
            "source_sha":source,"ai_calls":0,"local_dispatch":False,"product_acceptance":False}

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("verify","dispatch","receive"))
    p.add_argument("--producer-run");p.add_argument("--producer-sha")
    a=p.parse_args()
    require(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF_NAME"]==BRANCH
            and os.environ["GITHUB_RUN_ATTEMPT"]=="1","CONTEXT")
    current=number(os.environ["GITHUB_RUN_ID"]);source=os.environ["GITHUB_SHA"]
    require(subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==source,"CHECKOUT")
    if a.mode in ("verify","dispatch"):
        require(os.environ["GITHUB_EVENT_NAME"]=="push","EVENT")
        with open(REQUEST) as f: require(json.load(f)=={"schema":1,"mode":"INERT_RELAY_PROBE"},"REQUEST")
        if a.mode=="verify":
            result=collect(HISTORICAL_RUN,1,HISTORICAL_SHA,PRODUCT_BRANCH)
            require(result["status"]=="HISTORICAL_READ_ONLY" and result["dispatch_authorized"] is False,
                    "HISTORICAL_SCOPE")
        else: result=claim_and_dispatch(current,source)
    else:
        require(os.environ["GITHUB_EVENT_NAME"]=="workflow_dispatch","EVENT")
        run=number(a.producer_run);require(run!=current,"SELF")
        # The producer is still running when it POSTs the explicit dispatch.
        for _ in range(12):
            parent=decode(api("actions/runs/"+str(run)))
            verify_run(parent,run,a.producer_sha,"push")
            if parent["status"]=="completed":break
            time.sleep(5)
        result=receive(run,a.producer_sha,current,source)
    print(json.dumps(result,sort_keys=True))
    with open("relay-result.json","w") as f:json.dump(result,f,sort_keys=True)
if __name__=="__main__":main()
