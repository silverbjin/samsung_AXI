#!/usr/bin/env python3
"""P00 native product-QA performance review; never product or motion authority."""
import argparse,csv,json,pathlib,subprocess
from smartdish_mvp_i5_full_owner_review import verify_archive,need,sha,phase_windows
from smartdish_mvp_i5_bullet_owner_review import strict_physics
from smartdish_mvp_i5_dds_cross_review import inspect
from smartdish_mvp_owner_ecm_review import review as existing_review
from smartdish_mvp_i5_full_owner_probe import P00_SPEC
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
def js(p):return json.loads(p.read_text())
def detector_rows(paths,phases):
    need(bool(paths),"P00 detector files")
    rows=[]
    for p in paths:
        with p.open() as f:rr=list(csv.DictReader(f,delimiter="\t"))
        need(rr and all(None not in x and all(v is not None for v in x.values()) and x["detector"]=="bullet" and int(x["max_contacts"])==10000 for x in rr),"P00 effective detector")
        calls=[int(x["calls"]) for x in rr]
        need(calls[0]==1 and all(x==i*1000 for i,x in enumerate(calls[1:],1)),"P00 sparse detector sequence")
        ts=[int(x["steady_ns"]) for x in rr];need(all(b>a for a,b in zip(ts,ts[1:])),"P00 detector time")
        rows.extend(rr)
    coverage={k:sum(v["steady_lo"]<=int(x["steady_ns"])<=v["steady_hi"] for x in rows) for k,v in phases.items()}
    need(set(coverage)==set(LEGS) and all(x>0 for x in coverage.values()),"P00 detector coverage")
    return dict(detector="bullet",rows=len(rows),active_window_samples=coverage,scope="SPARSE_SOLVER_IDENTITY_NOT_CPU_ATTRIBUTION")
