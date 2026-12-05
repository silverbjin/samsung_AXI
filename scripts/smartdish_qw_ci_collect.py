"""Read-only GitHub Actions collector. Historical QW evidence never dispatches."""
import argparse
import io
import json
import re
import subprocess
import zipfile
from smartdish_qw_copilot_scope import REPO, BRANCH, PRODUCT_BRANCH, WORKFLOW, require, HEX
from smartdish_qw_terminal import sha, HASH

MAX_ZIP=1_000_000
MAX_MEMBER=65_536

def integer(x):
    return type(x) is int and x>0

def read_api(path):
    # Fixed repo/path built by collect; no shell, no output of token or stderr.
    r=subprocess.run(["gh","api","-X","GET","repos/"+REPO+"/"+path],
                     stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=30,check=True)
    require(len(r.stdout)<=4_000_000,"API_SIZE")
    return r.stdout

def decode(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            require(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique)

def collect(run_id, attempt, source, branch, get=read_api, pre_finalizer=False):
    require(type(pre_finalizer) is bool,"FINALIZER_MODE")
    require(not pre_finalizer or branch==BRANCH,"FINALIZER_SCOPE")
    require(integer(run_id) and integer(attempt),"RUN_ID")
    require(type(source) is str and HEX.fullmatch(source),"SOURCE")
    require(branch in (BRANCH,PRODUCT_BRANCH),"BRANCH")
    run=decode(get("actions/runs/"+str(run_id)))
    require(run["id"]==run_id and run["run_attempt"]==attempt and
            run["head_sha"]==source and run["head_branch"]==branch and
            run["repository"]["full_name"]==REPO and
            run["head_repository"]["full_name"]==REPO and
            run["path"].split("@",1)[0]==WORKFLOW and
            run["event"] in ("push","workflow_dispatch") and
            run["status"]==("in_progress" if pre_finalizer else "completed"),"RUN_IDENTITY")
    jobs=decode(get(f"actions/runs/{run_id}/attempts/{attempt}/jobs"))
    require(jobs["total_count"]==len(jobs["jobs"]) and len(jobs["jobs"]) in (3,4),"JOB_COUNT")
    by_name={j["name"]:j for j in jobs["jobs"]}
    base_names={"contract","dds-tk","terminal"}
    require(set(by_name) in (base_names,base_names|{"continuation-finalizer"}),"JOB_NAMES")
    require(len(by_name)==len(jobs["jobs"]),"DUPLICATE_JOB")
    require(all(by_name[k]["status"]=="completed" and integer(by_name[k]["id"]) for k in base_names),
            "JOB_NOT_TERMINAL")
    if pre_finalizer:
        require(run["event"]=="workflow_dispatch" and "continuation-finalizer" in by_name
                and by_name["continuation-finalizer"]["status"]=="in_progress",
                "FINALIZER_NOT_RUNNING")
    elif "continuation-finalizer" in by_name:
        final=by_name["continuation-finalizer"]
        require(final["status"]=="completed" and
                final["conclusion"]==("success" if branch==BRANCH else "skipped"),
                "FINALIZER_RESULT")
    elif branch==BRANCH:
        raise ValueError("FINALIZER_MISSING")
    require(by_name["terminal"]["conclusion"]=="success","TERMINAL_JOB")
    conclusions={k:by_name[k]["conclusion"] for k in ("contract","dds-tk")}
    require(all(x in ("success","failure","cancelled","skipped","timed_out")
                for x in conclusions.values()),"JOB_CONCLUSION")
    artifacts=decode(get(f"actions/runs/{run_id}/artifacts"))
    require(artifacts["total_count"]==len(artifacts["artifacts"]),"ARTIFACT_PAGE")
    matches=[a for a in artifacts["artifacts"] if a["name"]==f"qw-common-terminal-{run_id}"]
    require(len(matches)==1,"ARTIFACT_UNIQUE")
    a=matches[0]
    require(integer(a["id"]) and a["expired"] is False and
            type(a["size_in_bytes"]) is int and 0<a["size_in_bytes"]<=MAX_ZIP and
            type(a["digest"]) is str and a["digest"].startswith("sha256:") and
            HASH.fullmatch(a["digest"][7:]),"ARTIFACT_METADATA")
    # Run-level artifact listing does not uniquely bind artifacts to attempts.
    # Fail closed for reruns until an attempt-qualified producer contract exists.
    require(attempt==1,"ATTEMPT_ARTIFACT_UNPROVEN")
    raw=get(f"actions/artifacts/{a['id']}/zip")
    require(type(raw) is bytes and len(raw)==a["size_in_bytes"] and
            len(raw)<=MAX_ZIP and sha(raw)==a["digest"][7:],"ARTIFACT_HASH")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        require(len(infos)==1 and infos[0].filename=="result.json" and
                0<infos[0].file_size<=MAX_MEMBER and not infos[0].is_dir(),"ZIP_MEMBERS")
        require(z.testzip() is None,"ZIP_CRC")
        data=z.read(infos[0])
    terminal=decode(data)
    expected={"CONTRACT":conclusions["contract"],"DDS_TK":conclusions["dds-tk"]}
    green=all(x=="success" for x in expected.values())
    require(terminal["source_sha"]==source and str(terminal["run_id"])==str(run_id) and
            terminal["jobs"]==expected and terminal["component_pass"] is green and
            terminal["scope"]=="REGRESSION_NOT_PRODUCT_ACCEPTANCE" and
            terminal["product_acceptance"] is False and terminal["goal_pass"] is False and
            terminal["next_task"]==("JOIN_REGRESSION_EVIDENCE" if green else "ANALYZE_FIRST_RED"),
            "TERMINAL_PAYLOAD")
    return {"status":"HISTORICAL_READ_ONLY" if branch==PRODUCT_BRANCH else "READ_ONLY_COLLECTED",
            "source_sha":source,"run_id":run_id,"run_attempt":attempt,
            "job_id":by_name["terminal"]["id"],"artifact_id":a["id"],
            "artifact_sha256":sha(raw),"receipt_sha256":sha(data),
            "component_pass":green,"zip_crc_verified":True,"dispatch_authorized":False,
            "product_acceptance":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--run",type=int,required=True);p.add_argument("--attempt",type=int,required=True)
    p.add_argument("--source",required=True);p.add_argument("--branch",required=True)
    a=p.parse_args()
    print(json.dumps(collect(a.run,a.attempt,a.source,a.branch),sort_keys=True))
if __name__=="__main__":main()
