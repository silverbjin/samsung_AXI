"""Independent startup receipt replay from sealed archive; no control authority."""
import argparse,gzip,json,hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from smartdish_e_arch_startup_data import evaluate,safety_record
from smartdish_e_product_qa_adapter import intake
def need(ok,reason):
    if not ok:raise ValueError(reason)
def verify(root,source,run,*,owner=False):
    base=root/"session/architecture_shadow";a=json.loads((base/"startup_admitted.json").read_text())
    raw=a["raw"];safe=a["safety"];at=a["admitted_steady_s"]
    need(a["scope"]==("OWNER_NOMINAL_OBSERVATION_STARTUP_ONLY" if owner else "CI_NOMINAL_OBSERVATION_STARTUP_ONLY") and a["source_sha"]==source and a["run_id"]==run and a["motion_authorization"]=="NONE","STARTUP_ADMISSION_ID")
    need(evaluate(raw,safe,source,run,at),"STARTUP_ADMISSION_REPLAY")
    rr=json.loads((base/"raw/receipt.json").read_text())
    logical=hashlib.sha256();observations={}
    with gzip.open(base/"raw/raw_dds.jsonl.gz","rb") as stream:
        for line in stream:
            logical.update(line);r=json.loads(line);topic=r["topic"];received=r["receive_steady_ns"]/1e9
            if topic in raw["topics"] and received<=raw["steady_s"]:
                old=observations.get(topic,{"count":0});observations[topic]={"count":old["count"]+1,"at":received}
    need(logical.hexdigest()==rr["raw_sha256"] and rr["dropped"]==0,"STARTUP_RAW_RECEIPT")
    need(observations==raw["topics"],"STARTUP_RAW_ORIGINAL")
    history=gzip.decompress((base/"safety/history.jsonl.gz").read_bytes())
    rows=[json.loads(line) for line in history.splitlines()]
    match=[safety_record(r) for r in rows if r["steady_s"]==safe["steady_s"]]
    need(len(match)==1 and match[0]=={k:v for k,v in safe.items() if k not in ("writer_dropped","writer_error")} and safe["writer_dropped"]==0 and safe["writer_error"] is None,"STARTUP_TYPED_ORIGINAL")
    events=[json.loads(l) for l in (root/"session/raw_stop/nav_events.jsonl").read_text().splitlines()]
    accepted=[x["steady_ns"] for x in events if x["kind"]=="accepted"]
    need(accepted and at*1e9<min(accepted),"STARTUP_AFTER_ACCEPT")
    return dict(result="PERF06_OBSERVER_STARTUP_ORIGINAL_PASS",source_sha=source,run_id=run,admitted_steady_s=at,first_accepted_ns=min(accepted),motion_authorization="NONE")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    with TemporaryDirectory() as d:
        root,identity=intake(a.tar,a.sidecar,d);result=verify(root,a.source_sha,a.run_id)|identity
    a.out.write_text(json.dumps(result,indent=2)+"\n");print(result["result"])
