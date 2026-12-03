import collections,hashlib,json,pathlib,os,socket,struct,subprocess,sys,threading,time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from smartdish_e_rtf80_spool import records
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import SafetyInputState
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
from smartdish_robot.product_physics import ROBOT,POSE_PREFIX,DISH_NAMES
root,out=map(pathlib.Path,sys.argv[1:]);a=root/"session/architecture_shadow"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
sp=a/"raw/raw.spool";lib=root/"contact_projection/libsmartdish_perf_projection.so";src=root/"session/static/contact_sources.json"
assert sha(sp)=="7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063"
assert sha(lib)=="9fd0c3d9461ef5168394e4730f8f24b597d15973a61af45f66e9eaa5674e648e"
assert sha(src)=="3407edf4d8023702d99dc2c7060a109d2b6c1951c3e20b7454001fbf53950aa9"
sources=json.loads(src.read_bytes());rr=json.loads((a/"raw/native_receipt.json").read_bytes())
schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources}
schema.update({"/clock":"rosgraph_msgs/msg/Clock","/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry","/tf":"tf2_msgs/msg/TFMessage"})
for n in (ROBOT,*DISH_NAMES):schema[POSE_PREFIX+n]="tf2_msgs/msg/TFMessage"
topics=list(schema);types={t:get_message(v) for t,v in schema.items()};selected=[]
with sp.open("rb") as f:
 for seq,t,typ,b,at in records(f,rr["written"]):
  if 183766056124530<=at<=183981127891802 and t in schema and len(selected)<4096:
   assert typ==schema[t];selected.append((seq,t,b,at))
assert len(selected)==4096 and sha(sp)==rr["spool_sha256"]
expected=collections.defaultdict(list)
for seq,t,b,at in selected:expected[t].append(hashlib.sha256(b).hexdigest())
H=struct.Struct("<IQIQQQIQ");MAGIC=0x53444931;MAX_AGE=100_000_000
def fnv(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return h
class Fault(RuntimeError):pass
def need(b,code):
 if not b:raise Fault(code)
def exact(s,n):
 deadline=time.monotonic()+.2;buf=bytearray()
 while len(buf)<n:
  left=deadline-time.monotonic();need(left>0,"IPC_FRAME_TIMEOUT");s.settimeout(left)
  try:b=s.recv(n-len(buf))
  except TimeoutError:raise Fault("IPC_FRAME_TIMEOUT")
  need(b,"IPC_EOF");buf.extend(b)
 return bytes(buf)
class Reader:
 def __init__(self,session):self.session=session;self.seq=0;self.per=collections.Counter();self.last=0;self.fault=None
 def read(self,s):
  if self.fault:raise Fault("LATCHED")
  try:
   magic,session,ix,n,p,at,l,h=H.unpack(exact(s,H.size))
   need(magic==MAGIC,"MAGIC");need(session==self.session,"SESSION");need(ix<len(topics),"TOPIC");need(n==self.seq+1,"SEQ");need(p==self.per[ix]+1,"TOPIC_SEQ");need(4<=l<=2000000,"LENGTH");need(at>=self.last,"RECEIPT_REVERSED")
   b=exact(s,l);need(fnv(b)==h,"CHECKSUM");age=time.monotonic_ns()-at;need(0<=age<=MAX_AGE,"RECEIPT_AGE")
   self.seq=n;self.per[ix]=p;self.last=at
   return topics[ix],b,at,age
  except Fault as e:self.fault=str(e);raise
def frame(session=99,ix=0,n=1,p=1,at=None,b=b"test",magic=MAGIC,l=None,h=None):
 return H.pack(magic,session,ix,n,p,time.monotonic_ns() if at is None else at,len(b) if l is None else l,fnv(b) if h is None else h)+b
negative=[]
for code,packet in [("MAGIC",frame(magic=0)),("SESSION",frame(session=98)),("TOPIC",frame(ix=36)),("SEQ",frame(n=2)),("TOPIC_SEQ",frame(p=2)),("LENGTH",frame(l=2000001)),("CHECKSUM",frame(h=0)),("RECEIPT_AGE",frame(at=time.monotonic_ns()-500_000_000)),("RECEIPT_AGE",frame(at=time.monotonic_ns()+500_000_000)),("IPC_EOF",frame(l=8)),("IPC_EOF",b"short")]:
 s,p=socket.socketpair();rd=Reader(99)
 try:
  p.sendall(packet);p.shutdown(socket.SHUT_WR)
  try:rd.read(s);raise AssertionError("accepted "+code)
  except Fault as e:assert str(e)==code,(code,str(e));assert rd.seq==0
  try:rd.read(s);raise AssertionError("unlatched")
  except Fault as e:assert str(e)=="LATCHED"
  negative.append(code)
 finally:s.close();p.close()
# Duplicate and reverse receipt after a good frame; no advancement.
for code in ("SEQ","RECEIPT_REVERSED"):
 s,p=socket.socketpair();rd=Reader(99);at=time.monotonic_ns()
 try:
  p.sendall(frame(at=at));rd.read(s)
  p.sendall(frame(n=1 if code=="SEQ" else 2,p=2,at=at-1))
  try:rd.read(s);raise AssertionError(code)
  except Fault as e:assert str(e)==code and rd.seq==1
  negative.append(code)
 finally:s.close();p.close()
s,p=socket.socketpair();rd=Reader(99)
try:
 t=time.monotonic()
 try:rd.read(s);raise AssertionError("timeout accepted")
 except Fault as e:assert str(e)=="IPC_FRAME_TIMEOUT" and time.monotonic()-t<.5
 negative.append("IPC_FRAME_TIMEOUT")
finally:s.close();p.close()
# Existing safety state must use receipt timestamp, and duplicate header cannot renew it.
from rosgraph_msgs.msg import Clock
st=SafetyInputState();m=Clock();m.clock.sec=1
st.on_clock(m,10.0);st.on_clock(m,20.0);assert st.values["clock"]["at"]==10.0
m.clock.sec=2;st.on_clock(m,21.0);assert st.values["clock"]["at"]==21.0
m.clock.sec=1;st.on_clock(m,22.0);assert st.faults["ARCH_CLOCK_EPOCH_REVERSED"]==1 and st.values["clock"]["at"]==21.0
def clean(proc):
 if proc and proc.poll() is None:
  proc.terminate()
  try:proc.wait(timeout=3)
  except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=3)
