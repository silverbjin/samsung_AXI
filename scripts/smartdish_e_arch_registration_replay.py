"""Actual immutable G02-04 archive replay of current geometry and TF continuity.

Uses original shadow snapshots, exact accepted and stop event timestamps, actual
geometry and load IDs. Never reconstructs missing sensor/graph/contact safety
inputs from assumed values. Not a live equivalence or negative physics test.
"""
import argparse,collections,hashlib,json,tempfile
from pathlib import Path
from smartdish_e_product_qa_adapter import intake
from smartdish_e_arch_registration_shadow import RegistrationWindow
from smartdish_e_arch_safety_shadow import evaluate
from smartdish_robot.product_physics import ROBOT
from smartdish_robot.product_gazebo_backend import DISH_NAMES

SOURCE="50bed6be70f91d415d18b497f854d18f27488aef"
RUN="46369996646"
TAR="221300c943274c95a549a3809615ee5eee5955322591576c86e627811bc693b8"
def need(x,code):
    if not x:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def rows(p):return [json.loads(x) for x in p.open()]
def replay(root,qa):
    p=root/"session";e=js(p/"evidence.json");m=js(p/"moving_progress.json")
    need(e["source_sha"]==SOURCE and str(e["run_id"])==RUN and e["first_error"] is None,"ARCH_REPLAY_SOURCE")
    need(qa["verdict"]=="E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS" and qa["source_sha"]==SOURCE and str(qa["run_id"])==RUN and qa["archive"]["tar_sha256"]==TAR,"ARCH_REPLAY_B_ID")
    geom=js(p/"static/geometry.json")
    nav=rows(p/"raw_stop/nav_events.jsonl");windows=[]
    for leg in m["legs"]:
        uid=leg["goal_uuid"]
        ev=[x for x in nav if x["goal_uuid"]==uid]
        need([x["kind"] for x in ev]==["accepted","terminal","stop_verified"],"ARCH_REPLAY_UUID_TERMINAL_STOP")
        a,t,z=ev
        need(a["steady_ns"]<t["steady_ns"]<z["steady_ns"] and t["terminal_status"]=="SUCCEEDED","ARCH_REPLAY_TERMINAL_ORDER")
        ident={k:a[k] for k in ("source_sha","run_id","request_id","leg","goal_uuid")}
        need(all(x["source_sha"]==SOURCE and str(x["run_id"])==RUN and x["request_id"]==leg["request_id"] and x["leg"]==leg["leg"] for x in ev),"ARCH_REPLAY_UUID_ID")
        windows.append((a["steady_ns"]/1e9,z["steady_ns"]/1e9,leg,RegistrationWindow(ident),ident))
    need(len(windows)==3 and len({l["goal_uuid"] for _,_,l,_,_ in windows})==3,"ARCH_REPLAY_LEGS")
    out={l["leg"]:dict(samples=0,registration=collections.Counter(),geometry=collections.Counter(),max_pair_age_s=0.,max_pair_lag_ns=0,first_faults=[]) for _,_,l,_,_ in windows}
    last=0.
    for row in rows(p/"architecture_shadow/tf/history.jsonl"):
        now=row["now_steady_s"];need(now>=last,"ARCH_REPLAY_TIME");last=now
        active=[w for w in windows if w[0]<=now<=w[1]]
        if not active:continue
        need(len(active)==1,"ARCH_REPLAY_OVERLAP")
        _,_,leg,tracker,ident=active[0];d=out[leg["leg"]];d["samples"]+=1
        rr=tracker.observe(ident,row,now);d["registration"][rr["status"]]+=1
        if rr["pair_age_s"] is not None:d["max_pair_age_s"]=max(d["max_pair_age_s"],rr["pair_age_s"])
        if rr["pair_sim_lag_ns"] is not None:d["max_pair_lag_ns"]=max(d["max_pair_lag_ns"],rr["pair_sim_lag_ns"])
        snap=dict(robot=row["latest"].get(ROBOT),previous_pose_stamps=row["previous_pose_stamps"],
            dishes={n:row["latest"].get(n) for n in DISH_NAMES},loaded_ids=leg["loaded_entity_ids"] or [],
            tf_exact=(row.get("current") or {}).get("tf_exact"))
        # Graph, scan/odom and contact are NOT in these snapshots; do not fabricate.
        checks=evaluate(snap,geom,now)["checks"]
        excluded={"E_MOVING_SENSOR_OR_GRAPH","SCAN_FRESHNESS","ODOM_FRESHNESS","CLOCK_EPOCH","CONTACT_OBSERVATION","ACTUAL_VELOCITY_LIMIT","ACTUAL_MOVING_REGISTRATION"}
        for k,v in checks.items():
            if k in excluded:continue
            d["geometry"][k+":"+v["status"]]+=1
            if v["status"]!="PASS" and len(d["first_faults"])<5:d["first_faults"].append(dict(at=now,check=k,status=v["status"],metric=v["metric"]))
        if rr["status"] in ("FAIL","MISSING") and len(d["first_faults"])<5:d["first_faults"].append(dict(at=now,registration=rr))
    result=dict(scope="ACTUAL_ARCHIVE_GEOMETRY_AND_REGISTRATION_SHADOW_ONLY",historical_source=SOURCE,historical_run=RUN,source_archive_sha=TAR,legs=out,
        not_evaluated=["live_graph","independent_CM_lease","scan","odom","clock","contact","live_observer_health","negative_physics"],
        motion_authorization="NONE",existing_live_guard="UNCHANGED",safety_equivalence="NOT_PROVEN")
    result["result"]="REPLAY_EXECUTED"
    return result
def main():
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","qa","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root,id=intake(a.tar,a.sidecar,tmp)
        need(id["tar_sha256"]==TAR and id["internal_files"]==129,"ARCH_REPLAY_ARCHIVE")
        r=replay(root,js(a.qa))
    a.out.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(json.dumps(r))
    need(all(d["samples"]>0 and not d["first_faults"] and d["registration"]["EXACT_CURRENT"]>0 and d["registration"]["RECENT_ORIGINAL_TF_PENDING"]>0 for d in r["legs"].values()),"ARCH_REPLAY_CANDIDATE_NOT_GREEN")
if __name__=="__main__":main()
