#!/usr/bin/env python3
"""One-shot local terminal event producer; independent review and exact-head CAS.
No motion, no retry dispatch, no paid AI. The existing controller handles JOIN.
"""
import argparse,ctypes,hashlib,json,os,pathlib,re,select,struct,subprocess,sys,time
from smartdish_mvp_i5_full_owner_review import verify_archive,sha,need
REPO="silverbjin/samsung_AXI"
PRODUCT="feat/smartdish-mvp-runtime-lightweight"
CONTROLLER="feat/smartdish-qw-copilot-continuation"
LEDGER="docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
PLAN="docs/plans/qw_copilot_continuation/PLAN_STATE.json"
WAIT="WAIT_MVP_I5_FULL_OWNER_TERMINAL_JOIN"
READY="READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION"
SCOPE="I5_FULL_OWNER_ACTUAL_SERVER_PHASE_ATTRIBUTION"
def gh(*args,payload=None):
    return subprocess.check_output(["gh","api","repos/"+REPO+"/"+args[0],*args[1:]],input=json.dumps(payload).encode() if payload is not None else None,timeout=45)
def head(branch):
    return json.loads(gh("git/ref/heads/"+branch))["object"]["sha"]
def remote(path,ref):
    return json.loads(gh("contents/"+path+"?ref="+ref,"-H","Accept: application/vnd.github.raw+json"))
def put_commit(parent,files,message):
    need(head(PRODUCT)==parent,"product head drift")
    tree=json.loads(gh("git/commits/"+parent))["tree"]["sha"]
    payload=dict(base_tree=tree,tree=[dict(path=k,mode="100644",type="blob",content=v) for k,v in files.items()])
    t=json.loads(gh("git/trees","-X","POST","--input","-",payload=payload))["sha"]
    c=json.loads(gh("git/commits","-X","POST","--input","-",payload=dict(message=message,tree=t,parents=[parent])))["sha"]
    need(head(PRODUCT)==parent,"product head drift before CAS")
    obj=json.loads(gh("git/refs/heads/"+PRODUCT,"-X","PATCH","--input","-",payload=dict(sha=c,force=False)))
    need(obj["object"]["sha"]==c and head(PRODUCT)==c,"product ref receipt")
    return c
def event_wait(path,timeout):
    """Linux inotify close-write/move event, existing-file recovery; bounded."""
    path=pathlib.Path(path);lib=ctypes.CDLL(None,use_errno=True)
    fd=lib.inotify_init1(os.O_NONBLOCK|os.O_CLOEXEC)
    need(fd>=0,"inotify init")
    try:
        wd=lib.inotify_add_watch(fd,os.fsencode(path.parent),0x8|0x80)
        need(wd>=0,"inotify watch")
        def read():
            try:return json.loads(path.read_text())
            except (FileNotFoundError,json.JSONDecodeError):return None
        v=read()
        if v is not None:return v,"ALREADY_TERMINAL_RECOVERY"
        until=time.monotonic()+timeout
        while time.monotonic()<until:
            ready,_,_=select.select([fd],[],[],max(0,until-time.monotonic()))
            if not ready:break
            data=os.read(fd,65536);i=0
            while i<len(data):
                _,mask,_,n=struct.unpack_from("iIII",data,i);i+=16
                name=data[i:i+n].split(b"\0",1)[0];i+=n
                if name==os.fsencode(path.name) and mask&(0x8|0x80):
                    v=read()
                    if v is not None:return v,"INOTIFY_TERMINAL_CLOSE"
        raise TimeoutError("terminal event timeout")
    finally:os.close(fd)