def main():
    ap=argparse.ArgumentParser()
    for k in ("root","archive","sidecar","terminal","out"):ap.add_argument("--"+k,type=pathlib.Path,required=True)
    ap.add_argument("--source",required=True);ap.add_argument("--run",required=True);a=ap.parse_args()
    root=a.root;s=root/"session";p=s/"i5_server_probe";term=js(a.terminal);e=js(s/"evidence.json")
    need(term["source_sha"]==a.source and term["run_id"]==a.run and term["exit_code"]==0 and e["first_error"] is None,"P00 exact successful terminal")
    work=pathlib.Path.home()/"samsung_AXI_e_product_recovery"/a.source
    need(subprocess.check_output(["git","-C",str(work),"rev-parse","HEAD"],text=True).strip()==a.source,"P00 reviewer pin")
    index=[l.split(maxsplit=1)[1].removeprefix("./") for l in (root/"SHA256SUMS").read_text().splitlines()]
    need(len(index)==len(set(index)) and set(index)=={v.relative_to(root).as_posix() for v in root.rglob("*") if v.is_file()}-{"SHA256SUMS"},"P00 index set")
    h,hashes=verify_archive(root,a.archive,a.sidecar,[root/x for x in index])
    manifest=js(p/"probe_manifest.json")
    need(manifest==e["i5_server_probe"] and manifest["spec"]==P00_SPEC and manifest["probe_sha256"]==sha(p/"probe.so") and manifest["cpp_sha256"]==sha(p/"probe.cpp"),"P00 probe identity")
    need(not list(p.glob("trace.physics.*")) and not list(p.glob("trace.*.csv")) and not list(p.glob("trace.sched.*")) and not (p/"trace.contacts.tsv").exists(),"P00 full attribution disabled")
    full=existing_review(root,work,a.source,a.run)
    nav=[json.loads(x) for x in (s/"raw_stop/nav_events.jsonl").read_text().splitlines()];perf=js(s/"architecture_shadow/perf_native.json")
    phases=phase_windows(e,perf["native_stats"],nav)
    need(set(phases)==set(LEGS),"P00 phases")
    for k,x in phases.items():
        y=full["metric"]["windows"][k]
        need(x["hi"]-x["lo"]==y["sim_ns"] and x["native_real_ns"]==y["real_ns"],"P00 metric agreement")
    detector=detector_rows(list(p.glob("trace.detector.*.tsv")),phases)
    physical=strict_physics(root,e,work);need(physical["strict_result"]["pass"],"P00 physical")
    cross_view=dict(source_sha=a.source,run_id=a.run,archive_sha256=h,phases=phases,review="PASS_DIAGNOSTIC_PHASE_JOIN",raw_stop_review=full["stop"])
    dds=inspect(root,a.archive,a.sidecar,cross_view,a.source,a.run)
    release=js(work/"docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json")["next"]["claim"]
    from smartdish_mvp_step2ms_contract import verify_product,STEP
    step2=release.get("physics_step_ns")==STEP
    step_evidence=verify_product(root,e,release,full) if step2 else None
    depth=release.get("stop_odom_history_depth",5)
    q=js(s/"mvp_stop_odom_ingress_receipt.json");g=js(s/"i5_dds_boundary.json")
    pre=[x for x in g["snapshots"] if x.get("stage")=="PRE_ARM_AFTER_STARTUP_READY"]
    need(len(pre)==1,"P00 depth graph stage")
    sub=[x for x in pre[0]["topics"]["/odom"]["subscribers"] if x["node"]=="smartdish_mvp_stop_odom_ingress"]
    need(q["requested_history_depth"]==depth and len(sub)==1,"P00 configured reader depth")
    gq=sub[0]["qos"]
    known=gq["history"]=="KEEP_LAST" and gq["depth"]==depth
    unknown=gq["history"]=="UNKNOWN" and gq["depth"]==0
    need(known or unknown,"P00 conflicting reader depth evidence")
    dds["stop_odom_history_depth"]={"configured":depth,"graph_history":gq["history"],"graph_depth":gq["depth"],"effective":"GRAPH_VERIFIED" if known else "UNVERIFIED_RMW_GRAPH_UNAVAILABLE"}
    need(all(v is True for v in dds["checks"].values()) and dds["consumption"]["max_guard_age_s"]<=.3,"P00 DDS")
    # Independent witness receipt, unchanged full per-hit log and classifier.
    from collections import Counter
    from smartdish_a04_motion import contact_category
    need(release.get("p01_contact_native") is True and depth==32,"P01 claim")
    if release.get("p01_odom_writer_depth") is not None:
        import yaml
        rows=[x for x in yaml.safe_load((s/"static/live_bridge.yaml").read_text()) if x.get("ros_topic_name")=="/odom"]
        need(len(rows)==1 and rows[0].get("publisher_queue")==64 and release["p01_odom_writer_depth"]==64 and e["p01_d06_writer"]["requested_depth"]==64,"D06 writer configuration")
        dds["writer_depth"]={"configured":64,"actual_product_endpoint":"UNVERIFIED_RMW_GRAPH_UNAVAILABLE"}
    witness=e["moving"]["witness"];q=witness["contact_projection"]
    cfg=js(s/"architecture_shadow/safety_config.json")
    need(q["scope"]=="P01_WITNESS_NATIVE_CONTACT_V1" and q["projection_kind"]==2 and q["source_sha"]==a.source and q["run_id"]==a.run and q["library_sha256"]==cfg["contact_projection"]["library_sha256"] and q["library_sha256"]==sha(root/"contact_projection/libsmartdish_perf_projection.so") and q["complete"] is True and q["failed"]==0 and q["contact_counts"]==witness["contact_callback_counts"] and q["attempted"]==q["decoded"]==sum(q["contact_counts"].values())>0,"P01 projection receipt")
    cats=Counter();sources=js(s/"static/contact_sources.json");rows=0
    with (s/"contacts.jsonl").open() as f:
        for line in f:
            x=json.loads(line);rows+=1
            need(x["topic"] in sources and x["category"]==contact_category(sources[x["topic"]],x["collision1"],x["collision2"]) and all(type(x[k]) is int and 0<=x[k]<(1<<64) for k in ("collision1_id","collision2_id")),"P01 contact row")
            cats[x["category"]]+=1
    need(rows>0 and dict(cats)==witness["contact_categories"],"P01 full hit count")
    contact=dict(receipt=q,rows=rows,categories=dict(cats),log_sha256=sha(s/"contacts.jsonl"),scope="ORIGINAL_WITNESS_FIELDS_AND_FULL_HIT_ROWS")
    affinity=None
    if "p02_solver_affinity" in release:
        topo=manifest["p02_solver_affinity"]
        mask=release.get("p05_solver_mask",[12,13])
        need(release["p02_solver_affinity"]==[12,13] and mask in ([12,13],[12,13,14,15]) and topo["pair"]==mask and topo["scope"]=="SOLVER_THREAD_ONLY_NO_CPU_RESERVATION","P02 topology")
        rr=[]
        for path in p.glob("trace.detector.*.tsv"):
            with path.open() as f:rr.extend(csv.DictReader(f,delimiter="\t"))
        need(len(rr)==detector["rows"] and all(x["affinity"]==",".join(map(str,mask)) and int(x["cpu"]) in mask for x in rr),"P02 affinity witness")
        affinity=dict(topology=topo,rows=len(rr),observed_cpus=sorted({int(x["cpu"]) for x in rr}),active_window_samples=detector["active_window_samples"],scope="ACTUAL_SOLVER_THREAD_MASK_NOT_CPU_EXCLUSIVITY")
    n=sum(x["hi"]-x["lo"] for x in phases.values());d=sum(x["native_real_ns"] for x in phases.values())
    result=dict(scope="P01_BULLET_CONTACT_NATIVE_DIAGNOSTIC",review="PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN",contact_projection=contact,effective_qos_verified=known,source_sha=a.source,run_id=a.run,archive_sha256=h,terminal_sha256=sha(a.terminal),terminal=term,first_error=None,raw_hashes=hashes,phases=phases,native_active_aggregate=n/d,metric=full["metric"],existing_review=full,detector=detector,dds_cross=dds,strict_physics=physical,raw_stop_review=full["stop"],physical="HOLD",owner_acceptance="HOLD",goal_pass=False,product_acceptance=False)
    if affinity is not None:result.update(scope="P05_SOLVER_MASK_DIAGNOSTIC" if "p05_solver_mask" in release else "P02_SOLVER_AFFINITY_DIAGNOSTIC",solver_affinity=affinity)
    if step2:result.update(scope="STEP2MS_P02_PHYSICS_DIAGNOSTIC",step2ms_evidence=step_evidence)
    if release.get("p03_nav_composition") is True:
        import ast,re
        o=s/"static/launch_overlay";lm=js(o/"launch_overlay_manifest.json")
        cfg=lm["nav_composition"]
        need(lm==e["launch_overlay"] and cfg==dict(scope="OFFICIAL_NAV2_CONTAINER_ONLY",use_composition=True,intra_process_override=False,explicit_nav_start=True,explicit_localization_start=True,product_acceptance=False),"P03 launch manifest")
        generated=(o/"restaurant.launch.py").read_text()
        need(sha(o/"restaurant.launch.py")==lm["restaurant"]["generated_sha256"] and generated.count("'use_composition':'True'")==2 and "'use_composition':'False'" not in generated,"P03 generated launch")
        text=(s/"launch.log").read_text(errors="replace")
        starts=re.findall(r"\[INFO\] \[([^\]]+)\]: process started with pid \[(\d+)\]",text)
        containers=[x for x in starts if x[0].startswith("component_container_isolated-") or x[0].startswith("nav2_container-")]
        from smartdish_a04_launch_overlay import NAV_MANAGED_NODES
        managed=NAV_MANAGED_NODES+["map_server","amcl","lifecycle_manager_navigation","lifecycle_manager_localization"]
        separate=[x for x in starts if any(x[0].startswith(n+"-") for n in managed)]
        # The dedicated clearance map and manager remain separate, as before.
        need(len(containers)==1 and len(separate)<=2 and all(x[0].startswith(("map_server-","lifecycle_manager-")) for x in separate),"P03 actual process layout")
        res=js(s/"architecture_shadow/resource_receipt.json");need(res["samples"]>0 and res["error"] is None,"P03 resources")
        samples=[json.loads(x) for x in (s/"architecture_shadow/resource_samples.jsonl").read_text().splitlines() if x]
        pid=int(containers[0][1]);counts={k:sum(v["steady_lo"]<=x["steady_ns"]<=v["steady_hi"] and any(y["pid"]==pid and y["comm"].startswith("component_conta") for y in x["processes"]) for x in samples) for k,v in phases.items()}
        need(all(x>0 for x in counts.values()),"P03 live container coverage")
        result.update(scope="P03_NAV_COMPOSITION_DIAGNOSTIC",nav_composition=dict(config=cfg,container_pid=pid,launch_name=containers[0][0],active_window_samples=counts,standalone_managed=separate,scope="ACTUAL_OFFICIAL_CONTAINER_NO_IPC_OVERRIDE"))
    if release.get("p04_launch_partition") is True:
        import re
        config=manifest["p04_launch_partition"];expected=[x for x in range(16) if x not in (12,13)]
        need(config==dict(scope="LAUNCH_CHILD_LEADERS_EXCLUDE_SOLVER_PAIR",prefix="/usr/bin/taskset -c 0-11,14-15",server_prefix="/usr/bin/taskset -c 0-15",excluded=[12,13],host_wide_reservation=False,owner_process_mask="UNCHANGED") and e["launch_argv"][:4]==["/usr/bin/taskset","-c","0-11,14-15","ros2"] and "nav_composition" not in e["launch_overlay"],"P04 launch configuration")
        starts=re.findall(r"\[INFO\] \[([^\]]+)\]: process started with pid \[(\d+)\]",(s/"launch.log").read_text(errors="replace"))
        labels=("parameter_bridge","rviz2","controller_server","planner_server","collision_monitor")
        ids={k:[int(v) for n,v in starts if n.startswith(k+"-")] for k in labels}
        need(all(len(v)==1 for v in ids.values()),"P04 launch children")
        server_pids={int(q.name.split(".")[2]) for q in p.glob("trace.detector.*.tsv")}
        need(len(server_pids)==1,"P04 server PID")
        gz_parents={int(v) for n,v in starts if n.startswith("gazebo-")}
        need(len(gz_parents)==2,"P04 gazebo launch children")
        samples=[json.loads(x) for x in (s/"architecture_shadow/resource_samples.jsonl").read_text().splitlines() if x]
        counts={};observed={}
        for leg,w in phases.items():
            rr=[x for x in samples if w["steady_lo"]<=x["steady_ns"]<=w["steady_hi"]];cc={k:0 for k in (*labels,"gazebo_gui")}
            for x in rr:
                for k,values in ids.items():
                    for y in x["processes"]:
                        if y["pid"]==values[0]:need(y["allowed_cpus"]==expected,"P04 actual child mask "+k);cc[k]+=1
                for y in x["processes"]:
                    if y["comm"]=="ruby" and y["ppid"] in gz_parents and y["pid"] not in server_pids:
                        need(y["allowed_cpus"]==expected,"P04 GUI mask");cc["gazebo_gui"]+=1;observed[str(y["pid"])]=y["allowed_cpus"]
            need(all(v>0 for v in cc.values()),"P04 active phase mask coverage");counts[leg]=cc
        result.update(scope="P04_LAUNCH_PARTITION_DIAGNOSTIC",launch_partition=dict(config=config,expected_child_mask=expected,child_pids=ids,gui_pids=observed,active_window_samples=counts,scope="ACTUAL_PROCESS_LEADER_MASK_NOT_HOST_RESERVATION"))
    need(not a.out.exists(),"P00 review exists");a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(dict(review=result["review"],native_active_aggregate=result["native_active_aggregate"],metric=result["metric"],detector=detector,review_sha256=sha(a.out))))
if __name__=="__main__":main()
