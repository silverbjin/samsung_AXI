#!/usr/bin/env python3
"""Independent phase review of I5 actual Owner server probe, no runtime launch.
Preserves original raw RED; complete goal-window intersections only.
"""
import argparse,bisect,collections,csv,hashlib,json,math,pathlib,re,statistics,tarfile
NS=1_000_000
PURPOSE="I5_FULL_OWNER_ACTUAL_SERVER_PHASE_ATTRIBUTION"
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(p):
    with pathlib.Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read_json(p):return json.loads(p.read_text())
def jsonl(p):
    with p.open() as f:return [json.loads(x) for x in f if x.strip()]
def raw_rows(p,sep,keys=None):
    # Only final malformed record may be excluded. All internal corruption fails.
    with p.open() as f:
        reader=csv.DictReader(f,delimiter=sep);rows=list(reader)
    out=[];tail=0
    for i,x in enumerate(rows):
        try:
            need(None not in x and all(v is not None for v in x.values()),"incomplete row")
            r={k:int(x[k]) for k in keys} if keys is not None else {k:int(v) for k,v in x.items()}
        except (ValueError,TypeError,KeyError):
            need(i==len(rows)-1,"interior raw corruption "+p.name);tail+=1;continue
        out.append(r)
    need(bool(out),"no rows "+p.name)
    return out,tail
def continuous(rows,key,step=1):
    need(all(b[key]-a[key]==step for a,b in zip(rows,rows[1:])),"noncontinuous "+key)
def review_phase(ph,world,sched,ecm,lo,hi):
    # Include endpoints and calculate intervals, not rows, as step denominators.
    left=bisect.bisect_left([x["sim_ns"] for x in ph],lo)
    right=bisect.bisect_right([x["sim_ns"] for x in ph],hi)
    x=ph[left:right]
    need(len(x)>=101 and x[0]["sim_ns"]==lo and x[-1]["sim_ns"]==hi,"phase endpoint coverage")
    continuous(x,"sim_ns",NS);continuous(x,"iteration")
    n=len(x)-1;ww=[]
    for a in x:
        w=world.get(a["world_seq"])
        need(w is not None and a["world_calls"]==w["solver_calls"]==1 and a["tid"]==w["tid"] and a["cpu_ns"]>=w["world_cpu_ns"]>=w["solver_cpu_ns"]>=0,"world nesting")
        need(ecm.get(a["sim_ns"])==a["iteration"],"ECM step join")
        ww.append(w)
    c=[b["cpu_entry_ns"]-a["cpu_entry_ns"] for a,b in zip(x,x[1:])]
    raw=[b["raw_entry_ns"]-a["raw_entry_ns"] for a,b in zip(x,x[1:])]
    need(all(v>0 for v in c+raw) and all(v>=a["cpu_ns"] for v,a in zip(c,x)),"main CPU inclusion")
    def mean_us(z):return statistics.mean(z)/1000
    m=mean_us(c);w=mean_us(raw);p=mean_us([a["cpu_ns"] for a in x[:-1]])
    # scheduler clock and thread CPU are different clocks; report, do not force equality
    ss=[a for a in sched if lo<=a["sim_ns"]<=hi]
    need(len(ss)>=2 and all(a["read_ok"]==1 and a["tid"]==x[0]["tid"] for a in ss),"scheduler coverage")
    continuous(ss,"iteration",100);continuous(ss,"sim_ns",100*NS)
    need(all(ss[-1][k]>=ss[0][k] for k in ("runtime_ns","wait_ns","timeslices","cpu_ns","raw_ns")),"scheduler counter order")
    for a,b in zip(ss,ss[1:]):
        need(all(b[k]>=a[k] for k in ("runtime_ns","wait_ns","timeslices","cpu_ns","raw_ns")),"scheduler counter regression")
    steps=ss[-1]["iteration"]-ss[0]["iteration"]
    delta={k:(ss[-1][k]-ss[0][k])/steps/1000 for k in ("runtime_ns","wait_ns","cpu_ns","raw_ns")}
    return dict(sim_start_ns=lo,sim_end_ns=hi,intervals=n,main_cpu_us=m,physics_cpu_us=p,main_outside_physics_cpu_us=m-p,world_cpu_us=mean_us([a["world_cpu_ns"] for a in ww[:-1]]),solver_cpu_us=mean_us([a["solver_cpu_ns"] for a in ww[:-1]]),raw_wall_us=w,raw_rtf=1000/w,raw_minus_thread_cpu_us=w-m,cpu_gt_raw_intervals=sum(a>b for a,b in zip(c,raw)),scheduler=dict(samples=len(ss),covered_steps=steps,**delta,read_cpu_us=mean_us([a["read_cpu_ns"] for a in ss]),read_raw_us=mean_us([a["read_raw_ns"] for a in ss]),clock_residual_us=delta["raw_ns"]-delta["runtime_ns"]-delta["wait_ns"],scope="SCHEDSTAT_COUNTER_DELTAS_NOT_EXACT_WALL_PARTITION"))
