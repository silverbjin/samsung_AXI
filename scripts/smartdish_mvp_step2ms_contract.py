"""Explicit 2ms candidate authorization and independent physical step evidence.
Legacy 1ms paths and motion authority are unchanged. No environment override.
"""
import csv,hashlib,math,pathlib,re,xml.etree.ElementTree as E
STEP=2_000_000
DETAIL="I5_RTF80_STEP2MS_PRODUCT_ADMISSION"
FEASIBILITY="069d6135a7acb4401734e4cf20e2cef8335095ecfc5e0adbfbac28cb81dab9cc"
HEADLESS="3dbc7719483e72ff90bec60a544ce274d013cc6cad93155af519742e0b790dbb"
P02_REVIEW="4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41"
P02_COMPARE="b5adc2374467e9210c5ce6d14543d77144712aee52bc0d5ebe7a55bfc273b309"
def need(ok,reason):
    if not ok:raise ValueError("STEP2MS_"+reason)
def hex64(x):return isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def selected(row,claim):
    if "physics_step_ns" not in row and "physics_step_ns" not in claim:return False
    need(type(row.get("physics_step_ns")) is int and row["physics_step_ns"]==STEP and type(claim.get("physics_step_ns")) is int and claim["physics_step_ns"]==STEP,"EXACT_STEP")
    return True
def admission(row,claim,i,parent,run):
    need(selected(row,claim),"MISSING_MARKER")
    need(i["next_detail"]==DETAIL and claim.get("diagnostic_scope")=="P00_BULLET_NATIVE_PRODUCT_QA" and claim.get("p01_contact_native") is True and claim.get("p01_odom_writer_depth")==64 and claim.get("stop_odom_history_depth")==32 and claim.get("p02_solver_affinity")==[12,13] and not any(k in claim for k in ("p03_nav_composition","p04_launch_partition","p05_solver_mask")),"P02_SCOPE")
    from smartdish_mvp_bridge_split import selected as bridge_selected,candidate
    split=bridge_selected(row,claim)
    f=i["rtf80_step2ms_feasibility"];d=candidate(row,claim,i,parent) if split else i["rtf80_step2ms_product"]
    need(f["status"]=="STEP2MS_SELECTED_FOR_SCOPED_PRODUCT_CANDIDATE_PREPARATION_NOT_PROMOTED" and f["gui_rx"]["receipt_sha256"]==FEASIBILITY and f["headless"]["receipt_sha256"]==HEADLESS and f["product_acceptance"] is False,"FEASIBILITY")
    need(i["p02_solver_affinity"]["review_sha256"]==P02_REVIEW and i["p02_solver_affinity"]["run_id"]!=run and i["p02_affinity_comparison"]["receipt_sha256"]==P02_COMPARE and i["p02_affinity_comparison"]["dds_zero_loss"] is True and i["p02_affinity_comparison"]["physical_derivative_pass"] is True,"P02_REFERENCE")
    need(d["status"]=="ADMISSION_CI_VERIFIED" and d["product_acceptance"] is False and d["physics_step_ns"]==STEP and claim.get("step2ms_gui_receipt_sha256")==FEASIBILITY and row.get("step2ms_gui_receipt_sha256")==FEASIBILITY and d["gui_receipt_sha256"]==FEASIBILITY,"CANDIDATE")
    o=d["owner_component"]
    need(o["status"]=="PASS_IMU_CADENCE_SCOPE_ONLY" and (split or o["source_sha"]==parent) and o["step_ns"]==STEP and o["motion_authorized"] is False and hex64(o["receipt_sha256"]) and row.get("step2ms_owner_component_sha256")==claim.get("step2ms_owner_component_sha256")==o["receipt_sha256"],"OWNER_COMPONENT")
    return True
def route_step(route):
    if "physics_step_ns" not in route:return 1_000_000
    need(type(route["physics_step_ns"]) is int and route["physics_step_ns"]==STEP and route.get("p01_contact_native") is True and route.get("p01_odom_writer_depth")==64 and route.get("stop_odom_history_depth")==32 and route.get("dds_stop_reliable") is True and route.get("p02_solver_affinity")==[12,13] and not any(k in route for k in ("p03_nav_composition","p04_launch_partition","p05_solver_mask")) and route.get("product_acceptance") is False and route.get("motion_authorization")=="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY","ROUTE_SCOPE")
    return STEP
