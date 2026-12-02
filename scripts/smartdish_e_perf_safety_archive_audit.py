#!/usr/bin/env python3
"""Read-only historical observer audit; no live safety or motion change."""
import argparse,base64,collections,gzip,hashlib,json,statistics,tarfile,time
from pathlib import Path
PREFIX="a04_live/session/architecture_shadow/"
TOPICS={"/clock":"clock","/odom":"odom","/scan":"scan",
        "/smartdish/a04/contact/c000":"c000","/smartdish/a04/contact/c025":"c025"}
def need(ok,reason):
    if not ok:raise ValueError(reason)
def med(v):return statistics.median(v)
def audit(archive,sha,pin,run):
    with archive.open("rb") as f:need(hashlib.file_digest(f,"sha256").hexdigest()==sha,"ARCHIVE_HASH")
    with tarfile.open(archive,"r:gz") as t:
        rr=json.load(t.extractfile(PREFIX+"raw/receipt.json"))
        sr=json.load(t.extractfile(PREFIX+"safety/writer_receipt.json"))
        sources=json.load(t.extractfile("a04_live/session/static/contact_sources.json"))
        need(rr["source_sha"]==pin and str(rr["run_id"])==run and rr["recorder_integrity"]=="COMPLETE" and rr["dropped"]==0,"RAW_ID")
        need(sr["complete"] and sr["dropped"]==0,"SAFETY_RECEIPT")
        groups={};prev=None;first=None;last=None;n=0;gaps=[];h=hashlib.sha256()
        sample_counts=collections.Counter();queries=collections.Counter();same=collections.Counter();changed=collections.Counter();avail=0;exact_changed=0
        exact=collections.Counter();graph_changes=collections.Counter()
        with t.extractfile(PREFIX+"safety/history.jsonl.gz") as f,gzip.GzipFile(fileobj=f) as g:
            for line in g:
                h.update(line);row=json.loads(line);n+=1
                need(row["source_sha"]==pin and str(row["run_id"])==run and row["health_seq"]==n and row["motion_authorization"]=="NONE","SAFETY_ROW_ID")
                now=row["steady_s"];leg=(row["identity"] or {}).get("leg","IDLE");sample_counts[leg]+=1
                if leg not in groups:groups[leg]=[row,row]
                else:groups[leg][1]=row
                cur=row["pose_tf"]["current"]
                if cur:queries[leg]+=1;exact[leg+":"+str(cur["complete"])]+=1
                if prev:
                    gap=now-prev["steady_s"];need(gap>=0,"SAFETY_TIME");gaps.append(gap)
                    old=prev["pose_tf"]["current"]
                    if cur and old and cur["query_sim_ns"]==old["query_sim_ns"]:
                        same[leg]+=1
                        if cur!=old:
                            changed[leg]+=1
                            avail+=int(cur["complete"]!=old["complete"])
                            exact_changed+=int(cur["complete"] and old["complete"] and cur["tf_exact"]!=old["tf_exact"])
                    for key in ("cmd_vel","cmd_vel_smoothed","clock_publishers","contact_publishers"):
                        if row["inputs"]["graph"][key]!=prev["inputs"]["graph"][key]:graph_changes[key]+=1
                if first is None:first=row
                prev=last=row
        need(n==sr["received"]==sr["written"] and h.hexdigest()==sr["logical_sha256"] and bool(gaps),"SAFETY_HASH")
        safety_n=n;safety_sha=h.hexdigest();h=hashlib.sha256();n=0;prior=-1
        windows={k:(round(x[0]["steady_s"]*1e9),round(x[1]["steady_s"]*1e9)) for k,x in groups.items() if k!="IDLE"}
        need("TO_RETURN" in windows,"LOADED_WINDOW")
        lo=windows["TO_RETURN"][0]+10_000_000_000;hi=lo+5_000_000_000
        need(hi<=windows["TO_RETURN"][1],"SAMPLE_SCOPE")
        counts={k:collections.Counter() for k in windows};sample=[]
        with t.extractfile(PREFIX+"raw/"+rr["raw_file"]) as f,gzip.GzipFile(fileobj=f) as g:
            for line in g:
                h.update(line);n+=1;j=json.loads(line)
                now=j["receive_steady_ns"];need(j["seq"]==n and now>=prior,"RAW_SEQUENCE");prior=now
                payload=base64.b64decode(j["cdr_base64"],validate=True)
                need(hashlib.sha256(payload).hexdigest()==j["cdr_sha256"],"RAW_CDR")
                topic=j["topic"]
                if topic not in TOPICS:continue
                for leg,(a,b) in windows.items():
                    if a<now<=b:counts[leg][TOPICS[topic]]+=1
                if lo<=now<hi and TOPICS[topic] in ("clock","c000","c025"):
                    sample.append((topic,now,payload))
        need(n==rr["received"]==rr["written"] and h.hexdigest()==rr["raw_sha256"],"RAW_HASH")
        need(0<len(sample)<=12000,"SAMPLE_LIMIT")
    result_windows={}
    for leg in windows:
        x,y=groups[leg];a=x["inputs"];b=y["inputs"]
        c={k:b["callback_counts"].get(k,0)-a["callback_counts"].get(k,0) for k in ("clock","odom","scan")}
        for short in ("c000","c025"):
            topic="/smartdish/a04/contact/"+short
            c[short]=b["contact"]["counts"].get(topic,0)-a["contact"]["counts"].get(topic,0)
        result_windows[leg]=dict(wall_s=y["steady_s"]-x["steady_s"],safety=c,recorder=dict(counts[leg]),
                                 ratio={k:c[k]/v for k,v in counts[leg].items() if v})
    q=sorted(gaps);last_inputs=last["inputs"];contacts=len(last_inputs["graph"]["contact_publishers"])
    result=dict(scope="HISTORICAL_SAFETY_READ_ONLY_AUDIT_NOT_PRODUCT",source_sha=pin,run_id=run,archive_sha256=sha,
                safety_history_sha256=safety_sha,raw_sha256=h.hexdigest(),snapshots=safety_n,raw_rows=n,
                elapsed_s=last["steady_s"]-first["steady_s"],sample_gap_median_ms=med(q)*1000,
                sample_gap_p99_ms=q[int(.99*(len(q)-1))]*1000,max_gap_ms=max(q)*1000,
                sample_counts=dict(sample_counts),current_queries=dict(queries),same_stamp=dict(same),
                same_stamp_result_changed=dict(changed),same_stamp_availability_changed=avail,
                same_stamp_exact_transform_changed=exact_changed,current_exact_counts=dict(exact),graph_changes=dict(graph_changes),
                configured_contact_topics=contacts,estimated_graph_query_calls=safety_n*(3+contacts),
                estimated_exact_tf_lookup_calls=3*sum(queries.values()),
                final_sensor_callbacks=last_inputs["callback_counts"],final_contact_callbacks=last_inputs["contact"]["counts"],
                final_pose_callbacks=last["pose_tf"]["pose_callbacks"],
                windows=result_windows,notes=["Receiver counts are not source-completeness proof.",
                "Graph and TF query counts are inferred from current source and history, not a CPU profile.",
                "Exact TF at same pose stamp can change on later arrival; no stamp-only cache."],
                motion_authorization="NONE",acceptance=False)
    return result,sample,sources
