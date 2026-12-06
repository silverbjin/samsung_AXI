"""MVP native terminal bridge, based on AUTO08 explicit dispatch with durable read-only intent.
Transport and evidence routing only; no product acceptance, motion or AI authority.
"""
import argparse, hashlib, io, json, os, re, subprocess, tarfile, time, zipfile
from pathlib import Path, PurePosixPath
REPO="silverbjin/samsung_AXI"
PRODUCT="feat/smartdish-mvp-runtime-lightweight"
CONTROLLER="feat/smartdish-qw-copilot-continuation"
NATIVE=".github/workflows/smartdish-mvp-g01-native.yml"
REPLAY=".github/workflows/smartdish-mvp-terminal-replay.yml"
RECEIVER=".github/workflows/smartdish-qw-terminal-relay.yml"
REQUEST=".github/smartdish/mvp_g01/terminal_replay.json"
PLAN="docs/plans/qw_copilot_continuation/PLAN_STATE.json"
MAX=128*1024*1024
HEX=re.compile(r"[0-9a-f]{40}")
HASH=re.compile(r"[0-9a-f]{64}")
def need(x,msg):
    if not x: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def api(path,body=None,method=None):
    cmd=["gh","api","-X",method or ("GET" if body is None else "POST"),"repos/"+REPO+"/"+path]
    if body is not None: cmd+=["--input","-"]
    b=subprocess.check_output(cmd,input=None if body is None else json.dumps(body).encode(),timeout=60)
    need(len(b)<=MAX,"API_SIZE")
    return b
def decode(b):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,"DUPLICATE_JSON");d[k]=v
        return d
    return json.loads(b,object_pairs_hook=unique)
def read(path): return decode(api(path))
def head(branch): return read("git/ref/heads/"+branch)["object"]["sha"]
def number(s):
    need(type(s) is str and s.isascii() and s.isdecimal() and 0<int(s)<10**16,"RUN_ID")
    return int(s)
def identity(m,run,pin,branch,workflow,event):
    need(HEX.fullmatch(pin) and m["id"]==run and m["run_attempt"]==1 and m["head_sha"]==pin and
         m["head_branch"]==branch and m["repository"]["full_name"]==REPO and
         m["head_repository"]["full_name"]==REPO and m["path"].split("@")[0]==workflow and
         m["event"]==event,"RUN_IDENTITY")
def jobs(run):
    j=read(f"actions/runs/{run}/attempts/1/jobs?per_page=100")
    need(j["total_count"]==len(j["jobs"]),"JOB_PAGE")
    by={x["name"]:x for x in j["jobs"]};need(len(by)==len(j["jobs"]),"JOB_DUPLICATE")
    return by
def artifact(run,name,*,max_members=3):
    all_a=read(f"actions/runs/{run}/artifacts?per_page=100")
    need(all_a["total_count"]==len(all_a["artifacts"]),"ARTIFACT_PAGE")
    a=[x for x in all_a["artifacts"] if x["name"]==name]
    need(len(a)==1,"ARTIFACT_UNIQUE");a=a[0]
    need(a["expired"] is False and 0<a["size_in_bytes"]<=MAX and
         re.fullmatch(r"sha256:[0-9a-f]{64}",a["digest"]),"ARTIFACT_META")
    raw=api(f"actions/artifacts/{a['id']}/zip")
    need(len(raw)==a["size_in_bytes"] and sha(raw)==a["digest"][7:],"ZIP_DIGEST")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        need(len(infos)<=max_members and len({x.filename for x in infos})==len(infos) and
             sum(x.file_size for x in infos)<=MAX and all(not x.is_dir() for x in infos),"ZIP_BOUND")
        need(z.testzip() is None,"ZIP_CRC")
        return a["id"],sha(raw),{i.filename:z.read(i) for i in infos}
def verify_tar(raw):
    files={};total=0
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
        for m in t:
            p=PurePosixPath(m.name)
            need(not p.is_absolute() and ".." not in p.parts and p.parts[0]=="a04_live","TAR_PATH")
            if m.isdir(): continue
            need(m.isfile() and m.name not in files and len(files)<10000,"TAR_TYPE")
            total+=m.size;need(total<=256*1024*1024,"TAR_BOUND")
            files[m.name]=t.extractfile(m).read()
    index=files.pop("a04_live/SHA256SUMS")
    seen=set()
    for line in index.decode().splitlines():
        h,n=line.split("  ",1);name="a04_live/"+n.removeprefix("./")
        need(HASH.fullmatch(h) and name in files and name not in seen and sha(files[name])==h,"TAR_INDEX")
        seen.add(name)
    need(seen==set(files),"TAR_COVERAGE")
    return files
