"""Independent I3 isolated DDS receipt validation. Never grants product motion."""
import argparse, collections, hashlib, json, math, re
from pathlib import Path

HEX=re.compile(r"[0-9a-f]{64}")
BINARY="8e95f276e2a6d9339556f9eb2603f0c4212f1c5254860182e9f1b5ebc5652189"
SOURCE="34a27362e104d8c4b358b11e023f23012c19010d"
RUN="20261204T100315Z-306023"
ARCHIVE="c2918715b0baf5c2bcb8010353a6c0f5de369c355f8c3d7fd35cdce8891c7b11"
def need(ok,why):
    if not ok:raise ValueError("I3_RECEIPT_"+why)
def sha(p):
    need(p.is_file() and not p.is_symlink(),"FILE")
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(p,expected):
    need(isinstance(expected,str) and HEX.fullmatch(expected) and sha(p)==expected,"HASH")
    return json.loads(p.read_bytes())
def verify_trace(lines,topics):
    sent=collections.Counter();rx=collections.Counter()
    sd={t:hashlib.sha256() for t in topics};rd={t:hashlib.sha256() for t in topics}
    ordinals=set();last={};orig_last={};rx_last={}
    for line in lines:
        f=line.rstrip("\n").split("\t")
        need(len(f)>=2 and f[1] in topics,"TRACE_TOPIC")
        k,t=f[:2]
        need((k=="S" and len(f)==7) or (k=="R" and len(f)==4),"TRACE_ROW")
        d=f[-1];need(HEX.fullmatch(d),"TRACE_DIGEST")
        if k=="S":
            i,o,b,a=map(int,f[2:6])
            need(i>=0 and i not in ordinals and 0<=o and 0<=b<=a and b>=last.get(t,0) and o>=orig_last.get(t,0),"TRACE_SEND")
            ordinals.add(i);last[t]=b;orig_last[t]=o;sent[t]+=1;sd[t].update(bytes.fromhex(d))
        else:
            at=int(f[2]);need(at>=0 and at>=rx_last.get(t,0),"TRACE_RECEIVE")
            rx_last[t]=at;rx[t]+=1;rd[t].update(bytes.fromhex(d))
    total=sum(v["count"] for v in topics.values())
    need(len(ordinals)==total and min(ordinals,default=-1)==0 and max(ordinals,default=-1)==total-1,"ORDINALS")
    for t,v in topics.items():
        need(sent[t]==rx[t]==v["count"] and sd[t].hexdigest()==rd[t].hexdigest()==v["ordered_payload_digest"],"TRACE_PARITY")
    return total
def verify(root,manifest,leg,source,claim,terminal_sha,*,binary_sha=BINARY,diagnostic_depth=None):
    need(manifest["source_sha"]==SOURCE and manifest["run_id"]==RUN and manifest["archive_sha256"]==ARCHIVE,"MANIFEST")
    topics=manifest["windows"][leg]["topics"];total=sum(v["count"] for v in topics.values())
    t=read(root/"terminal.json",terminal_sha)
    need(t["source_sha"]==source and t["claim_id"]==claim and t["leg"]==leg and t["scope"]=="ISOLATED_DDS_STARTUP_SETTLE_ONLY","IDENTITY")
    need(isinstance(binary_sha,str) and HEX.fullmatch(binary_sha),"BINARY_SHA")
    need(t["exit_code"]==0 and t["binary_sha256"]==binary_sha and t["product_acceptance"] is False and t["motion_authorization"]=="NONE","TERMINAL")
    p=root/leg
    if diagnostic_depth is not None:
        need(diagnostic_depth==16 and t.get("diagnostic_depth")==16 and binary_sha!=BINARY,"DIAGNOSTIC_DEPTH")
        log=p/"native.log"
        need(sha(log)==t.get("native.log_sha256"),"DEPTH_LOG_HASH")
        need(log.read_text().splitlines().count("MVP_I3_DIAGNOSTIC_DEPTH=16")==1,"DEPTH_LOG")
    else:
        need(binary_sha==BINARY and t.get("diagnostic_depth") is None,"DEFAULT_BINARY")
    v=read(p/"result.json",t["result.json_sha256"]);native=read(p/"native.json",t["native.json_sha256"]);pump=read(p/"pump_receipt.json",t["pump_receipt.json_sha256"])
    need(v["scope"]=="MVP_I3_ISOLATED_DDS_TRANSPORT_ONLY" and v["product_acceptance"] is False and v["motion_authorization"]=="NONE","SCOPE")
    need(v["transport_pass"] is True and not v["errors"] and not v["faults"] and v["source_records"]==total,"RESULT")
    elapsed=v["startup_settle_elapsed_s"]
    need(v["startup_settle_enabled"] is True and isinstance(elapsed,(int,float)) and math.isfinite(elapsed) and elapsed>=.25,"SETTLE")
    need(native==v["native"] and native["status"]=="COMPLETE" and native["received"]==native["committed"]==total and native["qos_events"]==0,"NATIVE")
    need(pump["error"] is None and 0<=pump["high_water_chunks"]<=pump["capacity_chunks"] and pump["high_water_chunks"]==v["pump_high_water"],"PUMP")
    need(v["sent"]=={k:x["count"] for k,x in topics.items()} and set(v["received"])==set(topics),"TOPICS")
    for k,x in topics.items():
        need(v["received"][k]==dict(count=x["count"],ordered_payload_digest=x["ordered_payload_digest"],exact=True),"RESULT_PARITY")
    trace=p/"trace.tsv";need(sha(trace)==t["trace.tsv_sha256"]==v["trace_sha256"],"TRACE_HASH")
    with trace.open() as f:need(verify_trace(f,topics)==total,"TRACE_COUNT")
    result=dict(scope="I3_ISOLATED_DDS_INDEPENDENT_REVIEW_ONLY",source_sha=source,claim_id=claim,leg=leg,terminal_sha256=terminal_sha,trace_sha256=v["trace_sha256"],records=total,settle_elapsed_s=elapsed,zero_loss=True,live_safety="NOT_RUN",product_acceptance=False,motion_authorization="NONE")
    if diagnostic_depth is not None:result.update(binary_sha256=binary_sha,diagnostic_depth=diagnostic_depth)
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--manifest-sha",required=True);p.add_argument("--leg",required=True);p.add_argument("--source",required=True);p.add_argument("--claim",required=True);p.add_argument("--terminal-sha",required=True);p.add_argument("--binary-sha",default=BINARY);p.add_argument("--diagnostic-depth",type=int,choices=[16]);a=p.parse_args()
    print(json.dumps(verify(a.root,read(a.manifest,a.manifest_sha),a.leg,a.source,a.claim,a.terminal_sha,binary_sha=a.binary_sha,diagnostic_depth=a.diagnostic_depth),indent=2))
if __name__=="__main__":main()
