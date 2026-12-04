"""Offline replay of actual Guard rows. No ROS or product writes."""
import pathlib,json,hashlib,time,statistics,sys
p,out=map(pathlib.Path,sys.argv[1:])
with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="2ba9620f249e597856c285794dad663f3d2c1359f1eb2245ec9c35ca3f39ba42"
out.mkdir(exist_ok=False)
selected=hashlib.sha256();n=0;bytes_count=0;encode_cpu=encode_wall=write_cpu=write_wall=0;chunk=[];gaps=[];last=None
def batch(rows,f):
 global encode_cpu,encode_wall,write_cpu,write_wall
 c=time.process_time_ns();w=time.monotonic_ns()
 encoded=[json.dumps(r,allow_nan=False,separators=(",",":"))+"\n" for r in rows]
 encode_cpu+=time.process_time_ns()-c;encode_wall+=time.monotonic_ns()-w
 c=time.process_time_ns();w=time.monotonic_ns()
 for l in encoded:f.write(l)
 write_cpu+=time.process_time_ns()-c;write_wall+=time.monotonic_ns()-w
with p.open("rb") as inp,(out/"replay.jsonl").open("x",buffering=1) as f:
 for l in inp:
  r=json.loads(l)
  if r["phase"]!="p3_TO_RETURN":continue
  selected.update(l);bytes_count+=len(l);n+=1;chunk.append(r)
  if last is not None:gaps.append((r["steady_ns"]-last)/1e6)
  last=r["steady_ns"]
  if len(chunk)>=1024:batch(chunk,f);chunk.clear()
 if chunk:batch(chunk,f)
with (out/"replay.jsonl").open("rb") as f:replay=hashlib.file_digest(f,"sha256").hexdigest()
assert replay==selected.hexdigest()
result=dict(scope="ACTUAL_RAW_GUARD_WRITER_COST_SCREEN_NOT_LIVE_CRITICAL_PATH",rows=n,bytes=bytes_count,selected_sha256=selected.hexdigest(),replay_sha256=replay,exact_bytes=True,encode_cpu_s=encode_cpu/1e9,encode_wall_s=encode_wall/1e9,write_cpu_s=write_cpu/1e9,write_wall_s=write_wall/1e9,guard_interval_median_ms=statistics.median(gaps),guard_interval_p99_ms=sorted(gaps)[int(.99*len(gaps))],critical_path_gate_wall_s=19.08,product_acceptance=False)
(out/"result.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
(out/"replay.jsonl").unlink()