def check_active(ledger,plan,source,run,job):
    n=ledger["next"];c=n["claim"];j=n["job"];m=plan["mvp_runtime_lightweight"];active=m["i5_full_owner_direct_job"]
    need(n["status"]==m["next"]==WAIT and j["id"]==active["job_id"]==job and c["id"]==active["claim_id"] and c["run_id"]==active["run_id"]==run and j["release_sha"]==active["source_sha"]==source and c["purpose"]==SCOPE,"active identity")
    need(ledger["goal_pass"] is False and ledger["product_acceptance"] is False and ledger["owner_acceptance"]=="HOLD" and m["activation"] is False and m["dispatch_authorized"] is False and m["active_local_diagnostic"] is None,"authority")
    return c,j
def fallback(root,archive,sidecar,term,source,run,error):
    p=root/"session/evidence.json";e=json.loads(p.read_text())
    need(e["source_sha"]==source and e["run_id"]==run,"fallback identity")
    selected=[p,root/"runner_receipt.txt",root/"supervisor.json"]
    for f in (root/"session/first-fault.json",root/"session/launch.log",root/"session/i5_server_probe/probe_manifest.json"):
        if f.is_file():selected.append(f)
    extra={}
    for name in ("architecture_shadow/processes.json","architecture_shadow/tf.log","architecture_shadow/safety/native_ingress/native.json","architecture_shadow/safety/native_ingress/native.log","architecture_shadow/safety/native_ingress/startup_settle.json","architecture_shadow/safety/native_terminal.json","i5_server_probe/trace.contacts.tsv","static/world.sdf"):
        f=root/"session"/name
        if f.is_file():
            selected.append(f)
            if name.endswith(".json"):extra[name]=json.loads(f.read_text())
            elif name.endswith(".log"):extra[name]=f.read_text(errors="replace")[-4000:]
    h,hashes=verify_archive(root,archive,sidecar,selected)
    return dict(scope=SCOPE,startup_evidence=extra,collision_candidate=e.get("i5_collision_candidate"),source_sha=source,run_id=run,archive_sha256=h,terminal_sha256=sha(term),terminal=json.loads(term.read_text()),raw_hashes=hashes,review="HOLD_TERMINAL_REVIEW_INCOMPLETE",review_error=error,first_error=e.get("first_error"),goals=e.get("navigate_to_pose_goals_sent"),direct_velocity_commands=e.get("velocity_commands_published"),localization_startup=e.get("localization_startup_control"),navigation_startup=e.get("navigation_startup_control"),physical="HOLD",formal_baab="HOLD_INCOMPLETE",goal_pass=False,owner_acceptance="HOLD",product_acceptance=False,phases={})
