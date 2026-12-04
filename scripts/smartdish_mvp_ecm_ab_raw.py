"""I1-E raw archive diagnostic intake. Does not replace QA_FULL or authorize motion."""
import argparse,hashlib,json,math,tarfile,tempfile
from pathlib import Path,PurePosixPath
from smartdish_mvp_ecm_ab import SCOPE,LEGS,arm_for_run,detail_files_ok,normalized_world,compare,need
from smartdish_e_rtf80_gate import window
from smartdish_e_product_odom import audit
from smartdish_qw_to_return_p0 import cpu_interval,sha256
# Avoid extracting the potentially 500MB native spool. Still hash every file.
# Separate diagnostic scope, never enlarge the existing QA_FULL intake limit.
KEEP={"SHA256SUMS","source_sha.txt","host.txt","renderer.log","runner_receipt.txt",
      "owner_common_input_manifest.json","owner_packages.tsv","ecm_binary.sha256",
      "session/evidence.json","session/first-fault.json","session/static/world.sdf",
      "session/static/launch_overlay/passive_rviz_receipt.json","session/static/live_nav2.yaml",
      "session/static/nav_recovery_manifest.json","session/static/nav_recovery.safe.xml","session/static/nav_recovery.original.xml",
      "session/raw_stop/odom_manifest.json","session/raw_stop/odom_full.jsonl","session/raw_stop/nav_events.jsonl",
      "session/motion_pose.jsonl","session/architecture_shadow/perf_native.json",
      "session/architecture_shadow/perf_native_receipt.json","session/architecture_shadow/resource_samples.jsonl",
      "session/architecture_shadow/raw/native_receipt.json","session/architecture_shadow/safety/contact_projection_receipt.json"}
COUNT={"session/ecm_ticks.tsv","session/ecm_pairs.tsv","session/ecm_pose_transport.tsv",
       "session/contacts.jsonl","session/pose_dds_received.jsonl"}
def js(p):return json.loads(p.read_text())
def rows(p):return [json.loads(x) for x in p.read_text().splitlines()]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(obj):return sha(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode())
def safe(n):
    p=PurePosixPath(n)
    return not p.is_absolute() and ".." not in p.parts and p.as_posix()==n and p.parts and p.parts[0]=="a04_live"
def intake(tar,sidecar,dst):
    digest=sha256(tar)
    need(sidecar.read_text().split()[0]==digest,"TAR_SHA")
    seen=set();idx={};sizes={};counts={};total=0
    root=Path(dst)/"a04_live";root.mkdir()
    with tarfile.open(tar,"r|gz") as stream:
        for m in stream:
            need(safe(m.name) and m.name not in seen and (m.isdir() or m.isfile()) and not m.issparse(),"TAR_MEMBER")
            seen.add(m.name);total+=m.size
            need(len(seen)<=3000 and total<=2_000_000_000 and m.size<=1_000_000_000,"TAR_LIMIT")
            if m.isdir():continue
            rel=m.name.removeprefix("a04_live/")
            need(rel!=m.name,"TAR_ROOT")
            if rel in KEEP:
                need(m.size<=100_000_000,"SELECTED_MEMBER_LIMIT")
                dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True)
                out=dest.open("xb")
            else:out=None
            try:
                f=stream.extractfile(m);h=hashlib.sha256();n=0;lines=0
                for buf in iter(lambda:f.read(1<<20),b""):
                    h.update(buf);n+=len(buf)
                    if rel in COUNT:lines+=buf.count(b"\n")
                    if out is not None:out.write(buf)
                need(n==m.size,"TAR_SIZE")
            finally:
                if out is not None:out.close()
            if rel!="SHA256SUMS":idx[rel]=h.hexdigest();sizes[rel]=n
            if rel in COUNT:counts[rel]=lines
    expected={}
    for row in (root/"SHA256SUMS").read_text().splitlines():
        digest2,n=row.split("  ",1);n=n.removeprefix("./")
        need(safe("a04_live/"+n) and n not in expected and len(digest2)==64,"INDEX")
        expected[n]=digest2
    need(idx==expected,"INDEX_MISMATCH")
    return root,dict(archive_sha256=digest,archive_index_verified=True,internal_files=len(idx),index=idx,sizes=sizes,counts=counts)
def resolved(e,idx,arg,key):
    matches=[x.split(":=",1)[1] for x in e["launch_argv"] if x.startswith(arg+":=")]
    need(len(matches)==1 and "/static/" in matches[0],"LAUNCH_ARG")
    rel="session/static/"+matches[0].split("/static/",1)[1]
    need(idx.get(rel)==e[key],"RESOLVED_CONFIG")
    return e[key]
