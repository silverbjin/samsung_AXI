#!/usr/bin/env python3
"""Full immutable archive -> framed spool -> canonical gzip; offline only."""
import argparse,base64,gzip,hashlib,json,os,tarfile,time,tempfile
from pathlib import Path
from smartdish_e_rtf80_spool import MAGIC,encode,sha,materialize,need
def replay(archive,expected,source,run,out):
    need(sha(archive)==expected,"ARCHIVE_HASH")
    prefix="a04_live/session/architecture_shadow/raw/"
    with tempfile.TemporaryDirectory(prefix="rtf80-spool-") as d,tarfile.open(archive,"r:gz") as t:
        p=Path(d)/"raw.spool";q=Path(d)/"raw.jsonl.gz"
        r=json.load(t.extractfile(prefix+"receipt.json"))
        need(r["source_sha"]==source and str(r["run_id"])==run and r["recorder_integrity"]=="COMPLETE" and r["dropped"]==0,"RAW_ID")
        h=hashlib.sha256();n=0;bytes_in=0;cpu=0;start=time.monotonic()
        with t.extractfile(prefix+r["raw_file"]) as f,gzip.GzipFile(fileobj=f) as g,p.open("xb") as stream:
            stream.write(MAGIC)
            for line in g:
                h.update(line);j=json.loads(line);n+=1;bytes_in+=len(line)
                b=base64.b64decode(j["cdr_base64"],validate=True)
                need(j["seq"]==n and hashlib.sha256(b).hexdigest()==j["cdr_sha256"],"RAW_ROW")
                c=time.process_time_ns();stream.write(encode(n,j["topic"],j["ros_type"],b,j["receive_steady_ns"]));cpu+=time.process_time_ns()-c
            stream.flush();os.fsync(stream.fileno())
        need(n==r["received"]==r["written"] and h.hexdigest()==r["raw_sha256"],"RAW_LOGICAL")
        spool_wall=time.monotonic()-start;c=time.process_time_ns();start=time.monotonic()
        m=materialize(p,q,n,sha(p),h.hexdigest())
        result=dict(scope="FULL_OWNER_ARCHIVE_SPOOL_ROUNDTRIP_NOT_PRODUCT",source_sha=source,run_id=run,archive_sha256=expected,raw_rows=n,logical_bytes=bytes_in,spool_bytes=p.stat().st_size,spool_encode_write_cpu_ns=cpu,spool_full_read_wall_s=spool_wall,materialize_cpu_ns=time.process_time_ns()-c,materialize_wall_s=time.monotonic()-start,materialized_bytes=q.stat().st_size,materialization=m,acceptance=False,motion_authorization="NONE")
        need(sha(archive)==expected,"ARCHIVE_CHANGED")
    with out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("archive","archive-sha","source-sha","run-id","out"):p.add_argument("--"+name,required=True)
    a=p.parse_args();replay(Path(a.archive),a.archive_sha,a.source_sha,a.run_id,Path(a.out))