rclpy.init();results=[json.loads((out/"A_paced/receipt.json").read_bytes()),dict(mode="B_paced",status="HOLD_INCOMPLETE",native=json.loads((out/"B_paced/native.json").read_bytes()),harness_error="child.wait(timeout=5) expired; finally closed socket and terminated child; native terminal INCOMPLETE; Python consumer partial state not captured",sent=None,per_topic_exact=False)]
try:
 for mode in ("B_backpressure","B_disconnect"):
  d=out/mode;d.mkdir();prefix="/p4_contract/"+mode
  pub=rclpy.create_node("p4_contract_pub_"+mode);sub=None;ex=None;child=None;s=None;thread=None;log=None
  done=threading.Event();errors=[];hashes=collections.defaultdict(list);ages=[];cpu=[0];state=SafetyInputState();state.active=True;projection=Projection(lib,sha(lib));session=123456789
  def accept(t,b,at,age):
   hashes[t].append(hashlib.sha256(b).hexdigest());ages.append(age)
   if t in sources:state.on_contact(projection.decode(b),t,sources[t],at/1e9)
   elif t in ("/clock","/scan","/odom"):
    m=deserialize_message(b,types[t]);getattr(state,"on_"+t[1:])(m,at/1e9)
  def reader():
   c=time.thread_time_ns()
   try:
    if mode=="A_paced":
     while not done.is_set() and len(ages)<len(selected):ex.spin_once(timeout_sec=.02)
    else:
     rd=Reader(session)
     while not done.is_set() and len(ages)<len(selected):
      t,b,at,age=rd.read(s);accept(t,b,at,age)
   except Exception as e:errors.append(repr(e))
   finally:cpu[0]=(time.thread_time_ns()-c)/1e9
  try:
   assert not pub.get_publishers_info_by_topic("/cmd_vel")
   pubs={t:pub.create_publisher(types[t],prefix+t,qos_profile_sensor_data) for t in topics}
   if mode=="A_paced":
    sub=rclpy.create_node("p4_contract_python")
    def cb(b,t):
     at=time.monotonic_ns();accept(t,b,at,0)
    subs=[sub.create_subscription(types[t],prefix+t,lambda b,t=t:cb(b,t),qos_profile_sensor_data,raw=True) for t in topics]
    ex=PersistentSafetyExecutor(sub)
   else:
    s,p=socket.socketpair()
    if mode=="B_backpressure":p.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096)
    args=[str(out/"build/p4_native_ingress"),str(p.fileno()),str(len(selected)),str(d/"ready"),str(d/"native.json"),str(session)]
    for t in topics:args.extend([prefix+t,schema[t]])
    log=(d/"native.log").open("wb");child=subprocess.Popen(args,pass_fds=(p.fileno(),),stdout=log,stderr=log);p.close()
    end=time.monotonic()+10
    while not (d/"ready").exists():assert child.poll() is None and time.monotonic()<end,"READY";time.sleep(.02)
   end=time.monotonic()+10
   while not all(p.get_subscription_count()==1 for p in pubs.values()):assert time.monotonic()<end,"MATCH";time.sleep(.02)
   if s:s.sendall(b"S");assert exact(s,1)==b"R";time.sleep(.25)
   if mode=="B_disconnect":s.close();s=None
   c=time.process_time_ns();w=time.monotonic_ns();sent=0
   if mode.endswith("paced"):
    thread=threading.Thread(target=reader);thread.start()
    origin=selected[0][3]
    for _,t,b,at in selected:
     target=w+at-origin
     delay=(target-time.monotonic_ns())/1e9
     if delay>0:time.sleep(delay)
     pubs[t].publish(b);sent+=1
     if errors:break
    thread.join(timeout=3)
    if thread.is_alive():done.set();thread.join(timeout=1)
    assert not thread.is_alive()
   else:
    for _,t,b,at in selected[:256]:
     if child.poll() is not None:break
     pubs[t].publish(b);sent+=1;time.sleep(.001)
   if child:
    rc=child.wait(timeout=5);native=json.loads((d/"native.json").read_bytes())
   else:rc=0;native=None
   wall=(time.monotonic_ns()-w)/1e9;process=(time.process_time_ns()-c)/1e9
   snap=state.snapshot()
   def normalize(v):
    if isinstance(v,dict):return {k:normalize(x) for k,x in v.items() if k not in ("at","scan_at","odom_at")}
    if isinstance(v,list):return [normalize(x) for x in v]
    return v
   row=dict(mode=mode,sent=sent,received=len(ages),per_topic_exact=dict(hashes)==dict(expected),errors=errors,native_rc=rc,native=native,wall_s=wall,python_process_cpu_s=process,python_reader_cpu_s=cpu[0],max_age_ms=max(ages,default=0)/1e6,p99_age_ms=sorted(ages)[int(.99*len(ages))]/1e6 if ages else None,state_sha256=hashlib.sha256(json.dumps(normalize(snap),sort_keys=True,allow_nan=False).encode()).hexdigest(),input_faults=snap["input_faults"],contact_fault=snap["contact"]["fault"])
   if mode=="B_backpressure":row["expected_fault_pass"]=rc==2 and native["fault"]=="IPC_BACKPRESSURE" and native["committed"]<native["received"]
   if mode=="B_disconnect":row["expected_fault_pass"]=rc==2 and native["fault"]=="IPC_DISCONNECTED"
   results.append(row);(d/"receipt.json").write_text(json.dumps(row,sort_keys=True,indent=2)+"\n");print("ARM",json.dumps(row),flush=True)
  finally:
   done.set()
   if thread and thread.is_alive():thread.join(timeout=1)
   if s:s.close()
   clean(child)
   if log:log.close()
   if ex:ex.close()
   if sub:sub.destroy_node()
   pub.destroy_node()
finally:rclpy.shutdown()
result=dict(scope="NATIVE_INGRESS_INTERFACE_COMPONENT_QUALIFICATION_NOT_PRODUCT",source_sha=rr["source_sha"],run_id=rr["run_id"],spool_sha256=sha(sp),binary_sha256=sha(out/"build/p4_native_ingress"),selected_records=len(selected),selected_span_s=(selected[-1][3]-selected[0][3])/1e9,subscriptions=len(topics),negative_frame_tests=negative,duplicate_header_and_epoch_test="PASS",arms=results,product_acceptance=False,motion_authorization="NONE",limitations=["Paced original recorder receipt intervals, one sender, multi-topic overlapping DDS delivery, not actual live Safety Shadow subscription timing. Per-topic payload SHA order, no cross-topic global order equivalence. Diagnostic 100ms IPC age and 20ms write deadline not product gates. Actual safety state uses native receipt time for clock/scan/odom/contact, pose/TF payload checked only. Full CM/lifecycle/timer/TF/registration/heartbeat/identity integration and DDS event injection pending. SensorDataQoS best effort cannot prove no upstream loss using bridge sequence. FNV noncryptographic payload corruption check, session token not authentication."])
p=out/"result.json";p.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print("RESULT_SHA256",sha(p))