def fingerprint(root,e,ident,arm):
    idx=ident["index"];m=js(root/"owner_common_input_manifest.json")
    source=e["source_sha"];run=e["run_id"]
    need(m["source_sha"]==source and m["run_id"]==run and m["mode"]=="off","INPUT_MANIFEST")
    need(m["packages_sha256"]==idx["owner_packages.tsv"],"PACKAGES")
    renderer=[x.strip() for x in (root/"renderer.log").read_text().splitlines() if any(k in x for k in
              ("OpenGL vendor string:","OpenGL renderer string:","OpenGL version string:"))]
    need(any("OpenGL renderer string:" in x and "NVIDIA" in x for x in renderer),"RENDERER")
    observer=(root/"ecm_binary.sha256").read_text().split()[0]
    need(observer==m["inputs"]["observer_binary"]==e["observer_plugin_sha256"],"OBSERVER")
    world=resolved(e,idx,"world_file","world_sha256")
    need(world==idx["session/static/world.sdf"],"WORLD_PATH")
    rv=js(root/"session/static/launch_overlay/passive_rviz_receipt.json")
    need(rv["frame_rate"]==10 and "gui:=true" in e["launch_argv"],"GUI")
    route=canonical(dict(inputs=m["inputs"],installed=m["installed_common_modules"],
        flags=e["mvp_owner_optimization_flags"],timing=e["execution_timing_policy"],
        pose=e["pose_window_policy"],camera=e["mvp_camera_policy"],front=e["front_camera_policy"],
        fresh=e.get("mvp_fresh_bracket_policy",False)))
    return dict(host=(root/"host.txt").read_text().strip(),renderer=renderer,packages=m["packages_sha256"],
        robot=resolved(e,idx,"robot_sdf","robot_sha256"),
        normalized_world=normalized_world((root/"session/static/world.sdf").read_bytes(),source,run,arm["detailed_ecm"]),
        bridge=resolved(e,idx,"bridge_config","bridge_sha256"),params=resolved(e,idx,"params_file","params_sha256"),
        map=e["map_sha256"],localization=e["localization_map_sha256"],observer=observer,rviz_fps=10,
        profile=e["mvp_owner_execution_profile"],route_contract=route)
