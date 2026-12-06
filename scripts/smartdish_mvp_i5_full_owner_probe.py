#!/usr/bin/env python3
"""I5 full Owner server-only probe; no new motion authority."""
import hashlib,json,os,pathlib,subprocess
from smartdish_mvp_i5_gui_stationary import probe
from smartdish_mvp_i5_gz_system_boundary import ROOT
from smartdish_mvp_i5_dart_fixture import DART,PLUGIN
PURPOSE="I5_FULL_OWNER_ACTUAL_SERVER_PHASE_ATTRIBUTION"
PRIOR_SOURCE="5bdaa70b2b133dc02ea644912f817b33e6c02169"
PRIOR_ARCHIVE="aef4d6eac912e1fa5083b6b97a317ae5d633c7e0111224fe99f08de3b2fb0746"
PRIOR_REVIEW="f78816af7891f7864cf993fac935a363dfec3f180a2348238bbcddd9d6ddf2ee"
GUI_REVIEW="5c3d413bf4eac88b1b815d0b1fa602807124f3c68884f946cff5fc86965f1ecf"
SPEC=dict(purpose=PURPOSE,prior_archive_sha256=PRIOR_ARCHIVE,prior_review_sha256=PRIOR_REVIEW,gui_review_sha256=GUI_REVIEW,sched_stride=100,server_only=True,physical_hold_preserved=True,localization_startup="EXPLICIT_MANAGER_ONCE",startup_red_review_sha256="2271e67ed1376f08d1a1404f9a2a45ea04a71e623893aac42e9cf5d15ac3ea5c")
BULLET_SPEC=dict(SPEC,collision_detector="bullet",collision_screen_sha256="29cef35f1414491ebd6d16d2085568caaf9b3817869bf4c2f39af06efdc1a86c",ode_full_owner_review_sha256="35bd7cf06171bdd1dd2067e95ec2a0543c4c3b753fa118866240e0522ee521b5",contact_stride=100)
ODE_MATCHED_SPEC=dict(BULLET_SPEC,collision_detector="ode")
P00_SPEC=dict(BULLET_SPEC,attribution_enabled=False,detector_witness_stride=1000)
P02_PAIR=[12,13]
P05_MASK=[12,13,14,15]
P04_COMPARISON="92fc147d4998a3c09e2110ceca0cfeb1fb45074e5005c770d2938609dadb7ff2"
P02_PRIOR="667f323514ec89c8aedc51ff7bc50b8b545ca2affe67c64aeba8f70da0c1a9c0"
P02_COMPARISON="3b8cf27a8b2b575dd65043b7bfe4052752e8f1138069b341488cff40a78eb5f1"
ENV=("SMARTDISH_I5_SERVER_PROBE_SO","SMARTDISH_I5_SERVER_PROBE_TRACE","SMARTDISH_I5_SERVER_PROBE_DART")
def need(ok,code):
    if not ok:raise ValueError("I5_FULL_OWNER_"+code)
