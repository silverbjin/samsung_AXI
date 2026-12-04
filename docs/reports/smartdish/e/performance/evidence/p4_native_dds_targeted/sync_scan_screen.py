import pathlib,json,hashlib,time,types,collections,sys
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import LaserScan
from smartdish_e_rtf80_spool import records
from smartdish_e_perf_scan_ingress import ScanInbox,ScanReceiver
from smartdish_robot.product_runtime import ProductRuntime
root,route,out=map(pathlib.Path,sys.argv[1:]);sp=root/"session/architecture_shadow/raw/raw.spool"
with sp.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="410d13091c6e3ca607246bb5363947f0be324be019a08c0465d6df48107b7a9e"
inbox=ScanInbox();count=0
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,24007):
  if t=="/scan" and 1068250939209<=at<=1083236231659:
   inbox.observe(deserialize_message(b,LaserScan),at/1e9);count+=1
assert count==72 and inbox.latest and not inbox.error
receiver=types.SimpleNamespace(inbox=inbox)
state={"times":{}}
rt=types.SimpleNamespace(scan_input=lambda:ScanReceiver.sync(receiver,state),scan_n=0,scan_at=0)
N=300000;times=[]
for _ in range(3):
 c=time.process_time_ns();w=time.monotonic_ns()
 for i in range(N):ProductRuntime.sync_scan(rt)
 times.append(dict(cpu_s=(time.process_time_ns()-c)/1e9,wall_s=(time.monotonic_ns()-w)/1e9))
assert rt.scan_n==inbox.latest.seq and rt.scan_at==inbox.latest.receive_s and state["scan_msg"] is inbox.latest.msg
counts=collections.Counter()
p=route/"session/p3_route_safety.jsonl"
with p.open() as f:
 for line in f:counts[json.loads(line)["phase"]]+=1
mean=sum(x["cpu_s"] for x in times)/len(times)
result=dict(scope="ACTUAL_CODE_RAW_SCAN_FIXED_RECEIPT_MICROBENCH_NOT_LIVE",scan_source_count=count,source_receipt=inbox.summary(),calls_per_trial=N,trials=times,cpu_us_per_call=mean*1e6/N,guard_phase_counts=dict(counts),guard_calls=sum(counts.values()),guard_only_cpu_projection_s=mean*sum(counts.values())/N,decision="PARK_SYNC_SCAN_ONLY" if mean*sum(counts.values())/N<1 else "REVIEW",product_acceptance=False,motion=False)
out.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