def review(root,ident,release,source,run,*,clock_ticks):
    p=root/"session";e=js(p/"evidence.json")
    from smartdish_mvp_i2_mppi_profile import admission as i2_admission,review_runtime
    i2=i2_admission(release,source,run,Path(__file__).resolve().parents[1])
    if i2 is None:
        arm=arm_for_run(release,run)
        need(arm is not None and e.get("mvp_ecm_comparison")==arm and e.get("mvp_i2_admission") is None,"ARM_ID")
    else:
        arm=dict(scope=i2["scope"],arm="I2_MPPI1500",run_id=run,detailed_ecm=True)
        need(e.get("mvp_i2_admission")==i2 and e.get("mvp_ecm_comparison") is None,"I2_ARM_ID")
    need(e["source_sha"]==source and e["run_id"]==run and (root/"source_sha.txt").read_text().strip()==source
         and e["ai_enabled"] is False and e["product_acceptance"] is False and e["velocity_commands_published"]==0,"EVIDENCE_ID")
    d=e["mvp_ecm_screen"];need(d["detailed_ecm"] is arm["detailed_ecm"] and d["pose_transport"] is True
        and d["strict_b"]=="NOT_RUN" and d["live_guards_unchanged"] is True,"DETAIL_RECEIPT")
    sizes=ident["sizes"];counts=ident["counts"]
    detail_files_ok(arm["detailed_ecm"],"session/ecm_ticks.tsv" in sizes,"session/ecm_pairs.tsv" in sizes)
    need(counts.get("session/ecm_pose_transport.tsv",0)>1,"POSE_TRANSPORT")
    if arm["detailed_ecm"]:need(counts.get("session/ecm_ticks.tsv",0)>1 and counts.get("session/ecm_pairs.tsv",0)>1,"DETAIL_EMPTY")
    fp=fingerprint(root,e,ident,arm)
    if i2 is not None:
        import yaml
        raw_params=(p/"static/live_nav2.yaml").read_bytes()
        recovery=js(p/"static/nav_recovery_manifest.json")
        bt=e["live_nav_recovery_policy"]
        need(sha(raw_params)==fp["params"]==e["params_sha256"] and recovery==e["nav_recovery_policy"]
             and sha((p/"static/nav_recovery.safe.xml").read_bytes())==recovery["generated_sha256"]==bt["bt_sha256"]
             and sha((p/"static/nav_recovery.original.xml").read_bytes())==recovery["original_sha256"]
             and bt["bt_path"]==recovery["generated_path"],"I2_RAW_PARAMS_BT")
        live=e["mvp_i2_live_batch"]
        need(review_runtime(yaml.safe_load(raw_params),recovery,e["mvp_i2_profile"],i2,live["live"]["actual"])==live,"I2_RAW_LIVE_BATCH")
        fp["params"]=e["mvp_i2_profile"]["candidate_params"]
    need(e["mvp_camera_observer"]["frames"]==0 and e["mvp_camera_observer"]["trigger_count"]==0,"OFF_CAMERA")
    native=js(p/"architecture_shadow/perf_native.json");nr=js(p/"architecture_shadow/perf_native_receipt.json")
    need(nr["source_sha"]==source and nr["run_id"]==run and nr["measurement_sha256"]==ident["index"]["session/architecture_shadow/perf_native.json"]
         and nr["child_exit"]==0 and nr["forced"] is False and nr["error"] is None,"NATIVE_RECEIPT")
    need(native["source_sha"]==source and native["run_id"]==run and native["world"]=="restaurant" and native["partition"]=="smartdish_a04_owner_"+run
         and native["scope"]=="PERF_DIAGNOSTIC_ONLY" and native["motion_authorization"]=="NONE"
         and native["acceptance"] is False and native["status"]=="MEASURED_REVIEW_REQUIRED"
         and native["callback_errors"]==0 and not native["native_stats_truncated"],"NATIVE_SCOPE")
    ns=native["native_stats"]
    need(0<len(ns)==native["native_stats_received"]<=24000,"NATIVE_COUNT")
    need(all(all(type(x[k]) is int and x[k]>=0 for k in ("steady_ns","sim_ns","real_ns","iterations"))
             and type(x["paused"]) is bool and math.isfinite(x["native_rtf"]) for x in ns),"NATIVE_ROW")
    need(all(y["steady_ns"]>x["steady_ns"] and y["sim_ns"]>=x["sim_ns"] and y["real_ns"]>=x["real_ns"] and y["iterations"]>=x["iterations"]
             for x,y in zip(ns,ns[1:])),"NATIVE_EPOCH")
    stop=audit(p/"raw_stop",source,run,diagnostic_prefix=True)
    events=rows(p/"raw_stop/nav_events.jsonl");pose=rows(p/"motion_pose.jsonl")
    resource=rows(p/"architecture_shadow/resource_samples.jsonl")
    m=e["moving"];fault=js(p/"first-fault.json") if (p/"first-fault.json").is_file() else None
    legs={};spans={}
    for i,leg in enumerate(LEGS):
        found=[x for x in m["legs"] if x["leg"]==leg]
        if i>=len(stop["legs"]):
            legs[leg]=dict(terminal="NOT_RUN");continue
        proof=stop["legs"][i];a,b,z=events[i*3:i*3+3]
        need(proof["leg"]==leg and len(found)==1,"LEG_ID")
        spans[leg]=(a["steady_ns"],b["steady_ns"]);metric=window(ns,*spans[leg])
        need(.95<=metric["native_real_to_steady"]<=1.05,"CLOCK_DISAGREEMENT")
        cpu=cpu_interval(resource,*spans[leg],metric["sim_ns"]/1e9,clock_ticks)
        x=found[0];path=[q["robot_world"]["xyz"][:2] for q in pose if q["phase"]=="e-product_"+leg]
        live=(proof["terminal"]=="SUCCEEDED" and x.get("status")=="SUCCEEDED" and x.get("goal_uuid")==proof["goal_uuid"]
              and x.get("stop_verified") is True and (fault is None or fault["steady_ns"]>z["steady_ns"]))
        legs[leg]=dict(terminal=proof["terminal"],stop_review=proof["stop_review"],goal_uuid=proof["goal_uuid"],
             safety_review="DIAGNOSTIC_LIVE_GUARDS_PASS" if live else "HOLD",points=path,rtf=metric,cpu=cpu,
             dds_clock_rtf="NOT_MEASURED_FROM_DDS_CLOCK_IN_THIS_REVIEW")
    all_active=None
    if all(legs[x]["terminal"]=="SUCCEEDED" and legs[x].get("safety_review")=="DIAGNOSTIC_LIVE_GUARDS_PASS" for x in LEGS):
        all_active=dict(rtf=window(ns,spans[LEGS[0]][0],spans[LEGS[-1]][1]))
    return arm|dict(source_sha=source,archive_sha256=ident["archive_sha256"],archive_index_verified=True,
        fingerprint=fp,legs=legs,all_active=all_active,ai_enabled=False,direct_velocity_commands=0,product_acceptance=False,
        owner_acceptance="HOLD",motion_authorization="NONE",strict_b="NOT_RUN",first_error=e["first_error"],
        raw_sizes=sizes,record_counts=counts,full_stop_replay=stop,
        i2_admission=i2,i2_profile=e.get("mvp_i2_profile"),i2_live_batch=e.get("mvp_i2_live_batch"),
        scope=i2["scope"] if i2 is not None else SCOPE)
def main():
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","release","out"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--source",required=True);p.add_argument("--run",required=True)
    p.add_argument("--clock-ticks",required=True,type=int);a=p.parse_args()
    need(0<a.clock_ticks<=10000,"CLOCK_TICKS")
    with tempfile.TemporaryDirectory() as dst:
        root,ident=intake(a.tar,a.sidecar,dst)
        result=review(root,ident,js(a.release),a.source,a.run,clock_ticks=a.clock_ticks)
    with a.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