def sha(p):
    with pathlib.Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def check_probe_release(spec,ledger,row,parent,run):
    from smartdish_mvp_step2ms_contract import selected,admission,DETAIL
    step2=selected(row,ledger["next"]["claim"])
    need(not step2 or spec==P00_SPEC,"STEP2MS_SPEC")
    need(spec in (SPEC,BULLET_SPEC,ODE_MATCHED_SPEC,P00_SPEC),"SPEC")
    p=ledger["integrated_profile"];i=p["i5"];prior=p["i3_preparation"]["integrated_route_wiring"]["terminal_join"]
    need(p["native_ingress"]=="LIVE_ROUTE_DIAGNOSTIC_PASS" and prior["source_sha"]==PRIOR_SOURCE and prior["proof"]["archive_sha256"]==PRIOR_ARCHIVE and prior["proof"]["independent_review_sha256"]==PRIOR_REVIEW and prior["proof"]["result"]=="PASS","PRIOR_ROUTE")
    need(i["gui_rx_stationary"]["review_sha256"]==GUI_REVIEW and i["gui_rx_stationary"]["full_owner_runtime"] is False and i["next_detail"] in (("I5_BULLET_FULL_OWNER_DIAGNOSTIC_ADMISSION","I5_BULLET_FULL_OWNER_RETRY_ADMISSION","I5_BULLET_FIXTURE_HASH_REPAIR_ADMISSION","I5_DDS_D01_ACTUAL_PRODUCT_ADMISSION","I5_DDS_D02_RELIABLE_STOP_ADMISSION","I5_DDS_D03_RELIABLE_STOP_REPEAT_ADMISSION") if spec==BULLET_SPEC else (("I5_ODE_RELIABLE_MATCHED_ADMISSION",) if spec==ODE_MATCHED_SPEC else (("I5_P00_NATIVE_PRODUCT_QA_ADMISSION","I5_P01_CONTACT_NATIVE_ADMISSION","I5_P01_D06_WRITER_ADMISSION","I5_P02_SOLVER_AFFINITY_ADMISSION","I5_P03_NAV_COMPOSITION_ADMISSION","I5_P04_LAUNCH_PARTITION_ADMISSION","I5_P05_SOLVER_MASK_ADMISSION",DETAIL) if spec==P00_SPEC else ("FULL_OWNER_ACTUAL_PHASE_SERVER_PROBE_AND_SCHEDULER_ADMISSION",)))),"GUI_REVIEW")
    if spec==BULLET_SPEC:
        s=i["collision_screen"];o=i.get("ode_full_owner_reference",i["full_owner_terminal"])
        if i["next_detail"]=="I5_BULLET_FULL_OWNER_RETRY_ADMISSION":
            z=i["bullet_startup_red"];c=ledger["next"]["claim"]
            need(z["review_sha256"]=="2f73ae27e6c6638e4aa4b66eced8c0f99d129970b24c4391c22e475290105be3" and z["status"]=="CLOSED_DDS_CLOCK_LOSS_NO_GOAL" and z["goals"]==0 and z["dds_fault"]=="DDS_MESSAGE_LOST" and z["retry_limit"]==z["retries_started"]==1 and c["retry_index"]==1 and c["retry_of"]=="job_a8c19caf5417","BULLET_RETRY")
        if i["next_detail"]=="I5_BULLET_FIXTURE_HASH_REPAIR_ADMISSION":
            z=i["bullet_load_hash_red"];c=ledger["next"]["claim"]
            need(z["status"]=="CLOSED_LOAD_HASH_MISMATCH_BEFORE_MUTATION" and z["review_sha256"]=="be54edc05356f99d00ef583f143ef180590300b867f618fca3df564b7780762e" and z["fixture_mutation_calls"]==0 and z["stop_verified"] is True and z["native_qos_events"]==0 and c["repair_of"]=="job_4f3c344ae8d0" and c["repair_scope"]=="WORLD_MANIFEST_HASH_ONLY","BULLET_HASH_REPAIR")
        if i["next_detail"]=="I5_DDS_D01_ACTUAL_PRODUCT_ADMISSION":
            z=i["dds_actual_load"];d=i["dds_d01"];c=ledger["next"]["claim"];q=d["admission_ci"]
            need(z["status"]=="CLOSED_BOTH_ARMS_EXACT_NO_MOTION_ROOT_CAUSE_UNPROVEN" and z["claim_closed"] is True and z["receipt_sha256"]=="44732cdcba1f87ec147e41cd8a664a61701d51a6ef01e7e59f385c824f8faf92" and z["raw_hashes_verified"]==128 and d["status"]=="ADMISSION_CI_VERIFIED" and d["root_cause"]=="UNPROVEN" and d["product_acceptance"] is False and q["conclusion"]=="success" and q["source_sha"]==parent and q["run_id"]==row["component_run"] and q["receipt_sha256"]==row["component_receipt_sha256"] and c["diagnostic_scope"]=="D01_EXISTING_LOCALHOST_OBSERVATION_ONLY" and c["transport"]=="LOCALHOST_DEFAULT" and c["prior_dds_receipt_sha256"]==z["receipt_sha256"],"DDS_D01_ADMISSION")
        if i["next_detail"]=="I5_DDS_D02_RELIABLE_STOP_ADMISSION":
            d=i["dds_d01"];m=i["dds_d02"];c=ledger["next"]["claim"];q=m["admission_ci"]
            need(d["status"]=="D01_BOUNDARY_JOINED_OBSERVATION_ONLY" and d["terminal_review_sha256"]=="21b7b8b90f4f7361ada4f5023fc13fae88879fc736c9e1ef7f2170cf2c03168d" and m["status"]=="ADMISSION_CI_VERIFIED" and m["product_acceptance"] is False and m["root_cause"]=="UNPROVEN" and q["conclusion"]=="success" and q["source_sha"]==parent and q["run_id"]==row["component_run"] and q["receipt_sha256"]==row["component_receipt_sha256"] and c["diagnostic_scope"]=="D02_STOP_ODOM_RELIABLE_ONLY" and c["transport"]=="LOCALHOST_DEFAULT" and c["stop_odom_reliability"]=="RELIABLE" and c["prior_d01_review_sha256"]==d["terminal_review_sha256"],"DDS_D02_ADMISSION")
        elif i["next_detail"]=="I5_DDS_D03_RELIABLE_STOP_REPEAT_ADMISSION":
            d=i["dds_d02"];m=i["dds_d03"];c=ledger["next"]["claim"];q=m["admission_ci"]
            need(d["candidate_verdict"]=="ONE_RUN_DDS_SCOPE_PASS_PENDING_REPEAT" and d["terminal_review_sha256"]=="1aa79a4fc079a157910554ce97e805a77b09dbcda0df43fc24fec82e1f0ccabd" and d["cross_review_sha256"]=="f6655ff8b18dd25fd94bb2a65964bc0c5e08d643e225acf7e9649c779606c7b1" and d["reported_lost"]==0 and d["stop_reliable_verified"] is True and m["status"]=="ADMISSION_CI_VERIFIED" and m["product_acceptance"] is False and m["root_cause"]=="UNPROVEN" and q["conclusion"]=="success" and q["source_sha"]==parent and q["run_id"]==row["component_run"] and q["receipt_sha256"]==row["component_receipt_sha256"] and c["diagnostic_scope"]=="D03_STOP_ODOM_RELIABLE_REPEAT" and c["transport"]=="LOCALHOST_DEFAULT" and c["stop_odom_reliability"]=="RELIABLE" and c["prior_cross_review_sha256"]==d["cross_review_sha256"] and c["run_id"]!=d["run_id"] and c["repeat_index"]==1,"DDS_D03_ADMISSION")
        else:
            need(ledger["next"]["claim"].get("diagnostic_scope") not in ("D02_STOP_ODOM_RELIABLE_ONLY","D03_STOP_ODOM_RELIABLE_REPEAT"),"DDS_D02_SCOPE")
        need(s["review_sha256"]==BULLET_SPEC["collision_screen_sha256"] and s["status"]=="BULLET_ISOLATED_SCREEN_PASS_DIAGNOSTIC_FULL_ROUTE_ONLY" and s["product_acceptance"] is False and s["formal_physical"]=="HOLD" and o["review_sha256"]==BULLET_SPEC["ode_full_owner_review_sha256"] and o["status"]=="PASS_DIAGNOSTIC_PHASE_JOIN" and o["product_acceptance"] is False,"BULLET_PRIOR")
    if spec==ODE_MATCHED_SPEC:
        c=ledger["next"]["claim"];d=i["matched_ode_comparison"];q=d["admission_ci"];z=i["dds_active_route_closure"]
        need(z["status"]=="MITIGATION_VALIDATED_ACTIVE_ROUTE_ONLY" and z["receipt_sha256"]=="9919969e86c943225d30d51c00b29b1273270c5905ddf65187b0710b35ae08fd" and d["status"]=="ADMISSION_CI_VERIFIED" and d["product_acceptance"] is False and q["conclusion"]=="success" and q["source_sha"]==parent and q["run_id"]==row["component_run"] and q["receipt_sha256"]==row["component_receipt_sha256"] and c["diagnostic_scope"]=="I5_ODE_MATCHED_RELIABLE_STOP" and c["transport"]=="LOCALHOST_DEFAULT" and c["stop_odom_reliability"]=="RELIABLE" and c["dds_scope_receipt_sha256"]==z["receipt_sha256"],"ODE_MATCHED_ADMISSION")
    if spec==P00_SPEC:
        c=ledger["next"]["claim"];p01=c.get("p01_contact_native") is True
        p02="p02_solver_affinity" in c;p03="p03_nav_composition" in c;p04="p04_launch_partition" in c;p05="p05_solver_mask" in c
        if step2:admission(row,c,i,parent,run)
        d=(i["rtf80_step2ms_bridge_product"] if "bridge_partition" in c else i["rtf80_step2ms_product"]) if step2 else i["p05_solver_mask"] if p05 else i["p04_launch_partition"] if p04 else (i["p03_nav_composition"] if p03 else (i["p02_solver_affinity"] if p02 else (i["p01_contact_native"] if p01 else i["p00_product_qa"])));q=d["admission_ci"];m=i["matched_collision_result"];z=i["dds_active_route_closure"]
        need(i["next_detail"]==(DETAIL if step2 else "I5_P05_SOLVER_MASK_ADMISSION" if p05 else "I5_P04_LAUNCH_PARTITION_ADMISSION" if p04 else "I5_P03_NAV_COMPOSITION_ADMISSION" if p03 else ("I5_P02_SOLVER_AFFINITY_ADMISSION" if p02 else ("I5_P01_D06_WRITER_ADMISSION" if p01 and c.get("p01_odom_writer_depth")==64 else ("I5_P01_CONTACT_NATIVE_ADMISSION" if p01 else "I5_P00_NATIVE_PRODUCT_QA_ADMISSION")))) and ("p01_contact_native" not in c or p01),"P01_FLAG_SCOPE")
        need(m["status"]=="BULLET_MATCHED_EFFECT_OBSERVED" and m["receipt_sha256"]=="e379cc8cbcebe7d00b013df4cf83fc44a0e9fdaf234408ddea8770f7dabb5536" and z["status"]=="MITIGATION_VALIDATED_ACTIVE_ROUTE_ONLY" and d["status"]=="ADMISSION_CI_VERIFIED" and d["product_acceptance"] is False and q["conclusion"]=="success" and q["source_sha"]==parent and q["run_id"]==row["component_run"] and q["receipt_sha256"]==row["component_receipt_sha256"] and c["diagnostic_scope"]=="P00_BULLET_NATIVE_PRODUCT_QA" and c["transport"]=="LOCALHOST_DEFAULT" and c["stop_odom_reliability"]=="RELIABLE" and c["matched_collision_receipt_sha256"]==m["receipt_sha256"],"P00_ADMISSION")
        depth=c.get("stop_odom_history_depth",5)
        need(type(depth) is int and depth in (5,32),"P00_HISTORY")
        if p01:
            v=i["p00_archive_recovery"]
            need(depth==32 and v["review_sha256"]=="38714b3af080b86805783138a02acfd2ee198194ae7615ec2af2ef3f370448b3" and v["run_id"]!=run and v["product_acceptance"] is False and d["component_screen_sha256"]=="04204f59fd6b2f26006bad8fc9c69bff11779f4eca03c0a3e124a2d6591573cb" and c["p01_screen_sha256"]==d["component_screen_sha256"] and c["prior_p00_archive_review_sha256"]==v["review_sha256"],"P01_CONTACT_ADMISSION")
        if "p01_odom_writer_depth" in c:
            z=i["p01_d06_writer"]
            need(p01 and type(c["p01_odom_writer_depth"]) is int and c["p01_odom_writer_depth"]==64 and depth==32 and z["prior_review_sha256"]=="a9e029252eb24ecada112a1e72f7c883f36dd39865a1234bbb16dfc54c79a560" and c.get("prior_p01_red_review_sha256")==z["prior_review_sha256"] and z["prior_run_id"]!=run and z["prior_goals"]==0 and z["prior_reported_lost"]==2 and z["component_actual_depths"]==[10,64,32] and z["root_cause"]=="UNPROVEN" and z["product_acceptance"] is False,"D06_WRITER_ADMISSION")
        if p02:
            need(p01 and c.get("p01_odom_writer_depth")==64 and depth==32 and type(c["p02_solver_affinity"]) is list and c["p02_solver_affinity"]==P02_PAIR and all(type(x) is int for x in c["p02_solver_affinity"]) and d["prior_review_sha256"]==P02_PRIOR and c["p02_prior_review_sha256"]==P02_PRIOR and d["comparison_sha256"]==P02_COMPARISON and c["p02_comparison_sha256"]==P02_COMPARISON and i["p01_contact_native"]["review_sha256"]==P02_PRIOR and i["p01_contact_native"]["run_id"]!=run and d["component_topology"]=="OWNER_16CPU_8_SMT_PAIRS" and d["product_acceptance"] is False,"P02_AFFINITY_ADMISSION")
        if p05:
            z=i["p04_partition_comparison"];base=i["p02_solver_affinity"]
            need(p02 and not p03 and not p04 and c["p05_solver_mask"]==P05_MASK and all(type(x) is int for x in c["p05_solver_mask"]) and c["p05_p04_comparison_sha256"]==d["p05_p04_comparison_sha256"]==z["receipt_sha256"]==P04_COMPARISON and z["decision"]=="P04_NOT_PROMOTED_NO_OBSERVED_GAIN_KEEP_P02_DIAGNOSTIC" and z["matched_static"] is True and z["all_routes_matched"] is True and c["p05_p02_review_sha256"]==base["review_sha256"]=="4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41" and c["run_id"]!=base["run_id"] and d["component_scope"]=="SOLVER_TWO_SMT_PAIRS_NO_CPU_RESERVATION","P05_MASK_ADMISSION")
        if p04:
            red=i["p03_red_observation"];p2=i["p02_affinity_comparison"]
            need(p02 and not p03 and c["p04_launch_partition"] is True and c["p04_p03_red_sha256"]==red["receipt_sha256"]==d["p04_p03_red_sha256"]=="c54f1421a6ba3d30512fe596d73164918c265f2203e70719d0a1a8f684dda26e" and red["decision"]=="REJECT_COMPOSITION_RETAIN_P02_DIAGNOSTIC" and c["p04_p02_review_sha256"]==i["p02_solver_affinity"]["review_sha256"]=="4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41" and p2["dds_zero_loss"] is True and p2["physical_derivative_pass"] is True and d["component_scope"]=="LAUNCH_CHILD_LEADERS_EXCLUDE_SOLVER_PAIR" and c["run_id"]!=i["p02_solver_affinity"]["run_id"],"P04_PARTITION_ADMISSION")
        if p03:
            p2=i["p02_affinity_comparison"]
            need(p02 and c["p03_nav_composition"] is True and c["p03_prior_review_sha256"]==d["p03_prior_review_sha256"]==i["p02_solver_affinity"]["review_sha256"]=="4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41" and c["p03_comparison_sha256"]==d["p03_comparison_sha256"]==p2["receipt_sha256"]=="b5adc2374467e9210c5ce6d14543d77144712aee52bc0d5ebe7a55bfc273b309" and p2["decision"]=="RETAIN_P02_DIAGNOSTIC_FOR_P03_NOT_DEFAULT_PROMOTION" and p2["dds_zero_loss"] is True and p2["physical_derivative_pass"] is True and d["component_overlay_scope"]=="OFFICIAL_NAV2_CONTAINER_ONLY" and i["p02_solver_affinity"]["run_id"]!=run,"P03_COMPOSITION_ADMISSION")
        elif not p01 and depth==32:
            z=i["p00_dds_recurrence"]
            need(z["status"]=="CLOSED_PRE_GOAL_RELIABLE_DEPTH5_LOSS_ARCHIVE_VERIFIED" and z["review_sha256"]=="3065773c481da0ddc55a2f3289258043c55d2f3c81a5d817bee4a8663f673527" and z["archive_sha256"]=="8f6c50fd69e1d5c64319119b84ab783d83a2bd8ca15babac49f3535d0bbb5c4f" and z["reported_lost"]==2 and z["goals"]==0 and z["root_cause"]=="UNPROVEN" and c["prior_p00_red_review_sha256"]==z["review_sha256"] and c["run_id"]!=z["run_id"] and c["retry_index"]==1,"P00_D05_ADMISSION")
    red=i["full_owner_startup_red"]
    need(red["review_sha256"]==SPEC["startup_red_review_sha256"] and red["status"]=="CLOSED_STARTUP_RED_NO_GOAL_ARCHIVE_VERIFIED" and red["goals"]==0 and red["missing"]==["amcl","map","tf"] and red["product_acceptance"] is False,"STARTUP_RED")
    c=ledger["next"]["claim"]
    need(c["purpose"]==PURPOSE and c["tested_source_sha"]==parent and c["run_id"]==run and c["probe_scope"]==spec and c["product_acceptance"] is False and c["component_run"]==row["component_run"] and c["component_receipt_sha256"]==row["component_receipt_sha256"],"CLAIM")
    need(ledger["goal_pass"] is False and ledger["owner_acceptance"]=="HOLD" and ledger["product_acceptance"] is False,"HOLD")
