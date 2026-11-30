"""Independent shadow evidence review after existing B QA; no ROS control imports."""
import argparse,base64,gzip,hashlib,json,tempfile
from collections import Counter
from pathlib import Path
from smartdish_e_arch_session_shadow import manifest as expected_manifest
from smartdish_e_product_mode import AI_TOPICS

def need(ok,reason):
    if not ok:raise ValueError(reason)
def js(p):return json.loads(p.read_text())
def review(root,source,run):
    p=root/"session/architecture_shadow"
    proc=js(p/"processes.json");manifest=js(p/"manifest.json")
    rec=js(p/"raw/receipt.json")
    need(proc["source_sha"]==rec["source_sha"]==source and str(proc["run_id"])==str(rec["run_id"])==str(run),"ARCH_LIVE_ID")
    need(not proc["errors"] and set(proc["children"])=={"recorder","tf"} and
         all(x["early_exit"] is None and not x["forced"] and x["exit"]==0 for x in proc["children"].values()),"ARCH_LIVE_CHILD_EXIT")
    need(rec["recorder_integrity"]=="COMPLETE" and rec["dropped"]==0,"ARCH_LIVE_RECORDER_LOSS")
    topics={x["topic"]:x for x in manifest}
    need(len(topics)==len(manifest),"ARCH_LIVE_MANIFEST")
    sources=js(root/"session/static/contact_sources.json")
    e=js(root/"session/evidence.json");ai_enabled=e.get("ai_enabled",True)
    need(manifest==expected_manifest(sources,ai_enabled),"ARCH_LIVE_MANIFEST_SOURCE_DRIFT")
    need(js(p/"raw/ready.json")["topics"]==sorted(topics),"ARCH_LIVE_SUBSCRIPTION_COVERAGE")
    need(rec.get("raw_file")=="raw_dds.jsonl.gz" and rec.get("raw_compression")=="gzip","ARCH_LIVE_RAW_FORMAT")
    counts=Counter();h=hashlib.sha256();last=0;logical_bytes=0
    with gzip.open(p/"raw/raw_dds.jsonl.gz","rb") as f:
        for i,line in enumerate(f,1):
            logical_bytes+=len(line)
            need(logical_bytes<=2_000_000_000 and len(line)<=16_000_000,"ARCH_LIVE_LOGICAL_LIMIT")
            h.update(line);row=json.loads(line);topic=row["topic"]
            need(row["seq"]==i and row["receive_steady_ns"]>=last and topic in topics and row["ros_type"]==topics[topic]["type"],"ARCH_LIVE_RAW_SEQUENCE")
            need(hashlib.sha256(base64.b64decode(row["cdr_base64"],validate=True)).hexdigest()==row["cdr_sha256"],"ARCH_LIVE_CDR_HASH")
            last=row["receive_steady_ns"];counts[topic]+=1
    need(h.hexdigest()==rec["raw_sha256"] and sum(counts.values())==rec["received"]==rec["written"],"ARCH_LIVE_RAW_HASH")
    missing=sorted(k for k,v in topics.items() if v["required"] and not counts[k])
    need(not missing,"ARCH_LIVE_REQUIRED_TOPICS:"+str(missing))
    if not ai_enabled:need(not any(counts["/collection/"+k] for k in AI_TOPICS),"ARCH_LIVE_OFF_AI_DDS")
    # Event-only contacts may legitimately be silent. Positive existing witness
    # observations still require independent capture; B remains the physical oracle.
    progress=js(root/"session/moving_progress.json")
    need(len(progress["accepted"])==len(progress["legs"])==3 and all(x["result"]=="SUCCEEDED" for x in progress["legs"]),"ARCH_LIVE_MISSION_INCOMPLETE")
    witness=progress["witness"]
    need(set(witness["contact_callback_counts"])==set(sources),"ARCH_LIVE_WITNESS_CONTACT_CONFIG")
    need(witness["contact_silence_policy"]=="EVENT_ONLY_NOT_NEGATIVE_EVIDENCE","ARCH_LIVE_CONTACT_SCOPE")
    positive=[k for k,v in witness["contact_callback_counts"].items() if v>0]
    need(set(positive)<=set(sources) and all(counts[k]>0 for k in positive),"ARCH_LIVE_POSITIVE_CONTACT_MISSING")
    samples=0;exact=0;pose_counts=Counter();missing_edges=Counter()
    with (p/"tf/history.jsonl").open() as f:
        for line in f:
            row=json.loads(line);samples+=1
            need(row["motion_authorization"]=="NONE","ARCH_LIVE_AUTH")
            for name in row["latest"]:pose_counts[name]+=1
            cur=row["current"]
            if cur:
                exact+=int(cur["complete"])
                for name,x in cur["edges"].items():
                    if not x["available"]:missing_edges[name]+=1
    need(samples>0 and exact>0 and len(pose_counts)==4,"ARCH_LIVE_TF_INPUT_COVERAGE")
    return dict(scope="REAL_PRODUCT_SHADOW_OBSERVATION_ONLY",source_sha=source,run_id=run,
        raw_topic_counts=dict(counts),raw_sha256=h.hexdigest(),samples=samples,current_exact=exact,
        missing_edges=dict(missing_edges),pose_counts=dict(pose_counts),motion_authorization="NONE",
        existing_live_guard="UNCHANGED",safety_equivalence="NOT_PROVEN",result="OBSERVATION_INTEGRITY_PASS")
def main():
    from smartdish_e_product_qa_adapter import intake
    a=argparse.ArgumentParser()
    for k in ("tar","sidecar","out","source-sha","run-id"):a.add_argument("--"+k,required=True)
    p=a.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,identity=intake(p.tar,p.sidecar,d)
        result=review(root,p.source_sha,p.run_id)|identity
    Path(p.out).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result))
if __name__=="__main__":main()