def verify_ticks(path,legs,step=STEP):
    need(type(step) is int and step==STEP,"STEP")
    need(len(legs)==3 and [x["leg"] for x in legs]==["TO_TABLE","TO_RETURN","TO_HOME"] and all(x["status"]=="SUCCEEDED" for x in legs),"LEGS")
    windows={x["leg"]:dict(start=int(x["start_sim_ns"]),end=int(x["end_sim_ns"]),count=0,first=None,last=None,last_iter=None) for x in legs}
    need(all(v["start"]<v["end"] for v in windows.values()),"WINDOW")
    previous=None;tail=0;total=0
    with pathlib.Path(path).open() as f:
        reader=csv.reader(f,delimiter="\t");header=next(reader)
        need(len(header)==38 and header[:3]==["sim_ns","iteration","dt_ns"],"HEADER")
        for row in reader:
            if len(row)!=38:
                need(previous is not None and previous[0]>max(v["end"] for v in windows.values()) and next(reader,None) is None,"MALFORMED_ACTIVE_OR_INTERIOR")
                tail=1;break
            t,it,dt=map(int,row[:3]);need(dt==step and t>=0 and it>0,"DT")
            if previous is not None:need(t>previous[0] and it>previous[1],"ORDER")
            previous=(t,it);total+=1
            for v in windows.values():
                if v["start"]<=t<=v["end"]:
                    if v["last"] is not None:need(t-v["last"]==step and it-v["last_iter"]==1,"ACTIVE_GAP")
                    else:v["first"]=t
                    v["last"]=t;v["last_iter"]=it;v["count"]+=1
    for v in windows.values():
        need(v["count"]>=2 and v["first"]-v["start"]<=step and v["end"]-v["last"]<=step,"WINDOW_COVERAGE")
    return dict(expected_step_ns=step,valid_rows=total,post_route_malformed_tail=tail,windows=windows,scope="EXACT_ACTIVE_STEP_AND_ITERATION_CONTINUITY")
def verify_product(root,e,claim,full):
    s=pathlib.Path(root)/"session";a=e["mvp_i3_route_admission"];c=e["i5_collision_candidate"]
    need(route_step(a)==STEP and claim["physics_step_ns"]==STEP and a["claim_id"]==claim["id"] and a["run_id"]==claim["run_id"] and a["source_sha"]==e["source_sha"] and a["tested_source_sha"]==claim["tested_source_sha"],"IDENTITY")
    w=s/"static/world.sdf"
    h=hashlib.sha256(w.read_bytes()).hexdigest()
    need(c["step_ns"]==STEP and c["after_sha256"]==c["manifest_world_sha256"]==e["world_sha256"]==h and c["geometry_unchanged"] is True and c["detector"]=="bullet","WORLD_RECEIPT")
    q=E.parse(w).find("./world/physics")
    need(q is not None and q.findtext("max_step_size")=="0.002" and q.findtext("dart/collision_detector")=="bullet" and q.findtext("real_time_factor")=="1","WORLD")
    out=verify_ticks(s/"ecm_ticks.tsv",e["moving"]["legs"])
    m=full["metric"]["windows"];need(set(m)=={"TO_TABLE","TO_RETURN","TO_HOME","ALL_ACTIVE"} and all(v["samples"]>=80 and .95<=v["native_real_to_steady"]<=1.05 for v in m.values()),"NATIVE_COVERAGE")
    if "bridge_partition" in claim:
        from smartdish_mvp_bridge_split import verify_product as bridge_review
        out["bridge_partition"]=bridge_review(s,e,claim)
    out.update(world_sha256=h,source_sha=e["source_sha"],run_id=claim["run_id"],native_samples={k:v["samples"] for k,v in m.items()},product_acceptance=False)
    return out
