"""Offline raw timing and resource evidence review. No safety/release authority.
Original header time and callback steady time stay distinct.
"""
import argparse,base64,collections,gzip,hashlib,json,math,struct,tempfile
from pathlib import Path
TOPICS=("/clock","/odom","/scan")
def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def rows(p):return [json.loads(x) for x in p.open()]
def stamp(cdr):
    # ROS2 XCDR1 little/big endian header/Clock start with sec:int32,nanosec:uint32.
    need(len(cdr)>=12 and cdr[:2] in (b"\x00\x01",b"\x00\x00"),"TIMING_CDR_ENCAPSULATION")
    sec,nsec=struct.unpack_from("<iI" if cdr[:2]==b"\x00\x01" else ">iI",cdr,4)
    need(sec>=0 and 0<=nsec<1_000_000_000,"TIMING_STAMP")
    return sec*1_000_000_000+nsec
def timing(data):
    need(len(data)>=2,"TIMING_COVERAGE")
    gaps=[b[0]-a[0] for a,b in zip(data,data[1:])]
    sim_gaps=[b[1]-a[1] for a,b in zip(data,data[1:])]
    need(all(x>=0 for x in gaps),"TIMING_RECEIVE_REVERSED")
    i=max(range(len(gaps)),key=gaps.__getitem__)
    v=sorted(gaps)
    return dict(samples=len(data),rtf=(data[-1][1]-data[0][1])/(data[-1][0]-data[0][0]),
        p99_gap_ms=v[math.floor(.99*(len(v)-1))]/1e6,max_gap_ms=gaps[i]/1e6,
        max_gap_start_steady_ns=data[i][0],max_gap_end_steady_ns=data[i+1][0],
        max_gap_sim_delta_ns=sim_gaps[i],over_300ms=sum(x>300_000_000 for x in gaps),
        over_800ms=sum(x>800_000_000 for x in gaps),reversed_headers=sum(x<0 for x in sim_gaps),
        duplicate_headers=sum(x==0 for x in sim_gaps))
def kv(text):
    out={}
    if not text.get("available"):return out
    for line in text["text"].splitlines():
        w=line.split()
        if len(w)==2 and w[1].isdigit():out[w[0]]=int(w[1])
    return out
def resource_review(a,source,run,windows,fault_ns):
    rp=a/"resource_receipt.json";fp=a/"resource_samples.jsonl"
    if not rp.is_file() and not fp.is_file():return dict(status="NOT_RECORDED_HISTORICAL",causal_proof=False)
    receipt=js(rp);data=rows(fp)
    need(receipt["source_sha"]==source and receipt["run_id"]==run and receipt["stopped"] and receipt["error"] is None and receipt["samples"]==len(data)>1,"TIMING_RESOURCE_RECEIPT")
    prev=None;groups={};cpu=[];near=[];max_read=0
    procs=js(a/"processes.json")["children"];names={v["pid"]:k for k,v in procs.items()}
    for i,x in enumerate(data,1):
        need(x["source_sha"]==source and x["run_id"]==run and x["seq"]==i and x["end_ns"]>=x["steady_ns"],"TIMING_RESOURCE_ID")
        max_read=max(max_read,x["end_ns"]-x["steady_ns"])
        if prev:
            dt=x["steady_ns"]-prev["steady_ns"];need(dt>0 and x["clock_ticks_per_s"]==prev["clock_ticks_per_s"],"TIMING_RESOURCE_EPOCH")
            old={(p["pid"],p["start_ticks"]):p for p in prev["processes"]}
            sample=[]
            for p in x["processes"]:
                ident=(p["pid"],p["start_ticks"]);q=old.get(ident)
                if not q:continue
                ticks=p["user_ticks"]+p["system_ticks"]-q["user_ticks"]-q["system_ticks"]
                need(ticks>=0,"TIMING_CPU_REVERSE")
                value=ticks/x["clock_ticks_per_s"]/(dt/1e9)
                label=names.get(p["pid"],"session" if p["pid"]==x["root_pid"] else p["comm"])
                k=f'{label}:{p["pid"]}:{p["start_ticks"]}'
                g=groups.setdefault(k,dict(comm=p["comm"],label=label,samples=0,cpu_s=0.,observed_s=0.,max_cores=0.))
                g["samples"]+=1;g["cpu_s"]+=ticks/x["clock_ticks_per_s"];g["observed_s"]+=dt/1e9;g["max_cores"]=max(g["max_cores"],value)
                sample.append(dict(label=label,pid=p["pid"],cpu_cores=value))
            a0,a1=kv(prev["cpu_stat"]),kv(x["cpu_stat"])
            cg={k:a1[k]-a0[k] for k in ("usage_usec","nr_throttled","throttled_usec") if k in a0 and k in a1}
            row=dict(start_ns=prev["steady_ns"],end_ns=x["steady_ns"],cgroup_delta=cg,
                processes=sample,cpu_pressure=x["cpu_pressure"],io_pressure=x["io_pressure"])
            cpu.append(row)
            if fault_ns is not None and prev["steady_ns"]<=fault_ns+2_000_000_000 and x["steady_ns"]>=fault_ns-2_000_000_000:near.append(row)
        prev=x
    for g in groups.values():g["mean_cores"]=g["cpu_s"]/g["observed_s"]
    return dict(status="RECORDED",samples=len(data),max_read_ms=max_read/1e6,
        cpu_max=data[0]["cpu_max"],cgroup_intervals=len(cpu),cgroup_throttled_events=sum(x["cgroup_delta"].get("nr_throttled",0) for x in cpu),
        cgroup_throttled_usec=sum(x["cgroup_delta"].get("throttled_usec",0) for x in cpu),
        cgroup_counter_coverage=sum(bool(x["cgroup_delta"]) for x in cpu),processes=groups,
        near_fault=near,causal_proof=False)