def source(candidate=False):
    s=probe()
    snippet=r'''
static void sched_sample(const Info& info){
 if(info.iterations%100)return;
 U raw=now(CLOCK_MONOTONIC_RAW),cpu=now(CLOCK_THREAD_CPUTIME_ID);
 unsigned long long run=0,wait=0,slices=0;
 FILE* p=fopen("/proc/thread-self/schedstat","r");
 int n=p?fscanf(p,"%llu %llu %llu",&run,&wait,&slices):0;if(p)fclose(p);
 static thread_local FILE* q=nullptr;
 if(!q){
  char path[4096];const char* base=getenv("I5_TRACE");if(!base)abort();
  int npath=snprintf(path,sizeof(path),"%s.sched.%ld.%ld.tsv",base,long(getpid()),long(syscall(SYS_gettid)));
  if(npath<0||npath>=int(sizeof(path)))abort();q=fopen(path,"wx");if(!q)abort();
  fputs("iteration\tsim_ns\ttid\traw_ns\tcpu_ns\truntime_ns\twait_ns\ttimeslices\tread_ok\tread_cpu_ns\tread_raw_ns\n",q);
 }
 U dc=now(CLOCK_THREAD_CPUTIME_ID)-cpu,dr=now(CLOCK_MONOTONIC_RAW)-raw;
 auto sim=std::chrono::duration_cast<std::chrono::nanoseconds>(info.simTime).count();
 if(fprintf(q,"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu\t%llu\t%d\t%llu\t%llu\n",(unsigned long long)info.iterations,(long long)sim,long(syscall(SYS_gettid)),(unsigned long long)raw,(unsigned long long)cpu,run,wait,slices,n==3,(unsigned long long)dc,(unsigned long long)dr)<0)abort();
 fflush(q);
}
'''
    target="static void call(unsigned i,"
    need(s.count(target)==1,"SOURCE")
    s=s.replace(target,snippet+target)
    s=s.replace(" U raw_entry=now(CLOCK_MONOTONIC_RAW),before=s.seq,"," if(i==0)sched_sample(info);\n U raw_entry=now(CLOCK_MONOTONIC_RAW),before=s.seq,")
    need("if(i==0)sched_sample(info);" in s,"INSERT")
    s=s.replace(r"raw_elapsed_ns\n",r"raw_elapsed_ns\tworld_seq\n")
    s=s.replace(r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\n",r"%llu\t%lld\t%ld\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\n")
    s=s.replace("(unsigned long long)(now(CLOCK_MONOTONIC_RAW)-raw_entry))<0","(unsigned long long)(now(CLOCK_MONOTONIC_RAW)-raw_entry),(unsigned long long)s.seq)<0")
    s=s.replace("if(fprintf(syslog(i,kind),","FILE* q=syslog(i,kind);\n if(fprintf(q,")
    s=s.replace("(unsigned long long)s.seq)<0)abort();","(unsigned long long)s.seq)<0)abort();\n if(info.iterations%1000==0)fflush(q);")
    s=s.replace("if(fprintf(output(),","FILE* q=output();\n if(fprintf(q,")
    s=s.replace("(unsigned long long)s.w)<0)abort();","(unsigned long long)s.w)<0)abort();\n if(s.seq%1000==0)fflush(q);")
    if candidate:
        from smartdish_mvp_i5_collision_candidate import source as contact_source
        other=contact_source()
        start=other.index("#include <dart/constraint/ConstraintSolver.hpp>")
        end=other.index('extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv',start)
        snippet=other[start:end].replace("%10!=0","%100!=0")
        marker='extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv'
        need(s.count(marker)==1,"CONTACT_PROBE")
        s=s.replace(marker,snippet+marker).replace("++s.n;}else f(self);--s.solver;","++s.n;contacts(self);}else f(self);--s.solver;")
        need(s.count("contacts(self)")==1,"CONTACT_INSERT")
    return s
def apply_collision_candidate(world,route,scene):
    # World override is a per-run derivative only. Default product SDF untouched.
    import xml.etree.ElementTree as E
    spec=route.get("i5_server_probe")
    if spec==SPEC:return None
    need(spec in (BULLET_SPEC,ODE_MATCHED_SPEC,P00_SPEC) and route["product_acceptance"] is False and route["motion_authorization"]=="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY","COLLISION_SCOPE")
    world=pathlib.Path(world);before=sha(world);root=E.parse(world).getroot();w=root.find("world")
    manifest=world.with_suffix(".manifest.json")
    need(scene.get("world_sha256")==before and scene.get("observer_only_overlay") is True and json.loads(manifest.read_text())==scene,"COLLISION_WORLD_MANIFEST_PREIMAGE")
    need(w is not None and w.find("physics") is None,"COLLISION_ORIGINAL_PHYSICS")
    original=E.tostring(root)
    p=E.Element("physics",name="i5_candidate",type="dart")
    from smartdish_mvp_step2ms_contract import route_step,STEP
    step=route_step(route)
    need(step!=STEP or spec==P00_SPEC,"STEP2MS_COLLISION_SCOPE")
    E.SubElement(p,"max_step_size").text="0.002" if step==STEP else "0.001"
    E.SubElement(p,"real_time_factor").text="1"
    E.SubElement(E.SubElement(p,"dart"),"collision_detector").text=spec["collision_detector"]
    w.insert(0,p);data=E.tostring(root,encoding="utf-8")
    w.remove(p);need(E.tostring(root)==original,"COLLISION_WORLD_DRIFT")
    after=hashlib.sha256(data).hexdigest()
    # Both writes occur before launch; failure aborts the run, never changes the existing LOAD guard.
    world.write_bytes(data)
    need(sha(world)==after,"COLLISION_WORLD_WRITE")
    updated=dict(scene,world_sha256=after)
    tmp=manifest.with_suffix(".json.i5.tmp")
    with tmp.open("x") as f:json.dump(updated,f,sort_keys=True,indent=2);f.write("\n")
    os.replace(tmp,manifest)
    scene.update(updated)
    need(json.loads(manifest.read_text())==scene and scene["world_sha256"]==sha(world),"COLLISION_WORLD_MANIFEST_JOIN")
    return dict(scope="P00_BULLET_PRODUCT_QA_DIAGNOSTIC_ONLY" if spec==P00_SPEC else ("I5_BULLET_DIAGNOSTIC_ONLY" if spec==BULLET_SPEC else "I5_ODE_MATCHED_DIAGNOSTIC_ONLY"),before_sha256=before,after_sha256=sha(world),normalized_xml_sha256=hashlib.sha256(original).hexdigest(),detector=spec["collision_detector"],engine="dart",step_ns=step,real_time_factor=1,geometry_unchanged=True,manifest_world_sha256=scene["world_sha256"],manifest_sha256=sha(manifest),product_acceptance=False)

def detector_source(affinity=False,mask=None):
    # Only sparse detector identity; no World/Physics/scheduler/contact trace.
    s=r'''
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <ctime>
#include <dlfcn.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <dart/constraint/ConstraintSolver.hpp>
#include <dart/collision/CollisionDetector.hpp>
using F=void(*)(void*);
static F original(){
 const char* n="_ZN4dart10constraint16ConstraintSolver5solveEv";
 void* p=dlsym(RTLD_NEXT,n);
 if(!p){const char* path=getenv("I5_DART");void* h=path?dlopen(path,RTLD_LAZY|RTLD_NOLOAD):nullptr;if(h)p=dlsym(h,n);}
 if(!p)abort();return reinterpret_cast<F>(p);
}
extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv(void* self){
 static F f=original();f(self);
 static thread_local uint64_t count=0;++count;
 if(count!=1&&count%1000!=0)return;
 auto* v=static_cast<dart::constraint::ConstraintSolver*>(self);
 auto detector=v->getCollisionDetector()->getType();
 if(detector!="bullet")abort();
 static thread_local FILE* q=[](){
  const char* b=getenv("I5_TRACE");if(!b)abort();
  char path[4096];int n=snprintf(path,sizeof(path),"%s.detector.%ld.%ld.tsv",b,long(getpid()),long(syscall(SYS_gettid)));
  if(n<0||n>=int(sizeof(path)))abort();FILE* x=fopen(path,"wx");if(!x)abort();
  if(fputs("calls\tsteady_ns\tdetector\tmax_contacts\n",x)<0)abort();return x;
 }();
 timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t))abort();
 auto ns=static_cast<unsigned long long>(t.tv_sec)*1000000000ULL+t.tv_nsec;
 if(fprintf(q,"%llu\t%llu\t%s\t%zu\n",static_cast<unsigned long long>(count),ns,detector.c_str(),v->getCollisionOption().maxNumContacts)<0||fflush(q)!=0)abort();
}
'''
    if not affinity:
        need(mask is None,"P05_MASK_SCOPE")
        return s
    mask=P02_PAIR if mask is None else mask
    need(mask in (P02_PAIR,P05_MASK) and all(type(x) is int for x in mask),"P05_MASK")
    s=s.replace("#include <ctime>","#include <ctime>\n#include <sched.h>")
    s=s.replace('extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv(void* self){',r'''
static void pin_solver_thread(){
 static thread_local bool done=false;
 if(done)return;
 cpu_set_t old,mask,actual;CPU_ZERO(&old);CPU_ZERO(&mask);CPU_ZERO(&actual);
 if(sched_getaffinity(0,sizeof(old),&old)||CPU_COUNT(&old)!=16)abort();
 for(int i=0;i<16;++i)if(!CPU_ISSET(i,&old))abort();
 CPU_SET(12,&mask);CPU_SET(13,&mask);
 if(sched_setaffinity(0,sizeof(mask),&mask)||sched_getaffinity(0,sizeof(actual),&actual)||!CPU_EQUAL(&actual,&mask))abort();
 done=true;
}
static int sample_solver_cpu(){
 cpu_set_t actual,mask;CPU_ZERO(&actual);CPU_ZERO(&mask);CPU_SET(12,&mask);CPU_SET(13,&mask);
 if(sched_getaffinity(0,sizeof(actual),&actual)||!CPU_EQUAL(&actual,&mask))abort();
 int cpu=sched_getcpu();if(cpu!=12&&cpu!=13)abort();return cpu;
}
extern "C" void _ZN4dart10constraint16ConstraintSolver5solveEv(void* self){
 pin_solver_thread();
''')
    s=s.replace(r"detector\tmax_contacts\n",r"detector\tmax_contacts\tcpu\taffinity\n")
    s=s.replace(r"%llu\t%llu\t%s\t%zu\n",r"%llu\t%llu\t%s\t%zu\t%d\t12,13\n")
    s=s.replace("v->getCollisionOption().maxNumContacts)<0","v->getCollisionOption().maxNumContacts,sample_solver_cpu())<0")
    if mask==P05_MASK:
        need(s.count("CPU_SET(12,&mask);CPU_SET(13,&mask);")==2,"P05_MASK_SOURCE")
        s=s.replace("CPU_SET(12,&mask);CPU_SET(13,&mask);","CPU_SET(12,&mask);CPU_SET(13,&mask);CPU_SET(14,&mask);CPU_SET(15,&mask);").replace("cpu!=12&&cpu!=13","cpu!=12&&cpu!=13&&cpu!=14&&cpu!=15").replace(r"\t12,13\n",r"\t12,13,14,15\n")
    need("pin_solver_thread();" in s and "sample_solver_cpu())" in s,"P02_SOURCE")
    return s

def affinity_topology(mask=None):
    mask=P02_PAIR if mask is None else mask
    need(mask in (P02_PAIR,P05_MASK) and all(type(x) is int for x in mask),"P05_TOPOLOGY_MASK")
    need(sorted(os.sched_getaffinity(0))==list(range(16)),"P02_HOST_CPUS")
    pairs={pathlib.Path("/sys/devices/system/cpu/cpu"+str(i)+"/topology/thread_siblings_list").read_text().strip() for i in range(16)}
    expected={str(i)+"-"+str(i+1) for i in range(0,16,2)}
    need(pairs==expected,"P02_HOST_TOPOLOGY")
    return dict(scope="SOLVER_THREAD_ONLY_NO_CPU_RESERVATION",pair=mask,host_pairs=sorted(pairs),policy="SCHED_OTHER_UNCHANGED",other_processes="UNCHANGED")

def compile_probe(out,candidate=False,identity_only=False,affinity=False,mask=None):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False)
    cpp=out/"probe.cpp";need(not affinity or identity_only,"P02_IDENTITY_ONLY")
    cpp.write_text(detector_source(affinity,mask) if identity_only else source(candidate));lib=out/"probe.so"
    args=["g++","-std=c++17","-O2","-fPIC","-shared","-Wformat=2","-Werror=format","-I"+ROOT+"/include/gz/sim8"]
    if candidate or identity_only:
        from smartdish_mvp_i5_collision_candidate import DROOT
        args+=["-I"+DROOT+"/include","-I/usr/include/eigen3",str(cpp),"-L"+DROOT+"/lib","-Wl,-rpath,"+DROOT+"/lib","-ldart"]
    else:args+=[str(cpp)]
    subprocess.run(args+["-ldl","-o",str(lib)],check=True,timeout=90)
    return lib
