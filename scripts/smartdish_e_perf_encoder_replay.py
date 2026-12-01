#!/usr/bin/env python3
"""Replay original historical raw DDS into exact canonical row encoder."""
import argparse,base64,gzip,hashlib,json,tarfile
from pathlib import Path
from smartdish_e_arch_observation import CanonicalRowEncoder
PREFIX="a04_live/session/architecture_shadow/raw/"
def need(ok,reason):
    if not ok:raise ValueError(reason)
def replay(path,sidecar,source,run):
    with path.open("rb") as f:archive_sha=hashlib.file_digest(f,"sha256").hexdigest()
    need(archive_sha==sidecar.read_text().split()[0],"ARCHIVE_SHA")
    h=hashlib.sha256();encoder=CanonicalRowEncoder();n=0;size=0;last=-1
    with tarfile.open(path,"r:gz") as t:
        receipt=json.load(t.extractfile(PREFIX+"receipt.json"))
        need(receipt["source_sha"]==source and str(receipt["run_id"])==run and
             receipt["recorder_integrity"]=="COMPLETE" and receipt["dropped"]==0 and receipt["raw_file"]=="raw_dds.jsonl.gz","RECEIPT_SCOPE")
        with t.extractfile(PREFIX+receipt["raw_file"]) as f,gzip.GzipFile(fileobj=f) as g:
            for line in g:
                j=json.loads(line);n+=1;size+=len(line)
                need(n==j["seq"] and j["receive_steady_ns"]>=last and size<=2_000_000_000,"RAW_SEQUENCE");last=j["receive_steady_ns"]
                payload=base64.b64decode(j["cdr_base64"],validate=True)
                need(hashlib.sha256(payload).hexdigest()==j["cdr_sha256"],"CDR_HASH")
                raw=encoder.encode(n,j["topic"],j["ros_type"],payload,last)
                need(raw==line,"CANONICAL_BYTE_DRIFT")
                h.update(raw)
        need(n==receipt["received"]==receipt["written"] and h.hexdigest()==receipt["raw_sha256"],"LOGICAL_SHA")
    return dict(scope="HISTORICAL_RAW_ENCODER_REPLAY_NOT_NEW_PRODUCT",source_sha=source,run_id=run,
                archive_sha256=archive_sha,rows=n,logical_bytes=size,logical_sha256=h.hexdigest(),
                byte_equal=True,cache_entries=len(encoder.tokens),acceptance=False)
def main():
    p=argparse.ArgumentParser()
    for name in ("tar","sidecar","source-sha","run-id","out"):p.add_argument("--"+name,required=True)
    a=p.parse_args();r=replay(Path(a.tar),Path(a.sidecar),a.source_sha,a.run_id)
    with Path(a.out).open("x") as f:json.dump(r,f,indent=2)
    print(json.dumps(r))
if __name__=="__main__":main()