def collect(run,pin,completed=True):
    m=read(f"actions/runs/{run}");identity(m,run,pin,PRODUCT,NATIVE,"push")
    if completed: need(m["status"]=="completed","PRODUCER_RUNNING")
    j=jobs(run);act=j["actual-ci-double"];term=j["terminal"]
    need(act["status"]==term["status"]=="completed" and act["conclusion"] in ("success","failure")
         and term["conclusion"]=="success","TERMINAL_JOBS")
    aid,ah,a=artifact(run,f"mvp-g01-native-{run}-1")
    tid,th,t=artifact(run,f"mvp-g01-native-terminal-{run}-1")
    need(set(t)=={"route.json"} and set(a) in ({"a04-live.tar.gz","a04-live.tar.gz.sha256"},
         {"a04-live.tar.gz","a04-live.tar.gz.sha256","evidence.json"}),"ARTIFACT_MEMBERS")
    route=decode(t["route.json"]);raw=a["a04-live.tar.gz"];h=sha(raw)
    need(a["a04-live.tar.gz.sha256"].decode().split()==[h,"a04-live.tar.gz"],"ARCHIVE_DIGEST")
    need(route["source_sha"]==pin and route["run_id"]==str(run) and route["run_attempt"]=="1" and
         route["result"]==act["conclusion"] and route["archive_sha256"]==h and
         route["scope"]=="NATIVE_CI_DOUBLE_NOT_OWNER_OR_PRODUCT_ACCEPTANCE" and
         route["product_acceptance"] is False and route["dispatch_authorized"] is False,"ROUTE_IDENTITY")
    f=verify_tar(raw);e=a.get("evidence.json")
    need(route["evidence_sha256"]==(sha(e) if e is not None else None),"EVIDENCE_DIGEST")
    if e is not None: need(f.get("a04_live/session/evidence.json")==e,"EVIDENCE_JOIN")
    fault=route["first_fault"];green=act["conclusion"]=="success"
    need(route["next_work"]==("READY_MVP_G01_NATIVE_RAW_QA" if green else "ANALYZE_FIRST_RED"),"ROUTE")
    if green:
        ev=decode(e);need(fault is None and ev["source_sha"]==pin and str(ev["run_id"])==str(run) and ev["product_acceptance"] is False,"GREEN_SCOPE")
    else:
        need(type(fault) is str and 0<len(fault)<=512,"FIRST_FAULT")
        if e is not None: need(decode(e).get("first_error")==fault,"FAULT_JOIN")
    return dict(source_sha=pin,run_id=run,attempt=1,job_id=act["id"],terminal_job_id=term["id"],
        artifact_id=aid,terminal_artifact_id=tid,artifact_sha256=ah,terminal_artifact_sha256=th,
        archive_sha256=h,terminal_receipt_sha256=sha(t["route.json"]),raw_files=len(f),crc_verified=True,
        result=act["conclusion"],first_fault=fault,next_work=route["next_work"],product_acceptance=False)
def relay_context(run,pin):
    m=read(f"actions/runs/{run}");path=m["path"].split("@")[0]
    need(path in (NATIVE,REPLAY),"RELAY_PATH");identity(m,run,pin,PRODUCT,path,"push")
    return path
def request(pin):
    import base64
    o=read("contents/"+REQUEST+"?ref="+pin)
    d=decode(base64.b64decode(o["content"]))
    need(set(d)=={"producer_run","producer_sha","scope"} and d["scope"]=="MVP_NATIVE_TERMINAL_REPLAY_ONLY","REPLAY_REQUEST")
    return number(str(d["producer_run"])),d["producer_sha"]
def prepare(origin,pin,relay,relay_pin):
    path=relay_context(relay,relay_pin)
    need(head(PRODUCT)==relay_pin,"PRODUCT_HEAD")
    if path==REPLAY: need(request(relay_pin)==(origin,pin),"REPLAY_BINDING")
    else: need((origin,pin)==(relay,relay_pin),"LIVE_BINDING")
    proof=collect(origin,pin,completed=path==REPLAY)
    return dict(status="MVP_RELAY_INTENT",proof=proof,controller_pin=head(CONTROLLER),
        relay_run=relay,relay_pin=relay_pin,replay=path==REPLAY,product_acceptance=False)