def prepare_launch(out,route,env):
    spec=route.get("i5_server_probe")
    need(spec in (SPEC,BULLET_SPEC,ODE_MATCHED_SPEC,P00_SPEC) and route["motion_authorization"]=="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY" and route["product_acceptance"] is False,"ROUTE")
    from smartdish_mvp_off_acceptance_profile import selected as formal,admit as formal_admit
    admitted=formal_admit(env,route["source_sha"],route["run_id"])==route if formal(env) else env.get("SMARTDISH_MVP_I3_LIVE_ROUTE")=="1"
    need(env.get("SMARTDISH_E_MODEL_MODE")=="off" and admitted and env.get("SMARTDISH_E_SOURCE_SHA")==route["source_sha"] and env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")==route["run_id"],"ENV")
    from smartdish_mvp_bridge_split import ENV as BRIDGE_ENV,prepare as prepare_bridge
    need(not env.get("LD_PRELOAD") and not any(k in env for k in (*ENV,"SMARTDISH_I5_P04_LAUNCH_PARTITION",BRIDGE_ENV)),"ENV_CONFLICT")
    path=pathlib.Path(out).resolve()/"i5_server_probe"
    affinity=route.get("p02_solver_affinity")
    topology=None
    mask=route.get("p05_solver_mask")
    if mask is not None:need(affinity==P02_PAIR and mask==P05_MASK and not route.get("p04_launch_partition") and not route.get("p03_nav_composition"),"P05_LAUNCH_SCOPE")
    if affinity is not None:
        need(affinity==P02_PAIR and spec==P00_SPEC and route.get("p01_contact_native") is True and route.get("p01_odom_writer_depth")==64,"P02_SCOPE")
        topology=affinity_topology(mask)
    lib=compile_probe(path,spec in (BULLET_SPEC,ODE_MATCHED_SPEC),identity_only=spec==P00_SPEC,affinity=topology is not None,mask=mask)
    e=dict(env);e.update(zip(ENV,(str(lib),str(path/"trace"),DART)))
    receipt=dict(scope=PURPOSE,source_sha=route["source_sha"],run_id=route["run_id"],claim_id=route["claim_id"],spec=spec,probe_sha256=sha(lib),cpp_sha256=sha(path/"probe.cpp"),dart_sha256=sha(DART),physics_plugin_sha256=sha(PLUGIN),motion_authorization="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY",product_acceptance=False)
    if "bridge_partition" in route:
        m,v=prepare_bridge(out,route);e[BRIDGE_ENV]=str(m);receipt["bridge_partition"]=v
    if topology is not None:receipt["p02_solver_affinity"]=topology
    if route.get("p04_launch_partition") is True:
        need(topology is not None and not route.get("p03_nav_composition") and pathlib.Path("/usr/bin/taskset").is_file(),"P04_LAUNCH_SCOPE")
        e["SMARTDISH_I5_P04_LAUNCH_PARTITION"]="1"
        receipt["p04_launch_partition"]=dict(scope="LAUNCH_CHILD_LEADERS_EXCLUDE_SOLVER_PAIR",prefix="/usr/bin/taskset -c 0-11,14-15",server_prefix="/usr/bin/taskset -c 0-15",excluded=P02_PAIR,host_wide_reservation=False,owner_process_mask="UNCHANGED")
    (path/"probe_manifest.json").write_text(json.dumps(receipt,indent=2)+"\n")
    return e,receipt