def verify_archive(root,archive,sidecar,paths):
    h=sha(archive);need(sidecar.read_text().split()[0]==h,"archive sidecar")
    idx=root/"SHA256SUMS";index={}
    for l in idx.read_text().splitlines():
        digest,name=l.split(maxsplit=1);name=name.removeprefix("./")
        need(name not in index and re.fullmatch("[0-9a-f]{64}",digest),"index")
        index[name]=digest
    want={p.relative_to(root).as_posix() for p in paths}
    need(want<=set(index),"archive membership")
    for k in want:need(sha(root/k)==index[k],"disk index "+k)
    seen=set()
    with tarfile.open(archive,"r|gz") as t:
        for m in t:
            name=m.name.removeprefix("./")
            if not name.startswith("a04_live/"):continue
            k=name[len("a04_live/"):]
            if k not in want|{"SHA256SUMS"}:continue
            need(m.isfile() and k not in seen,"archive duplicate/type")
            f=t.extractfile(m);actual=hashlib.file_digest(f,"sha256").hexdigest()
            need(actual==(sha(idx) if k=="SHA256SUMS" else index[k]),"archive bytes "+k)
            seen.add(k)
    need(seen==want|{"SHA256SUMS"},"archive incomplete")
    return h,{k:index[k] for k in sorted(want)}
def phase_windows(e,native,nav):
    accepted={a["leg"]:a for a in nav if a["kind"]=="accepted"}
    terminal={a["leg"]:a for a in nav if a["kind"]=="terminal"}
    legs=e["moving"]["legs"];out={}
    for leg in legs:
        k=leg["leg"]
        if k not in accepted or k not in terminal:continue
        a,b=accepted[k],terminal[k]
        need(a["goal_uuid"]==b["goal_uuid"]==leg["goal_uuid"] and a["request_id"]==b["request_id"]==leg["request_id"],"goal UUID join")
        if leg["status"]!="SUCCEEDED" or b["terminal_status"]!="SUCCEEDED" or not leg.get("stop_verified"):continue
        rows=[x for x in native if a["steady_ns"]<=x["steady_ns"]<=b["steady_ns"] and not x["paused"]]
        need(len(rows)>=2,"native phase coverage")
        first,last=rows[0],rows[-1]
        need(last["sim_ns"]>first["sim_ns"] and last["real_ns"]>first["real_ns"],"native progression")
        out[k]=dict(lo=first["sim_ns"],hi=last["sim_ns"],goal_uuid=a["goal_uuid"],native_rtf=(last["sim_ns"]-first["sim_ns"])/(last["real_ns"]-first["real_ns"]),native_samples=len(rows),native_real_ns=last["real_ns"]-first["real_ns"],steady_lo=first["steady_ns"],steady_hi=last["steady_ns"])
    return out
