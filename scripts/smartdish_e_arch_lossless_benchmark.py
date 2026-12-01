"""Replay original actual RED contact records and 64 MiB of raw JSONL.
Microbenchmark only; no causal inference about Gazebo/CI resource contention.
"""
import argparse,collections,gzip,hashlib,io,json,tempfile,time
from pathlib import Path
from functools import lru_cache
from smartdish_a04_motion import contact_category
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,receipt=intake(a.tar,a.sidecar,d);s=root/"session"
        src=json.loads((s/"static/contact_sources.json").read_text())
        contacts=[json.loads(x) for x in (s/"contacts.jsonl").open()]
        keys=[(r["topic"],r["collision1"],r["collision2"]) for r in contacts]
        def cat(t,a,b):return contact_category(src[t],a,b)
        cached=lru_cache(maxsize=256)(cat)
        t=time.process_time();before=[cat(*k) for k in keys];plain=time.process_time()-t
        t=time.process_time();after=[cached(*k) for k in keys];memo=time.process_time()-t
        assert before==after==[r["category"] for r in contacts]
        b=[];n=0
        with gzip.open(s/"architecture_shadow/raw/raw_dds.jsonl.gz","rb") as f:
            while n<64*1024*1024:
                row=f.readline()
                if not row:break
                b.append(row);n+=len(row)
        def run(batch):
            t=time.process_time();out=io.BytesIO();h=hashlib.sha256()
            with gzip.GzipFile(fileobj=out,mode="wb",compresslevel=1,mtime=0) as f:
                buf=bytearray()
                for row in b:
                    if not batch:f.write(row);h.update(row);continue
                    buf.extend(row)
                    if len(buf)>=65536:f.write(buf);h.update(buf);buf.clear()
                if buf:f.write(buf);h.update(buf)
            return dict(cpu_s=time.process_time()-t,logical_sha256=h.hexdigest(),gzip_sha256=hashlib.sha256(out.getbuffer()).hexdigest(),gzip_bytes=len(out.getbuffer()))
        timings=[dict(per_row=run(False),batch=run(True)) for _ in range(2)]
        assert all(x["per_row"]["logical_sha256"]==x["batch"]["logical_sha256"] and x["per_row"]["gzip_sha256"]==x["batch"]["gzip_sha256"] for x in timings)
        result=receipt|dict(scope="ACTUAL_ARCHIVE_MICROBENCHMARK_NOT_GAZEBO_PERFORMANCE",contacts=len(keys),unique_pairs=len(set(keys)),contact_categories_identical=True,contact_cpu_s=dict(baseline=plain,memoized=memo),raw_rows=len(b),raw_bytes=n,compression=timings,result="LOSSLESS_REPLAY_PASS")
        a.out.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