def dispatch(origin,pin,relay,relay_pin):
    # AUTO08 transport only: no git ref creation or product-write authority.
    # A serialized producer and attempt=1 prevent simultaneous sends; prior receiver
    # discovery fails closed. An ambiguous POST is never retried by this job.
    intent=decode(Path("mvp-relay-intent.json").read_bytes())
    need(intent==prepare(origin,pin,relay,relay_pin),"INTENT_DRIFT")
    target=intent["controller_pin"]
    aid,ah,raw=artifact(relay,f"mvp-relay-intent-{relay}")
    need(set(raw)=={"mvp-relay-intent.json"} and decode(raw["mvp-relay-intent.json"])==intent,"DURABLE_INTENT")
    page=read("actions/workflows/smartdish-qw-terminal-relay.yml/runs?branch=feat%2Fsmartdish-qw-copilot-continuation&event=workflow_dispatch&per_page=100")
    need(page["total_count"]==len(page["workflow_runs"]),"RECEIVER_PAGE_HOLD")
    if any(x.get("display_title")=="MVP native terminal "+str(origin) for x in page["workflow_runs"]):
        return dict(status="DUPLICATE_OR_UNCERTAIN_HOLD",proof=intent["proof"],product_acceptance=False)
    need(head(CONTROLLER)==target and head(PRODUCT)==relay_pin,"STALE_BEFORE_DISPATCH")
    api("actions/workflows/smartdish-qw-terminal-relay.yml/dispatches",
        dict(ref=CONTROLLER,inputs=dict(producer_kind="mvp_native",producer_run=str(origin),
          producer_sha=pin,receipt_event_id=str(relay),receipt_commit=target)))
    return dict(status="EXPLICIT_MVP_DISPATCH_ACCEPTED",proof=intent["proof"],controller_pin=target,
        relay_run=relay,replay=intent["replay"],intent_artifact_id=aid,intent_sha256=ah,product_acceptance=False)
def receive(origin,pin,relay,target,current):
    need(head(CONTROLLER)==target and os.environ["GITHUB_SHA"]==target,"CONTROLLER_PIN")
    identity(read(f"actions/runs/{current}"),current,target,CONTROLLER,RECEIVER,"workflow_dispatch")
    r=read(f"actions/runs/{relay}");relay_pin=r["head_sha"];path=relay_context(relay,relay_pin)
    need(head(PRODUCT)==relay_pin,"PRODUCT_DRIFT")
    if path==REPLAY: need(request(relay_pin)==(origin,pin),"REPLAY_BINDING")
    else: need((origin,pin)==(relay,relay_pin),"LIVE_BINDING")
    aid,ah,raw=artifact(relay,f"mvp-relay-intent-{relay}")
    need(set(raw)=={"mvp-relay-intent.json"},"INTENT_MEMBER")
    intent=decode(raw["mvp-relay-intent.json"])
    need(intent["controller_pin"]==target and intent["relay_run"]==relay and intent["relay_pin"]==relay_pin and intent["status"]=="MVP_RELAY_INTENT" and intent["product_acceptance"] is False,"INTENT_IDENTITY")
    for _ in range(24):
        if read(f"actions/runs/{relay}")["status"]=="completed":break
        time.sleep(5)
    need(read(f"actions/runs/{relay}")["status"]=="completed","RELAY_NOT_TERMINAL")
    need(jobs(relay)["mvp-relay"]["conclusion"]=="success","RELAY_JOB")
    proof=collect(origin,pin)
    need(intent["proof"]==proof,"INDEPENDENT_PROOF_DRIFT")
    return dict(status="MVP_INDEPENDENT_TERMINAL_JOIN",proof=proof,receiver_run=current,relay_run=relay,
        controller_pin=target,product_head=relay_pin,replay=path==REPLAY,ai_calls=0,
        repair_authorized=False,motion_authorized=False,product_acceptance=False,
        repair_prerequisite="HISTORY_FIRST_REQUIRED" if proof["result"]!="success" else None,
        next_work="READY_MVP_G01_NATIVE_RAW_QA" if proof["result"]=="success" else "READY_MVP_G01_FIRST_FAULT_REPAIR_ADMISSION")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","dispatch","receive"));p.add_argument("--producer-run");p.add_argument("--producer-sha");p.add_argument("--relay-run");p.add_argument("--controller-pin")
    args=p.parse_args();current=number(os.environ["GITHUB_RUN_ID"]);pin=os.environ["GITHUB_SHA"]
    need(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_RUN_ATTEMPT"]=="1","CONTEXT")
    if args.mode in ("prepare","dispatch"):
        need(os.environ["GITHUB_REF_NAME"]==PRODUCT,"PRODUCT")
        origin,source=request(pin) if relay_context(current,pin)==REPLAY else (current,pin)
        result=(prepare if args.mode=="prepare" else dispatch)(origin,source,current,pin)
    else:
        need(os.environ["GITHUB_REF_NAME"]==CONTROLLER,"CONTROLLER")
        result=receive(number(args.producer_run),args.producer_sha,number(args.relay_run),args.controller_pin,current)
    Path("mvp-relay-intent.json" if args.mode=="prepare" else "mvp-relay-result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
