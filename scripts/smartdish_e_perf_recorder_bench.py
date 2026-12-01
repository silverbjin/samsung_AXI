#!/usr/bin/env python3
"""Offline cost decomposition using exact archived CDR, no live policy changes."""
import argparse,base64,collections,gzip,hashlib,io,json,statistics,struct,tarfile,time,zlib
from pathlib import Path

PREFIX="a04_live/session/architecture_shadow/raw/"
def require(cond,code):
    if not cond:raise ValueError(code)

def sample(path,expected,limit=20000):
    with path.open("rb") as f:require(hashlib.file_digest(f,"sha256").hexdigest()==expected,"ARCHIVE_HASH")
    rows=[];h=hashlib.sha256();i=0;stride=1
    with tarfile.open(path,"r:gz") as t:
        members={m.name:m for m in t if m.isfile()}
        r=json.load(t.extractfile(members[PREFIX+"receipt.json"]))
        require(r["raw_file"]=="raw_dds.jsonl.gz" and r["recorder_integrity"]=="COMPLETE" and r["dropped"]==0,"RAW_RECEIPT")
        stride=max(1,(r["received"]+limit-1)//limit)
        with t.extractfile(members[PREFIX+r["raw_file"]]) as f,gzip.GzipFile(fileobj=f) as g:
            for line in g:
                i+=1;h.update(line);j=json.loads(line)
                require(j["seq"]==i,"RAW_SEQUENCE")
                raw=base64.b64decode(j["cdr_base64"],validate=True)
                require(hashlib.sha256(raw).hexdigest()==j["cdr_sha256"],"CDR_HASH")
                if (i-1)%stride==0:
                    rows.append((i,j["topic"],j["ros_type"],raw,j["receive_steady_ns"],line))
        require(i==r["received"]==r["written"] and h.hexdigest()==r["raw_sha256"] and len(rows)<=limit,"RAW_STREAM")
    return rows,r,stride

def original(row):
    seq,topic,typ,payload,received,_=row
    return (json.dumps(dict(seq=seq,topic=topic,ros_type=typ,receive_steady_ns=received,
        cdr_base64=base64.b64encode(payload).decode("ascii"),cdr_sha256=hashlib.sha256(payload).hexdigest()),
        sort_keys=True,allow_nan=False)+"\n").encode()

def encoder():
    # Cache only immutable JSON encoding of topic/type strings; no CDR or hash cache.
    cache={}
    def encode(row):
        seq,topic,typ,payload,received,_=row
        key=(topic,typ)
        pair=cache.get(key)
        if pair is None:
            pair=(json.dumps(typ,ensure_ascii=True).encode(),json.dumps(topic,ensure_ascii=True).encode())
            if len(cache)<256:cache[key]=pair
        return (b'{"cdr_base64": "'+base64.b64encode(payload)+b'", "cdr_sha256": "'+
            hashlib.sha256(payload).hexdigest().encode()+b'", "receive_steady_ns": '+str(received).encode()+
            b', "ros_type": '+pair[0]+b', "seq": '+str(seq).encode()+b', "topic": '+pair[1]+b'}\n')
    return encode

def measure(fn,repeat=3):
    runs=[];out=None
    for _ in range(repeat):
        t=time.perf_counter_ns();c=time.process_time_ns()
        out=fn()
        runs.append(dict(cpu_ms=(time.process_time_ns()-c)/1e6,wall_ms=(time.perf_counter_ns()-t)/1e6))
    return dict(runs=runs,cpu_median_ms=statistics.median(r["cpu_ms"] for r in runs),
                wall_median_ms=statistics.median(r["wall_ms"] for r in runs)),out

def bench(rows,repeat=3):
    require(rows and 1<=repeat<=7,"BENCH_SCOPE")
    expected=hashlib.sha256()
    for row in rows:expected.update(row[-1])
    expected=expected.hexdigest()
    def encode_all(fn):
        h=hashlib.sha256();n=0
        for row in rows:
            x=fn(row);h.update(x);n+=len(x)
        return dict(sha256=h.hexdigest(),bytes=n)
    # Measure each operation separately; hash updates on both encoders.
    result={}
    for name,fn in (("original_json",lambda:encode_all(original)),("cached_json_tokens",lambda:encode_all(encoder()))):
        metric,output=measure(fn,repeat);require(output["sha256"]==expected,"LOGICAL_BYTES")
        result[name]=metric|output
    # Compression uses original bytes; compression is measured without disk IO.
    def compress():
        sink=io.BytesIO()
        with gzip.GzipFile(fileobj=sink,mode="wb",compresslevel=1,mtime=0) as z:
            batch=bytearray()
            for row in rows:
                batch.extend(row[-1])
                if len(batch)>=65536:z.write(batch);batch.clear()
            if batch:z.write(batch)
        return sink.getvalue()
    metric,z=measure(compress,repeat);require(hashlib.sha256(gzip.decompress(z)).hexdigest()==expected,"GZIP_LOGICAL")
    result["gzip1_existing_batch"]=metric|dict(bytes=len(z),logical_sha256=expected)
    # Binary frame candidate cost only; not a live format or QA replacement.
    # Per-row metadata, exact CDR and checksum retained. Fixed length prefix and
    # metadata encoded separately. Verify round trip for every selected row.
    def binary():
        sink=io.BytesIO()
        for seq,topic,typ,raw,received,_ in rows:
            t=topic.encode();y=typ.encode()
            sink.write(struct.pack("<QQIII",seq,received,len(t),len(y),len(raw)))
            sink.write(hashlib.sha256(raw).digest());sink.write(t);sink.write(y);sink.write(raw)
        return sink.getvalue()
    metric,blob=measure(binary,repeat)
    f=io.BytesIO(blob);h=hashlib.sha256();i=0
    for row in rows:
        seq,received,tl,yl,rl=struct.unpack("<QQIII",f.read(28));digest=f.read(32)
        topic=f.read(tl).decode();typ=f.read(yl).decode();raw=f.read(rl)
        require((seq,topic,typ,raw,received)==row[:5] and hashlib.sha256(raw).digest()==digest,"BINARY_ROUNDTRIP")
        h.update(original((seq,topic,typ,raw,received,None)));i+=1
    require(not f.read(1) and h.hexdigest()==expected,"BINARY_LOGICAL")
    result["binary_framing_experiment"]=metric|dict(bytes=len(blob),logical_sha256=expected,roundtrip_rows=i)
    return dict(rows=len(rows),topic_counts=dict(collections.Counter(r[1] for r in rows)),
                cdr_bytes=sum(len(r[3]) for r in rows),logical_sha256=expected,variants=result)

def main():
    p=argparse.ArgumentParser();p.add_argument("archive",type=Path);p.add_argument("sha256")
    p.add_argument("output",type=Path);p.add_argument("--limit",type=int,default=20000);p.add_argument("--repeat",type=int,default=3);a=p.parse_args()
    require(1<=a.limit<=20000,"LIMIT")
    rows,r,stride=sample(a.archive,a.sha256,a.limit)
    result=bench(rows,a.repeat)|dict(scope="OFFLINE_COST_DECOMPOSITION_NOT_PRODUCT",source_sha=r["source_sha"],run_id=r["run_id"],source_archive_sha256=a.sha256,
                                    sample_stride=stride,full_source_rows=r["received"],motion_authorization="NONE",acceptance=False)
    with a.output.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,separators=(",",":")))
if __name__=="__main__":main()
