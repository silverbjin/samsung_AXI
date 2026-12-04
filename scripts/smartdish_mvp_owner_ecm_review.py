"""Read-only native RTF review of the separately scoped Owner ECM diagnostic."""
import argparse,hashlib,json,tempfile
from pathlib import Path
from smartdish_mvp_owner_ecm_diag import SCOPE,VERDICT,need
from smartdish_e_rtf80_gate import measure,LEGS
def js(p):return json.loads(p.read_text())
def review(root,repo,source,run):
    from smartdish_e_arch_owner_manifest import verify
    from smartdish_e_perf06_startup_review import verify as startup
    from smartdish_e_product_odom import audit
    from smartdish_e_perf_runtime_binding import verify as runtime_manifest
    p=root/"session";e=js(p/"evidence.json");m=e["moving"]
    need(e["source_sha"]==source and str(e["run_id"])==run and e["scope"]==SCOPE and e["verdict"]==VERDICT and e["first_error"] is None and e["ai_enabled"] is False and e["product_acceptance"] is False and e["owner_acceptance"]=="HOLD","MVP_OWNER_RTF_SCOPE")
    from smartdish_mvp_ecm_ab import arm_for_run,detail_files_ok
    release=js(repo/"docs/reports/smartdish/e/performance/MVP_G06_OWNER_DIAGNOSTIC_RELEASE.json")
    arm=arm_for_run(release,run) if release.get("ecm_comparison") is not None else None
    from smartdish_mvp_i2_mppi_profile import admission as i2_admission,review_runtime
    i3=None
    if release.get("i3_route") is not None:
        from smartdish_mvp_i3_live_route import check_release
        from smartdish_mvp_i3_live_admission import prepare,LEDGER
        i3=check_release(release,js(repo/LEDGER),prepare(repo),source,run,release["tested_source_sha"])
        need(e.get("mvp_i3_route_admission")==i3,"MVP_I3_ROUTE_REVIEW_ID")
        i2=None
    else:i2=i2_admission(release,source,run,repo)
    expected=True if i2 is not None or i3 is not None else (arm["detailed_ecm"] if arm is not None else False)
    need(e.get("mvp_ecm_comparison")==arm and e.get("mvp_i2_admission")==i2,"MVP_OWNER_RTF_ECM_ARM")
    d=e["mvp_ecm_screen"];need(d["scope"]==SCOPE and d["strict_b"]=="NOT_RUN" and d["detailed_ecm"] is expected and d["compact_qa"] is False and m["ecm_review"]["pass"] is False,"MVP_OWNER_RTF_ECM")
    detail_files_ok(expected,(p/"ecm_ticks.tsv").is_file(),(p/"ecm_pairs.tsv").is_file())
    manifest=verify(root,repo,source,run,"off")
    need(runtime_manifest(e,source,run,True,acceptance=False)["profile_contract"]["profile"]=="DEV","MVP_OWNER_RTF_PROFILE")
    start=startup(root,source,run,owner=True);stop=audit(p/"raw_stop",source,run)
    from smartdish_mvp_owner_ecm_diag import BASE,INTEGRATED,OPT_FLAGS
    profile=e.get("mvp_owner_execution_profile",BASE)
    need(profile==release.get("sentinelx_profile",BASE) and profile in (BASE,INTEGRATED),"MVP_OWNER_RTF_PROFILE_RELEASE")
    optimized=None
    if profile==INTEGRATED:
        from smartdish_e_rtf04_owner_native import audit as recorder_audit
        from smartdish_e_rtf05_runtime import audit as tf_audit
        from smartdish_e_arch_contact_admission import verify_receipt
        import yaml
        cfg=js(p/"architecture_shadow/safety_config.json")
        nr=recorder_audit(root,repo,source,run,"off");tr=tf_audit(root,source,run,mode="off");cr=verify_receipt(root,source,run,repo,cfg)
        rv=manifest["passive_rviz"]
        need(e["mvp_owner_optimization_flags"]==OPT_FLAGS==release["optimization_flags"] and nr is not None and tr is not None and cr is not None and rv is not None and rv["frame_rate"]==10,"MVP_OWNER_RTF_OPTIMIZATION_RECEIPTS")
        need(e["mvp_tf_ingress_requested"] is True and e["tf_ingress"]["thread_joined"] and e["tf_ingress"]["error"] is None,"MVP_OWNER_RTF_TF_INGRESS")
        config=yaml.safe_load((p/"static/live_nav2.yaml").read_text())
        if i3 is not None:
            from smartdish_mvp_promoted_mppi import review_promoted
            from smartdish_mvp_i3_live_admission import LEDGER
            from smartdish_qw08_archive_review import sha
            live=e["mvp_i3_live_batch"]
            need(review_promoted(config,e["nav_recovery_policy"],js(repo/LEDGER),e["mvp_i3_promoted_profile"],source,run,live["configuration"]["live"]["actual"])==live,"MVP_I3_LIVE_MPPI")
            a=p/"architecture_shadow";d=a/"safety/native_ingress"
            n=js(d/"native.json");t=js(a/"safety/native_terminal.json");pump=js(d/"pump_receipt.json");settle=js(d/"startup_settle.json")
            need(cfg.get("mvp_i3_native_release")==i3 and t["source_sha"]==settle["source_sha"]==source and t["run_id"]==settle["run_id"]==run and settle["scope"]==i3["scope"] and settle["depth"]==16 and settle["elapsed_s"]>=.25,"MVP_I3_NATIVE_ID")
            need(sha(root/"native_ingress/p4_native_ingress")==i3["native_binary_sha256"] and (d/"native.log").read_text().splitlines().count("MVP_I3_LIVE_DEPTH=16")==1 and n["status"]=="COMPLETE" and n["qos_events"]==0 and n["received"]==n["committed"]==t["accepted"]>0 and t["error"] is None and t["fault"] is None and pump["error"] is None and 0<pump["high_water_chunks"]<=pump["capacity_chunks"]==128,"MVP_I3_NATIVE_RECEIPT")
        elif i2 is None:
            need(config["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"]==2000,"MVP_OWNER_RTF_MPPI_BASE")
        else:
            live=e["mvp_i2_live_batch"]
            need(review_runtime(config,e["nav_recovery_policy"],e["mvp_i2_profile"],i2,live["live"]["actual"])==live,"MVP_I2_LIVE_REVIEW")
        ui=js(p/"ui_loop_metrics.json")
        need(ui["policy"]=="TK_FILE_EVENT_ROS_BLOCKING_EXECUTOR_V2" and ui["status_posted"]==ui["status_delivered"] and ui["status_pending"]==0,"MVP_OWNER_RTF_UI_EVENT")
        od=js(p/"mvp_odom_consumption_receipt.json")
        need(od==e["mvp_odom_consumption"] and od["guard_checks"]>0 and od["count"]>=od["runtime_count"]>0 and od["motion_authorization"]=="NONE" and release["odom_boundary"]=="I1_SHARED_ORIGINAL_ODOM","MVP_OWNER_RTF_ODOM_CONSUMPTION")
        optimized=dict(recorder=nr,offline_tf=tr,contact=cr,rviz=rv,ui=ui,mppi_batch=1500 if i2 is not None or i3 is not None else 2000,odom_consumption=od)
        if i3 is not None:optimized["native_ingress"]={"received":n["received"],"committed":n["committed"],"accepted":t["accepted"],"depth":16,"qos_events":0,"pump":pump,"live_dds_source_denominator":"NOT_MEASURED"}
    need(e["navigate_to_pose_goals_sent"]==3 and e["velocity_commands_published"]==0 and m["nav_quiescent"] is True and len(m["legs"])==3 and all(v["status"]=="SUCCEEDED" for v in m["legs"]),"MVP_OWNER_RTF_ROUTE")
    transfers=m["transfers"];need(len(transfers)==2 and [v["operation"] for v in transfers]==["LOAD","UNLOAD"] and all(v["status"]=="ACK" for v in transfers) and len(set(transfers[0]["entity_ids"]))==3 and transfers[0]["entity_ids"]==transfers[1]["entity_ids"] and transfers[1]["tray_count"]==0,"MVP_OWNER_RTF_TRANSFER")
    need(e["mvp_camera_observer"]["frames"]==e["mvp_camera_observer"]["trigger_count"]==0 and m["mode_review"]["ai_dds_events"]==m["mode_review"]["ai_artifacts"]==0,"MVP_OWNER_RTF_OFF")
    from smartdish_mvp_gazebo_teardown import evaluate
    teardown=evaluate(e)
    need(teardown["pass_gate"] and (e["launch_child_review"]["pass"] or e.get("mvp_gazebo_teardown_gate")==teardown),"MVP_OWNER_RTF_CLEAN")
    a=p/"architecture_shadow";b=(a/"perf_native.json").read_bytes();r=js(a/"perf_native_receipt.json")
    need(r["source_sha"]==source and r["run_id"]==run and r["measurement_sha256"]==hashlib.sha256(b).hexdigest() and r["child_exit"]==0 and r["forced"] is False and r["error"] is None and r["status"]=="MEASURED_REVIEW_REQUIRED","MVP_OWNER_RTF_RECEIPT")
    events=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").read_text().splitlines()]
    spans={leg:(events[3*i]["steady_ns"],events[3*i+1]["steady_ns"]) for i,leg in enumerate(LEGS)}
    metric=measure(json.loads(b),spans,source,run)
    return dict(scope=i3["scope"] if i3 is not None else i2["scope"] if i2 is not None else SCOPE,ecm_comparison=arm,i2_admission=i2,i3_admission=i3,teardown=teardown,execution_profile=profile,optimization_evidence=optimized,metric=metric,stop=stop,startup=start,renderer=(root/"renderer.log").read_text(),manifest=manifest,strict_b="NOT_RUN",product_acceptance=False,owner_acceptance="HOLD",goal_pass=False,motion_authorization="NONE")
def main():
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","repo","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("source-sha","run-id"):p.add_argument("--"+k,required=True)
    a=p.parse_args()
    try:
        from smartdish_e_product_qa_adapter import intake
        with tempfile.TemporaryDirectory() as d:
            root,ident=intake(a.tar,a.sidecar,d)
            result=review(root,a.repo,a.source_sha,a.run_id)|{"archive":ident}
        rc=0
    except Exception as exc:
        result=dict(scope=SCOPE,result="HOLD",error=repr(exc),product_acceptance=False,owner_acceptance="HOLD",goal_pass=False);rc=3
    with a.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(result,allow_nan=False));return rc
if __name__=="__main__":raise SystemExit(main())
