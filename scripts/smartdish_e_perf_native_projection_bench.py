#!/usr/bin/env python3
"""Offline native-vs-Python ROS projection benchmark. Not production code."""
import argparse,collections,ctypes,hashlib,json,statistics,struct,time
from pathlib import Path
from types import SimpleNamespace as NS
from smartdish_e_perf_safety_archive_audit import audit
from smartdish_e_arch_safety_inputs import SafetyInputState

def need(ok,reason):
    if not ok:raise RuntimeError(reason)

def python_project(kind,payload):
    from rclpy.serialization import deserialize_message
    from rosgraph_msgs.msg import Clock
    from ros_gz_interfaces.msg import Contacts
    m=deserialize_message(payload,Clock if kind==0 else Contacts)
    st=m.clock if kind==0 else m.header.stamp
    return (st.sec,st.nanosec,() if kind==0 else tuple((str(c.collision1.name),str(c.collision2.name)) for c in m.contacts))

class Native:
    def __init__(self,path):
        self.lib=ctypes.CDLL(str(path.resolve()))
        self.fn=self.lib.smartdish_project
        self.fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
        self.fn.restype=ctypes.c_int
        self.buffer=ctypes.create_string_buffer(2_000_000)
    def __call__(self,kind,payload):
        n=self.fn(kind,payload,len(payload),self.buffer,len(self.buffer))
        need(12<=n<=len(self.buffer),"NATIVE_PROJECT:"+str(n))
        raw=ctypes.string_at(self.buffer,n)
        sec,ns,count=struct.unpack_from("<iII",raw)
        i=12;names=[]
        for _ in range(count):
            pair=[]
            for _ in range(2):
                length=struct.unpack_from("<I",raw,i)[0];i+=4
                need(i+length<=n,"PROJECTION_BOUND")
                pair.append(raw[i:i+length].decode("utf-8"));i+=length
            names.append(tuple(pair))
        need(i==n,"PROJECTION_TAIL")
        return sec,ns,tuple(names)

def state_for(rows,values,sources):
    state=SafetyInputState();state.active=True
    for (topic,at,_),(sec,ns,pairs) in zip(rows,values):
        st=NS(sec=sec,nanosec=ns)
        if topic=="/clock":state.on_clock(NS(clock=st),at/1e9)
        else:state.on_contact(NS(header=NS(stamp=st),contacts=[
            NS(collision1=NS(name=a),collision2=NS(name=b)) for a,b in pairs]),topic,sources[topic],at/1e9)
    return state.snapshot()

def main():
    p=argparse.ArgumentParser()
    for name in ("archive","archive-sha","source-sha","run-id","library","out"):p.add_argument("--"+name,required=True)
    a=p.parse_args();_,rows,sources=audit(Path(a.archive),a.archive_sha,a.source_sha,a.run_id)
    native=Native(Path(a.library));fns={"python":python_project,"native":native}
    # First prove field equality before measuring; no manual CDR parsing.
    reference=[python_project(0 if t=="/clock" else 1,b) for t,_,b in rows]
    actual=[native(0 if t=="/clock" else 1,b) for t,_,b in rows]
    need(reference==actual,"PROJECTION_DRIFT")
    expected_state=state_for(rows,reference,sources)
    need(expected_state==state_for(rows,actual,sources),"STATE_DRIFT")
    groups={"all":list(range(len(rows)))}
    for i,(topic,_,_) in enumerate(rows):groups.setdefault(topic,[]).append(i)
    results={}
    for name,indices in groups.items():
        measurements=collections.defaultdict(list)
        for mode in ("python","native","native","python","python","native"):
            fn=fns[mode];start=time.process_time_ns()
            values=[fn(0 if rows[i][0]=="/clock" else 1,rows[i][2]) for i in indices]
            elapsed=time.process_time_ns()-start
            need(values==[reference[i] for i in indices],"REPEAT_DRIFT")
            measurements[mode].append(elapsed/1e6)
        results[name]=dict(rows=len(indices),python_cpu_ms=measurements["python"],native_cpu_ms=measurements["native"],
            python_median_ms=statistics.median(measurements["python"]),native_median_ms=statistics.median(measurements["native"]))
    # Compare an actual positive contact message and bounded/invalid calls.
    payload=next(b for t,_,b in rows if t!="/clock")
    small=ctypes.create_string_buffer(12)
    need(native.fn(1,payload,len(payload),small,len(small))<0,"SMALL_OUTPUT_ACCEPTED")
    need(native.fn(9,payload,len(payload),native.buffer,len(native.buffer))<0,"INVALID_KIND_ACCEPTED")
    need(native.fn(1,b"",0,native.buffer,len(native.buffer))<0,"EMPTY_INPUT_ACCEPTED")
    result=dict(scope="OFFLINE_NATIVE_ROS_PROJECTION_EXPERIMENT_NOT_PRODUCT",source_sha=a.source_sha,run_id=a.run_id,
        archive_sha256=a.archive_sha,library_sha256=hashlib.sha256(Path(a.library).read_bytes()).hexdigest(),
        rows=len(rows),field_equality=True,state_equality=True,results=results,
        contact_counts=expected_state["contact"]["counts"],contact_categories=expected_state["contact"]["categories"],
        contact_fault=expected_state["contact"]["fault"],input_faults=expected_state["input_faults"],
        bounded_negative_cases=3,motion_authorization="NONE",acceptance=False)
    with Path(a.out).open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,separators=(",",":")))
if __name__=="__main__":main()