def audit(root,source,run):
    p=Path(root)/"session";a=p/"architecture_shadow";e=js(p/"evidence.json")
    need(e["source_sha"]==source and str(e["run_id"])==run,"TIMING_SOURCE")
    ev=rows(p/"raw_stop/nav_events.jsonl")
    windows={}
    for q in ev:
        need(q["source_sha"]==source and q["run_id"]==run,"TIMING_NAV_ID")
        uid=q["goal_uuid"]
        if q["kind"]=="accepted":need(uid not in windows,"TIMING_DUP_GOAL");windows[uid]=dict(leg=q["leg"],start=q["steady_ns"],goal_uuid=uid)
        elif q["kind"]=="terminal":windows[uid]["terminal"]=q["steady_ns"];windows[uid]["terminal_status"]=q["terminal_status"]
        elif q["kind"]=="stop_verified":windows[uid]["stop"]=q["steady_ns"]
    # Incomplete active windows are explicit, not silently counted as terminal.
    complete=[w for w in windows.values() if "stop" in w and "terminal" in w]
    need(bool(complete) and all(w["start"]<w["terminal"]<w["stop"] for w in complete),"TIMING_NAV_WINDOW")
    data=collections.defaultdict(list);raw=js(a/"raw/receipt.json")
    h=hashlib.sha256();count=0;prev=0
    with gzip.open(a/"raw/raw_dds.jsonl.gz","rb") as f:
        for b in f:
            h.update(b);count+=1;q=json.loads(b);t=q["receive_steady_ns"]
            need(q["seq"]==count and t>=prev,"TIMING_RAW_ORDER");prev=t
            topic=q["topic"]
            if topic not in TOPICS:continue
            cdr=base64.b64decode(q["cdr_base64"],validate=True)
            need(hashlib.sha256(cdr).hexdigest()==q["cdr_sha256"],"TIMING_CDR_SHA")
            st=stamp(cdr)
            for w in complete:
                if w["start"]<=t<=w["stop"]:data[(w["goal_uuid"],topic)].append((t,st));break
    need(raw["source_sha"]==source and raw["run_id"]==run and h.hexdigest()==raw["raw_sha256"] and count==raw["written"]==raw["received"] and raw["dropped"]==0,"TIMING_RAW_RECEIPT")
    result=[]
    for w in complete:
        result.append(w|dict(topics={k:timing(data[(w["goal_uuid"],k)]) for k in TOPICS}))
    fault=p/"first-fault.json";t=js(fault)["steady_ns"] if fault.is_file() else None
    return dict(scope="RAW_TIMING_AND_RESOURCE_DIAGNOSTIC_NOT_SAFETY",source_sha=source,run_id=run,
        raw_rows=count,legs=result,incomplete_goal_uuids=[uid for uid,w in windows.items() if w not in complete],
        resource=resource_review(a,source,run,complete,t),first_fault_steady_ns=t,
        result="TIMING_REVIEW_COMPLETE",motion_authorization="NONE",release_status="NOT_A_RELEASE_GATE")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,receipt=intake(a.tar,a.sidecar,d);r=audit(root,a.source_sha,a.run_id)|receipt
    a.out.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(json.dumps({k:r[k] for k in ("source_sha","run_id","raw_rows","legs","result")}))
if __name__=="__main__":main()