def dds_d01_review(root,archive,sidecar,source,run):
    """Join the new diagnostic evidence to the sealed actual archive, not to motion authority."""
    root=pathlib.Path(root);s=root/"session"
    required=["i5_dds_boundary.json","mvp_stop_odom_ingress_receipt.json"]
    optional=["mvp_odom_consumption_receipt.json","first-fault.json","architecture_shadow/safety/native_ingress/native.json","architecture_shadow/safety/native_ingress/native.log","architecture_shadow/resource_samples.jsonl","launch.log"]
    paths=[s/n for n in required+optional if (s/n).is_file()]
    missing=[n for n in required if not (s/n).is_file()]
    h,hashes=verify_archive(root,archive,sidecar,paths)
    result=dict(scope="D01_ACTUAL_ARCHIVE_BOUNDARY_NOT_MITIGATION",archive_sha256=h,raw_hashes=hashes,missing=missing,root_cause="UNPROVEN",product_acceptance=False)
    if missing:
        return dict(result,status="HOLD_D01_MISSING_BOUNDARY")
    g=json.loads((s/required[0]).read_text());o=json.loads((s/required[1]).read_text())
    need(g["source_sha"]==source and g["run_id"]==run and g["product_acceptance"] is False and g["motion_authorization"]=="NONE","D01_GRAPH_ID")
    t=o.get("dds_boundary",{});rows=g["snapshots"]
    need(len(rows)<=3 and o["callback_accounting_exact"] is True,"D01_BOUNDARY_ACCOUNTING")
    need(o["received"]==o["drained"]+o["pending"]+o["discarded_after_fault"]+o["overflow_rejected"],"D01_FIFO_ACCOUNTING")
    graph_ok=bool(rows) and any("topics" in x for x in rows) and not any("error" in x for x in rows)
    trace_ok=type(t.get("takes")) is int and type(t.get("callbacks")) is int and t.get("unmatched")==0 and t["callbacks"]==o["received"] and t["takes"]==t["callbacks"] and t.get("pending_take") is None
    return dict(result,status="D01_BOUNDARY_JOINED_OBSERVATION_ONLY" if graph_ok and trace_ok else "HOLD_D01_BOUNDARY_PARTIAL",graph=g,stop_odom=o,graph_ok=graph_ok,trace_ok=trace_ok)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",required=True);p.add_argument("--run",required=True);p.add_argument("--job",required=True);p.add_argument("--product-head",required=True);p.add_argument("--controller-head",required=True);p.add_argument("--out",type=pathlib.Path,required=True);p.add_argument("--timeout",type=int,default=1400);a=p.parse_args()
    need(re.fullmatch("[0-9a-f]{40}",a.source) and re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",a.run) and re.fullmatch("job_[0-9a-f]{12}",a.job),"arguments")
    need(1<=a.timeout<=1800 and head(PRODUCT)==a.product_head and head(CONTROLLER)==a.controller_head,"heads")
    ledger=remote(LEDGER,a.product_head);plan=remote(PLAN,a.controller_head);claim,job=check_active(ledger,plan,a.source,a.run,a.job)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    term=pathlib.Path.home()/".local/state/smartdish-rtf-stage-evidence"/("mvp-ecm-"+a.run)/"terminal_receipt.json"
    root=pathlib.Path.home()/".local/state/smartdish-e-product"/a.source/"runs"/a.run
    receipt,mode=event_wait(term,a.timeout)
    need(receipt["source_sha"]==a.source and receipt["run_id"]==a.run and type(receipt["exit_code"]) is int,"terminal identity")
    review_path=out/"review.json";archive=root/"a04-live.tar.gz";sidecar=root/"a04-live.tar.gz.sha256"
    p00=claim.get("diagnostic_scope")=="P00_BULLET_NATIVE_PRODUCT_QA"
    p01=p00 and claim.get("p01_contact_native") is True
    p02=p01 and "p02_solver_affinity" in claim
    p03=p02 and claim.get("p03_nav_composition") is True
    p04=p02 and claim.get("p04_launch_partition") is True
    p05=p02 and "p05_solver_mask" in claim
    step2=p02 and claim.get("physics_step_ns")==2000000
    reviewer="smartdish_mvp_p01_contact_review.py" if p01 else ("smartdish_mvp_p00_native_product_review.py" if p00 else "smartdish_mvp_i5_full_owner_review.py")
    cmd=[sys.executable,str(pathlib.Path(__file__).with_name(reviewer)),"--root",str(root/"a04_live"),"--archive",str(archive),"--sidecar",str(sidecar),"--terminal",str(term),"--source",a.source,"--run",a.run,"--out",str(review_path)]
    if p00:cmd=["bash","-c",'source /opt/ros/jazzy/setup.bash; exec "$@"',"p00-review",*cmd]
    res=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240 if p00 else 180)
    (out/"review.log").write_text(res.stdout)
    if res.returncode:
        r=fallback(root/"a04_live",archive,sidecar,term,a.source,a.run,res.stdout[-4000:])
        need(not review_path.exists(),"unexpected partial review")
        review_path.write_text(json.dumps(r,indent=2)+"\n")
    r=json.loads(review_path.read_text())
    need(r["physical"]=="HOLD" and r["product_acceptance"] is False and r["source_sha"]==a.source and r["run_id"]==a.run,"review identity")
    complete=r["review"]==("PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN" if p01 else ("PASS_P00_NATIVE_PRODUCT_QA_JOIN" if p00 else "PASS_DIAGNOSTIC_PHASE_JOIN"))
    bullet=claim["probe_scope"].get("collision_detector")=="bullet"
    if bullet and complete and not p00:
        try:
            from smartdish_mvp_i5_bullet_owner_review import compare
            prior=ledger["integrated_profile"]["i5"]["ode_full_owner_reference"]
            ref=remote(prior["evidence"],a.product_head)
            r["bullet_comparison"]=compare(root/"a04_live",r,claim,ref)
        except Exception as exc:
            r["bullet_comparison"]=dict(scope="BULLET_ROUTE_REVIEW",decision="HOLD_COMPARISON_INCOMPLETE",reason=repr(exc),physical="HOLD",product_acceptance=False)
        review_path.write_text(json.dumps(r,indent=2)+"\n")
    if claim.get("diagnostic_scope") in ("D01_EXISTING_LOCALHOST_OBSERVATION_ONLY","D02_STOP_ODOM_RELIABLE_ONLY","D03_STOP_ODOM_RELIABLE_REPEAT"):
        try:r["dds_d01"]=dds_d01_review(root/"a04_live",archive,sidecar,a.source,a.run)
        except Exception as exc:r["dds_d01"]=dict(status="HOLD_D01_INDEPENDENT_JOIN_ERROR",reason=repr(exc),root_cause="UNPROVEN",product_acceptance=False)
        if r["dds_d01"]["status"]!="D01_BOUNDARY_JOINED_OBSERVATION_ONLY":
            r["phase_review_before_dds_join"]=r["review"];r["review"]="HOLD_DDS_D01_RAW_JOIN";complete=False
        review_path.write_text(json.dumps(r,indent=2)+"\n")
    if claim.get("diagnostic_scope")=="D03_STOP_ODOM_RELIABLE_REPEAT":
        try:
            from smartdish_mvp_i5_dds_cross_review import repeat_decision
            first=ledger["integrated_profile"]["i5"]["dds_d02"]
            raw=gh("contents/"+first["cross_review_evidence"]+"?ref="+a.product_head,"-H","Accept: application/vnd.github.raw+json")
            need(hashlib.sha256(raw).hexdigest()==first["cross_review_sha256"],"D03_FIRST_CROSS_HASH")
            first_review=remote(first["terminal_evidence"],a.product_head)
            need(first_review["review_sha256"]==first["terminal_review_sha256"],"D03_FIRST_TERMINAL_HASH")
            cross_path=out/"cross_review.json"
            cmd=["bash","-c",'source /opt/ros/jazzy/setup.bash; exec "$@"',"dds-cross-review",sys.executable,str(pathlib.Path(__file__).with_name("smartdish_mvp_i5_dds_cross_review.py")),"--root",str(root/"a04_live"),"--archive",str(archive),"--sidecar",str(sidecar),"--review",str(review_path),"--source",a.source,"--run",a.run,"--out",str(cross_path)]
            res=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
            (out/"cross_review.log").write_text(res.stdout)
            need(res.returncode==0,"D03_CROSS_REVIEW_ERROR")
            r["dds_d03_cross"]=json.loads(cross_path.read_text())
            r["dds_d04"]=repeat_decision(json.loads(raw),first_review["review"],r["dds_d03_cross"],r)
            r["dds_d04"]["cross_review_sha256"]=sha(cross_path)
        except Exception as exc:
            r["dds_d04"]=dict(decision="HOLD",root_cause="UNPROVEN",reason=repr(exc),product_acceptance=False)
        review_path.write_text(json.dumps(r,indent=2)+"\n")
    detail="I5_FULL_OWNER_PHASE_COST_OPTIMIZATION_SELECTION" if complete else "I5_FULL_OWNER_TERMINAL_RED_SCOPE_REVIEW"
    if bullet:detail="I5_BULLET_FULL_OWNER_COMPARISON_REVIEW" if complete else "I5_BULLET_FULL_OWNER_TERMINAL_RED_SCOPE_REVIEW"
    if p00:detail=("I5_P00_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P00_NEXT_OPTIMIZATION_SELECTION") if complete else "I5_P00_TERMINAL_RED_REVIEW"
    if p01:detail=("I5_P01_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P01_CONTACT_NATIVE_COMPARISON_REVIEW") if complete else "I5_P01_TERMINAL_RED_REVIEW"
    if p02:detail=("I5_P02_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P02_SOLVER_AFFINITY_COMPARISON_REVIEW") if complete else "I5_P02_TERMINAL_RED_REVIEW"
    if p03:detail=("I5_P03_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P03_NAV_COMPOSITION_COMPARISON_REVIEW") if complete else "I5_P03_TERMINAL_RED_REVIEW"
    if p04:detail=("I5_P04_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P04_LAUNCH_PARTITION_COMPARISON_REVIEW") if complete else "I5_P04_TERMINAL_RED_REVIEW"
    if p05:detail=("I5_P05_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_P05_SOLVER_MASK_COMPARISON_REVIEW") if complete else "I5_P05_TERMINAL_RED_REVIEW"
    if step2:detail=("I5_STEP2MS_RTF80_OFF_REVIEW" if r["metric"]["result"]=="RTF80_METRIC_PASS" else "I5_STEP2MS_COMPARISON_REVIEW") if complete else "I5_STEP2MS_TERMINAL_RED_REVIEW"
    matched_ode=claim.get("diagnostic_scope")=="I5_ODE_MATCHED_RELIABLE_STOP"
    if matched_ode:
        try:
            r["matched_ode_dds"]=dds_d01_review(root/"a04_live",archive,sidecar,a.source,a.run)
            o=r["matched_ode_dds"]["stop_odom"];g=r["matched_ode_dds"]["graph"]
            pre=[x for x in g["snapshots"] if x.get("stage")=="PRE_ARM_AFTER_STARTUP_READY"]
            need(r["matched_ode_dds"]["status"]=="D01_BOUNDARY_JOINED_OBSERVATION_ONLY" and o["requested_reliability"]=="RELIABLE" and o["reported_lost"]==0 and o["overflow_rejected"]==0 and o["discarded_after_fault"]==0 and len(pre)==1 and pre[0]["stop_odom_matched_count"]==1,"ODE_MATCHED_DDS")
            r["matched_ode_dds"]["scope_pass"]=True
        except Exception as exc:
            r["matched_ode_dds"]=dict(scope_pass=False,reason=repr(exc))
        detail="I5_BULLET_MATCHED_COMPARISON_REVIEW" if complete and r["matched_ode_dds"]["scope_pass"] else "I5_ODE_MATCHED_TERMINAL_RED_REVIEW"
        review_path.write_text(json.dumps(r,indent=2)+"\n")
    ep="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_full_owner_"+a.run+".json"
    rp="docs/reports/tasks/2026-12-05_MVP_I5_FULL_OWNER_"+a.run+"_KO.md"
    event=dict(scope=SCOPE,source_sha=a.source,run_id=a.run,job_id=a.job,closed_claim=claim,closed_job=job,review=r,review_sha256=sha(review_path),terminal_event_mode=mode,worker_source_sha=a.product_head,physical="HOLD",owner_acceptance="HOLD",goal_pass=False,product_acceptance=False,next_detail=detail)
    i=ledger["integrated_profile"]["i5"];i["full_owner_terminal"]=dict(status=r["review"],scope=SCOPE,evidence=ep,report=rp,source_sha=a.source,run_id=a.run,job_id=a.job,review_sha256=event["review_sha256"],archive_sha256=r["archive_sha256"],terminal_event_mode=mode,physical="HOLD",product_acceptance=False,next_detail=detail)
    if claim.get("diagnostic_scope") in ("D01_EXISTING_LOCALHOST_OBSERVATION_ONLY","D02_STOP_ODOM_RELIABLE_ONLY","D03_STOP_ODOM_RELIABLE_REPEAT"):
        key={"D02_STOP_ODOM_RELIABLE_ONLY":"dds_d02","D03_STOP_ODOM_RELIABLE_REPEAT":"dds_d03"}.get(claim.get("diagnostic_scope"),"dds_d01")
        i[key].update(status=r["dds_d01"]["status"],terminal_job=a.job,terminal_review_sha256=event["review_sha256"],terminal_evidence=ep,root_cause="UNPROVEN",product_acceptance=False)
        if key=="dds_d02":
            o=r["dds_d01"].get("stop_odom",{})
            i[key]["stop_reliable_verified"]=o.get("requested_reliability")=="RELIABLE"
            i[key]["reported_lost"]=o.get("reported_lost")
            i[key]["candidate_verdict"]="HOLD_PENDING_INDEPENDENT_D03_SCOPE"
        if key=="dds_d03":
            i[key]["candidate_verdict"]=r["dds_d04"]["decision"]
            i["dds_d04"]=dict(r["dds_d04"],terminal_evidence=ep,terminal_review_sha256=event["review_sha256"])
    if matched_ode:i["matched_ode_comparison"].update(dict(i["full_owner_terminal"],dds_scope_pass=r["matched_ode_dds"]["scope_pass"]))
    if p00 and not p01:i["p00_product_qa"].update(dict(i["full_owner_terminal"],native_active_aggregate=r.get("native_active_aggregate"),metric=r.get("metric"),detector=r.get("detector"),dds_scope_pass=complete,physical_review=r.get("strict_physics",{}).get("strict_result",{}).get("pass",False)))
    if p03:i["p03_nav_composition"].update(dict(i["full_owner_terminal"],metric=r.get("metric"),native_active_aggregate=r.get("native_active_aggregate"),nav_composition=r.get("nav_composition"),dds_scope_pass=complete))
    if p04:i["p04_launch_partition"].update(dict(i["full_owner_terminal"],metric=r.get("metric"),native_active_aggregate=r.get("native_active_aggregate"),launch_partition=r.get("launch_partition"),dds_scope_pass=complete))
    if p05:i["p05_solver_mask"].update(dict(i["full_owner_terminal"],metric=r.get("metric"),native_active_aggregate=r.get("native_active_aggregate"),solver_affinity=r.get("solver_affinity"),dds_scope_pass=complete))
    if step2:i["rtf80_step2ms_bridge_product" if "bridge_partition" in claim else "rtf80_step2ms_product"].update(dict(i["full_owner_terminal"],metric=r.get("metric"),native_active_aggregate=r.get("native_active_aggregate"),step2ms_evidence=r.get("step2ms_evidence"),dds_scope_pass=complete))
    if p02 and not p03 and not p04 and not p05 and not step2:i["p02_solver_affinity"].update(dict(i["full_owner_terminal"],metric=r.get("metric"),native_active_aggregate=r.get("native_active_aggregate"),solver_affinity=r.get("solver_affinity"),dds_scope_pass=complete))
    if p01 and not p02:i["p01_contact_native"].update(dict(i["full_owner_terminal"],native_active_aggregate=r.get("native_active_aggregate"),metric=r.get("metric"),contact_projection=r.get("contact_projection"),effective_qos_verified=r.get("effective_qos_verified",False),dds_scope_pass=complete,physical_review=r.get("strict_physics",{}).get("strict_result",{}).get("pass",False)))
    if bullet and not p00:i["bullet_owner_terminal"]=dict(i["full_owner_terminal"],comparison=r.get("bullet_comparison",{}))
    i["next_detail"]=detail;ledger["next"]=dict(status=READY,claim=None,job=None)
    report="# I5 full Owner actual terminal review\n\n"+f"- Run {a.run}, job {a.job}, terminal exit {receipt['exit_code']}, event {mode}.\n- Review {r['review']}, original first error {r.get('first_error')}.\n- Product/physical/Owner acceptance HOLD; no performance promotion or automatic motion.\n- Next: {detail}.\n\n"
    if p00 and complete:
        report+="\n## Native RTF product-QA baseline\n\n"+json.dumps({"aggregate":r["native_active_aggregate"],"metric":r["metric"],"detector":r["detector"]},ensure_ascii=False,indent=2)+"\n"
    if complete and not p00:
        report+="| Phase | Main CPU μs | Physics μs | Outside μs | RAW μs | Scheduler wait μs | RAW RTF |\n|---|---:|---:|---:|---:|---:|---:|\n"
        for k,x in r["phases"].items():
            report+=f"| {k} | {x['main_cpu_us']:.3f} | {x['physics_cpu_us']:.3f} | {x['main_outside_physics_cpu_us']:.3f} | {x['raw_wall_us']:.3f} | {x['scheduler']['wait_ns']:.3f} | {100*x['raw_rtf']:.2f}% |\n"
        report+="\nScheduler runtime/wait and RAW clocks are separate observations; residual is not a specific cause. Compare same phase with original archived route before selecting a safe optimization.\n"
    if bullet and not p00:report+="\n## Bullet vs ODE comparison\n\n"+"```json\n"+json.dumps(r.get("bullet_comparison",{}),ensure_ascii=False,indent=2)+"\n```\n"
    if claim.get("diagnostic_scope") in ("D01_EXISTING_LOCALHOST_OBSERVATION_ONLY","D02_STOP_ODOM_RELIABLE_ONLY","D03_STOP_ODOM_RELIABLE_REPEAT"):
        report+="\\n## D01 DDS 수신 경계 독립 검수\\n\\n"+f"- 상태: {r['dds_d01']['status']}. 원본 아카이브 및 개별 파일 SHA256 대조. 근본 원인 미확정, mitigation 미판정.\\n- 기존 LOCALHOST, QoS, STOP 계약 유지. 새 계측 파일이 없거나 정합성이 부족하면 HOLD.\\n".replace("\\n","\n")
    if claim.get("diagnostic_scope")=="D03_STOP_ODOM_RELIABLE_REPEAT":
        report+="\n## D04 DDS 범위 한정 판정\n\n"+json.dumps(r["dds_d04"],ensure_ascii=False,indent=2)+"\n"
    report+="\n[Evidence]("+ep+")\n"
    need(head(CONTROLLER)==a.controller_head,"controller drift before commit")
    proof=put_commit(a.product_head,{LEDGER:json.dumps(ledger,indent=2)+"\n",ep:json.dumps(event,indent=2)+"\n",rp:report},"I5: terminal event independently reviewed and claim closed")
    (out/"product_commit.json").write_text(json.dumps(dict(proof=proof,job=a.job,review_sha256=event["review_sha256"],terminal_event_mode=mode))+"\n")
    subprocess.run(["gh","workflow","run","smartdish-qw-terminal-relay.yml","--repo",REPO,"--ref",CONTROLLER,"-f","producer_kind=mvp_i5_full_owner","-f","receipt_commit="+proof,"-f","receipt_event_id="+a.job],check=True,timeout=45)
    (out/"dispatch_receipt.json").write_text(json.dumps(dict(proof=proof,job=a.job,kind="mvp_i5_full_owner",dispatch="ACCEPTED_BY_GH_CLI_NOT_CI_SUCCESS"))+"\n")
    print(json.dumps(dict(proof=proof,job=a.job,review=r["review"],event=mode,next_detail=detail,controller_workflow_dispatched=True)))
if __name__=="__main__":main()
