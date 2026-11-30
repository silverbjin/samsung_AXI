"""Recompute entire original G03 RED shadow trace, then candidate replay.
Original archive and original independent B/Shadow verdicts are immutable.
"""
import argparse,gzip,hashlib,json,tempfile
from collections import Counter
from pathlib import Path
from smartdish_e_arch_registration_shadow import RegistrationWindow
from smartdish_e_arch_nominal_registration import seed_idle_transition
from smartdish_e_arch_fault_latch import FaultLatch
from smartdish_e_arch_safety_live_review import candidate_faults,audit
SOURCE="447e5995046f7d9c8de25cee938aadd58861f7aa";RUN="46430062898"
TAR="0bf0e7435eac7899e6d09ebfa802722c2cb0d341c0573d4e9e3c3f31e5138d01"
def js(p):return json.loads(Path(p).read_text())
def need(x,c):
    if not x:raise ValueError(c)
def replay(root,qa):
    p=Path(root)/"session";a=p/"architecture_shadow";s=a/"safety"
    b=js(qa/"e_independent_qa.json");old=js(qa/"arch_safety_live_review.json")
    need(b["verdict"]=="E_INDEPENDENT_CI_PRODUCT_AI_OFF_PHYSICAL_QA_PASS" and b["archive"]["tar_sha256"]==TAR,"G03_ORIGINAL_B")
    recomputed=audit(root,SOURCE,RUN,b)
    need(recomputed=={k:v for k,v in old.items() if k not in ("tar_sha256","internal_files")},"G03_ORIGINAL_REVIEW_MISMATCH")
    need(old["result"]=="NOMINAL_SHADOW_COMPARISON_FAIL","G03_ORIGINAL_RED")
    evs=js(s/"identity_events.json")["rows"];by_goal={x["event"]["goal_uuid"]:x for x in evs if x["event"]["kind"]=="accepted"}
    stops={x["event"]["seq"]:x for x in evs if x["event"]["kind"]=="stop_verified"}
    need(len(by_goal)==len(stops)==3,"G03_GOAL_SCOPE")
    last=None;prev_window=None;new_window=None;old_latch=FaultLatch();new_latch=FaultLatch()
    original_faults=Counter();candidate=Counter();statuses={};seeds={};first=None;recovery=None;n=0
    with gzip.open(s/"history.jsonl.gz","rt") as f:
        for line in f:
            row=json.loads(line);n+=1;ident=row["identity"];now=row["steady_s"]
            need(row["health_seq"]==n,"G03_SEQ")
            if ident is None:prev_window=new_window=None;last=row;continue
            leg=ident["leg"];statuses.setdefault(leg,Counter())
            if prev_window is None:
                prev_window=RegistrationWindow(ident);new_window=RegistrationWindow(ident)
                ev=by_goal[ident["goal_uuid"]]
                seed=seed_idle_transition(new_window,ev["event"],ev["received_ns"],stops.get(ev["event"]["seq"]-1),last)
                if seed is not None:seeds[leg]=seed
            need(prev_window.observe(ident,row["pose_tf"],now)==row["registration_candidate"],"G03_ORIGINAL_REGISTRATION_REPLAY")
            old_latch.observe(row);need(old_latch.fields()=={k:row[k] for k in old_latch.fields()},"G03_ORIGINAL_LATCH_REPLAY")
            original_faults.update(old_latch.heartbeat_faults(row["candidate_faults"]))
            reg=new_window.observe(ident,row["pose_tf"],now)
            changed=row|{"registration_candidate":reg}
            faults=candidate_faults(changed);changed["candidate_faults"]=faults
            new_latch.observe(changed);candidate.update(new_latch.heartbeat_faults(faults));statuses[leg][reg["status"]]+=1
            if row["health_seq"]==5930:first=dict(old=row["registration_candidate"],new=reg,first_fault=row["first_safety_fault"],origin_seq=last["health_seq"])
            if row["health_seq"]==5931:recovery=reg
            last=row
    need(n==8489 and original_faults and not candidate and new_latch.fields()["first_safety_fault"] is None,"G03_REPLAY_CANDIDATE_NOT_GREEN")
    need(first and first["origin_seq"]==5929 and first["old"]["reason"]=="ARCH_REGISTRATION_NO_ORIGINAL_PAIR" and first["new"]["status"]=="RECENT_ORIGINAL_TF_PENDING" and recovery["status"]=="EXACT_CURRENT","G03_REPLAY_BOUNDARY")
    need(seeds["TO_HOME"]["origin_health_seq"]==5929 and first["new"]["pair_stamp_ns"]==148900000000,"G03_ORIGINAL_PAIR")
    return dict(result="G03_ORIGINAL_RED_NOMINAL_TRANSITION_REPLAY_PASS",source_sha=SOURCE,run_id=RUN,original_actual_mission="PASS",original_b="PASS",original_shadow="FAIL",history_rows=n,original_faults=original_faults,candidate_faults=candidate,candidate_registration=statuses,first=first,recovery=recovery,seeds=seeds,scope="OFFLINE_REPLAY_NOT_LIVE_GREEN",motion_authorization="NONE",safety_equivalence="NOT_PROVEN")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","qa","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,meta=intake(a.tar,a.sidecar,d);need(meta==dict(tar_sha256=TAR,internal_files=126),"G03_ARCHIVE")
        r=replay(root,a.qa)|meta
    a.out.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