def component_profile(sample,sources):
    # Offline CPU microbenchmark. No DDS, no timers or motion; actual installed
    # ROS message conversion and baseline SafetyInputState implementation.
    from rclpy.serialization import deserialize_message
    from rosgraph_msgs.msg import Clock
    from ros_gz_interfaces.msg import Contacts
    from smartdish_e_arch_safety_inputs import SafetyInputState
    timings=[];reference=None;counts=collections.Counter(t for t,_,_ in sample)
    for _ in range(3):
        t=time.process_time_ns()
        decoded=[(topic,at,deserialize_message(payload,Clock if topic=="/clock" else Contacts)) for topic,at,payload in sample]
        decode=time.process_time_ns()-t
        state=SafetyInputState();state.active=True
        t=time.process_time_ns()
        for topic,at,msg in decoded:
            if topic=="/clock":state.on_clock(msg,at/1e9)
            else:state.on_contact(msg,topic,sources[topic],at/1e9)
        dispatch=time.process_time_ns()-t
        snapshot=state.snapshot()
        if reference is None:reference=snapshot
        else:need(snapshot==reference,"OFFLINE_STATE_DRIFT")
        timings.append(dict(deserialize_cpu_ms=decode/1e6,state_dispatch_cpu_ms=dispatch/1e6))
        del decoded
    return dict(scope="OFFLINE_TYPED_CDR_COMPONENT_ONLY",rows=len(sample),topic_counts=dict(counts),
                repeats=timings,deserialize_median_ms=med([x["deserialize_cpu_ms"] for x in timings]),
                state_dispatch_median_ms=med([x["state_dispatch_cpu_ms"] for x in timings]),
                state_repeat_equal=True,contact_counts=reference["contact"]["counts"],
                contact_categories=reference["contact"]["categories"],contact_fault=reference["contact"]["fault"],
                input_faults=reference["input_faults"],motion_authorization="NONE")
def main():
    p=argparse.ArgumentParser()
    for name in ("archive","archive-sha","source-sha","run-id","out"):p.add_argument("--"+name,required=True)
    p.add_argument("--profile-components",action="store_true")
    a=p.parse_args();r,sample,sources=audit(Path(a.archive),a.archive_sha,a.source_sha,a.run_id)
    if a.profile_components:r["component_profile"]=component_profile(sample,sources)
    with Path(a.out).open("x") as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps(r,separators=(",",":")))
if __name__=="__main__":main()