def contact_phase(rows,lo,hi):
    x=[a for a in rows if lo<=a["sim_ns"]<hi]
    need(len(x)==(hi-lo)//NS and x[0]["sim_ns"]==lo and x[-1]["sim_ns"]==hi-NS,"contact phase coverage")
    continuous(x,"sim_ns",NS);continuous(x,"iteration")
    need(all(a["world_calls"]==0 for a in x),"contact nesting")
    return dict(cpu_us=statistics.mean(a["cpu_ns"] for a in x)/1000,raw_elapsed_us=statistics.mean(a["raw_elapsed_ns"] for a in x)/1000,threads=sorted({a["tid"] for a in x}),rows=len(x),cpu_gt_raw_rows=sum(a["cpu_ns"]>a["raw_elapsed_ns"] for a in x),scope="INCLUSIVE_CALLBACK_CPU_NOT_ADDITIVE_WALL")
def resource_phase(rows,lo,hi,sim_s,server_pid):
    ss=[x for x in rows if lo<=x["steady_ns"]<=hi]
    need(len(ss)>=2,"resource coverage")
    acc=collections.Counter();covered=0.
    for a,b in zip(ss,ss[1:]):
        dt=(b["steady_ns"]-a["steady_ns"])/1e9;need(dt>0,"resource order");covered+=dt
        q={(x["pid"],x["start_ticks"]):x for x in a["processes"]}
        for x in b["processes"]:
            k=(x["pid"],x["start_ticks"])
            if k not in q:continue
            y=q[k];delta=x["user_ticks"]+x["system_ticks"]-y["user_ticks"]-y["system_ticks"]
            need(delta>=0,"process CPU regression")
            acc[f"{x['pid']}:{x['comm']}"]+=delta/b["clock_ticks_per_s"]
    def pressure(x,key):
        m=re.search(r"^some .*?total=(\d+)",x[key]["text"],re.M)
        return int(m[1])
    def stat(x,key):
        return int(re.search(r"^"+key+r" (\d+)",x["cpu_stat"]["text"],re.M)[1])
    a,b=ss[0],ss[-1]
    server=sum(v for k,v in acc.items() if k.startswith(str(server_pid)+":"))
    owner=sum(v for k,v in acc.items() if k.startswith(str(a["root_pid"])+":"))
    return dict(samples=len(ss),covered_wall_s=covered,coverage_fraction=covered/((hi-lo)/1e9),server_process_cpu_s=server,owner_process_cpu_s=owner,server_process_average_cores=server/covered,owner_process_average_cores=owner/covered,process_average_cores=sum(acc.values())/covered,cgroup_average_cores=(stat(b,"usage_usec")-stat(a,"usage_usec"))/1e6/covered,cpu_pressure_some_pct=(pressure(b,"cpu_pressure")-pressure(a,"cpu_pressure"))/1e6/covered*100,io_pressure_some_pct=(pressure(b,"io_pressure")-pressure(a,"io_pressure"))/1e6/covered*100,quota_throttled_delta=stat(b,"nr_throttled")-stat(a,"nr_throttled"),top_process_average_cores={k:v/covered for k,v in acc.most_common(15)},scope="CUMULATIVE_PROCFS_NOT_CAUSAL")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--root",type=pathlib.Path,required=True);ap.add_argument("--archive",type=pathlib.Path,required=True);ap.add_argument("--sidecar",type=pathlib.Path,required=True);ap.add_argument("--terminal",type=pathlib.Path,required=True);ap.add_argument("--source",required=True);ap.add_argument("--run",required=True);ap.add_argument("--out",type=pathlib.Path,required=True);a=ap.parse_args()
    r=a.root.resolve();s=r/"session";p=s/"i5_server_probe";term=read_json(a.terminal)
    need(term["source_sha"]==a.source and term["run_id"]==a.run,"terminal identity")
    e=read_json(s/"evidence.json");manifest=read_json(p/"probe_manifest.json");perf=read_json(s/"architecture_shadow/perf_native.json")
    need(all(x["source_sha"]==a.source and x["run_id"]==a.run for x in (e,manifest,perf)),"run identity")
    need(manifest["scope"]==PURPOSE and manifest==e["i5_server_probe"] and manifest["probe_sha256"]==sha(p/"probe.so") and manifest["cpp_sha256"]==sha(p/"probe.cpp"),"probe identity")
    def one(pattern):
        v=list(p.glob(pattern));need(len(v)==1,"trace count "+pattern);return v[0]
    phf,wf,sf=one("trace.physics.*.tsv"),one("trace.*.csv"),one("trace.sched.*.tsv")
    navf=s/"raw_stop/nav_events.jsonl";odf=s/"raw_stop/odom_full.jsonl";ef=s/"ecm_ticks.tsv"
    selected=[s/"evidence.json",s/"architecture_shadow/perf_native.json",s/"architecture_shadow/resource_samples.jsonl",navf,odf,ef,s/"ecm_pairs.tsv",p/"probe_manifest.json",p/"probe.so",p/"probe.cpp",phf,wf,sf,r/"runner_receipt.txt",r/"supervisor.json"]
    selected+=list(p.glob("trace.contact_*.tsv"))
    archive,hashes=verify_archive(r,a.archive,a.sidecar,selected)
    ph,pt=raw_rows(phf,"\t");w,wt=raw_rows(wf,",");sched,st=raw_rows(sf,"\t");ecm,et=raw_rows(ef,"\t",["sim_ns","iteration","dt_ns"])
    contacts={};contact_tails={}
    for kind in ("contact_pre","contact_post"):
        rows=[]
        for f in p.glob("trace."+kind+".*.tsv"):
            if f.stat().st_size==0:contact_tails[f.name]="EMPTY_STARTUP_THREAD";continue
            v,t=raw_rows(f,"\t");rows.extend(v);contact_tails[f.name]=t
        contacts[kind]=sorted(rows,key=lambda x:x["sim_ns"])
    resources=jsonl(s/"architecture_shadow/resource_samples.jsonl")
    continuous(ph,"iteration");continuous(ph,"sim_ns",NS);continuous(w,"seq");continuous(sched,"iteration",100);continuous(ecm,"iteration");continuous(ecm,"sim_ns",NS)
    need(all(x["dt_ns"]==NS for x in ecm),"physics timestep")
    need(len({x["tid"] for x in ph+w+sched})==1,"server main thread identity")
    nav=jsonl(navf);odom=jsonl(odf);need(all(x["source_sha"]==a.source and x["run_id"]==a.run for x in nav+odom),"raw identity")
    windows=phase_windows(e,perf["native_stats"],nav)
    world={x["seq"]:x for x in w};ecm_idx={x["sim_ns"]:x["iteration"] for x in ecm}
    phases={}
    for k,v in windows.items():
        try:
            phases[k]=review_phase(ph,world,sched,ecm_idx,v["lo"],v["hi"])|v
            phases[k]["contact"]={}
            for kind,rows in contacts.items():
                try:phases[k]["contact"][kind]=contact_phase(rows,v["lo"],v["hi"])
                except ValueError as exc:phases[k]["contact"][kind]={"status":"HOLD","reason":str(exc)}
            try:phases[k]["resources"]=resource_phase(resources,v["steady_lo"],v["steady_hi"],(v["hi"]-v["lo"])/1e9,int(phf.name.split(".")[2]))
            except (ValueError,TypeError,KeyError,AttributeError) as exc:phases[k]["resources"]={"status":"HOLD","reason":str(exc)}
        except ValueError as exc:phases[k]=v|{"status":"HOLD_PHASE","reason":str(exc)}
    # Matched stationary windows on either side of actual LOAD ACK, within
    # existing arrival/next-goal boundaries, with observed zero velocity.
    legs={x["leg"]:x for x in e["moving"]["legs"]}
    transfers={x["operation"]:x for x in e["moving"]["transfers"] if x["status"]=="ACK"}
    stationary={}
    if "TO_TABLE" in legs and "TO_RETURN" in legs and "LOAD" in transfers:
        start=legs["TO_TABLE"]["end_sim_ns"];end=legs["TO_RETURN"]["start_sim_ns"];load=transfers["LOAD"]["event_sim_ns"]
        # ACK may be close to next goal. Find contiguous support-pattern windows
        # before/after support onset inside actual stationary boundary.
        names={}
        for q in csv.DictReader((s/"ecm_pairs.tsv").open(),delimiter="\t"):
            n=q["name1"]+" "+q["name2"]
            if "waffle_pi::smartdish_product_tray::platform_collision" in n and "smartdish_product_dish_" in n:
                names[":".join(map(str,sorted([int(q["id1"]),int(q["id2"])])))]=n
        runs=[];current=None
        with ef.open() as f:
            for x in csv.DictReader(f,delimiter="\t"):
                try:t=int(x["sim_ns"])
                except (ValueError,TypeError):continue
                if not start<=t<=end:continue
                loaded=bool(set(x["pairs"].split(";"))&set(names))
                if current is None or current[0]!=loaded or t!=current[2]+NS:
                    current=[loaded,t,t];runs.append(current)
                else:current[2]=t
        for loaded,label in ((False,"T03_STATIONARY_EMPTY"),(True,"T03_STATIONARY_SUPPORTED")):
            candidates=[z for z in runs if z[0]==loaded and z[2]-z[1]>=500*NS]
            if not candidates:continue
            _,lo,hi=max(candidates,key=lambda z:z[2]-z[1])
            oo=[x for x in odom if lo<=x["sim_ns"]<=hi and not x.get("duplicate")]
            if len(oo)<10 or max(abs(x["linear"][0]) for x in oo)>=.02 or max(abs(x["angular"][2]) for x in oo)>=.05:continue
            try:stationary[label]=review_phase(ph,world,sched,ecm_idx,lo,hi)|dict(odom_samples=len(oo),load_ack_sim_ns=load,scope="DIRECT_TRAY_PAIR_OBSERVED_NOT_PHYSICAL_ACCEPTANCE")
            except ValueError as exc:stationary[label]={"status":"HOLD_PHASE","reason":str(exc)}
    complete=set(phases)=={"TO_TABLE","TO_RETURN","TO_HOME"} and all("main_cpu_us" in x for x in phases.values())
    result=dict(scope=PURPOSE,source_sha=a.source,run_id=a.run,archive_sha256=archive,terminal_sha256=sha(a.terminal),terminal=term,probe_manifest=manifest,raw_hashes=hashes,trace_rows={"physics":len(ph),"world":len(w),"sched":len(sched),"ecm":len(ecm)},truncated_final_rows={"physics":pt,"world":wt,"sched":st,"ecm":et,"contacts":contact_tails},phases=phases,stationary=stationary,review="PASS_DIAGNOSTIC_PHASE_JOIN" if complete else "HOLD_INCOMPLETE_PHASE_JOIN",route_status=[x.get("status") for x in e["moving"]["legs"]],raw_stop_review=e["moving"].get("raw_stop_review"),first_error=e.get("first_error"),physical="HOLD",formal_baab="HOLD_INCOMPLETE",goal_pass=False,owner_acceptance="HOLD",product_acceptance=False)
    a.out.parent.mkdir(parents=True,exist_ok=True);need(not a.out.exists(),"review overwrite")
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(review=result["review"],phases=phases,stationary=stationary,review_sha256=sha(a.out),archive_sha256=archive)))
if __name__=="__main__":main()
