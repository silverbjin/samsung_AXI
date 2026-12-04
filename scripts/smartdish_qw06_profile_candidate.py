#!/usr/bin/env python3
"""Offline QW06 profile candidate. No ROS calls, runtime activation or motion permission."""
import argparse,copy,hashlib,json,math,statistics
from pathlib import Path
SOURCE="9962ca105c3ddb2310d91b2ffc688b0aee8e9869"
RUN="20261202T055219Z-34639"
BASE_HASHES={"motion_pose.jsonl":"7b44fe28f7ccb4d563740709a0bf0352a8f1f3d510145448b28635845a0b5c44",
             "raw_stop/nav_events.jsonl":"07eef4fde53ca3be36c87df61c06a8710753554cb19379c18eab284cef545883",
             "evidence.json":"c673e5c39239da6830558c259c07008db63f83cbd002af5c5c79acff7de7cc80",
             "static/live_nav2.yaml":"5bb3bf2bbc6fa75791fce7f1048312d8cd030386abd77db988e21fae3b3575a8"}
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
def need(ok,code):
    if not ok:raise ValueError(code)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def params(p):
    f=p["controller_server"]["ros__parameters"]["FollowPath"]
    sm=p["velocity_smoother"]["ros__parameters"]
    need(f["plugin"]=="nav2_mppi_controller::MPPIController" and f["motion_model"]=="DiffDrive","QW06_CONTROLLER")
    need((f["vx_max"],f["vx_min"],f["wz_max"],f["ax_max"],f["ax_min"],f["az_max"])==(.20,-.08,.60,.25,-.25,.60),"QW06_COMMAND_CAP")
    need(sm["max_velocity"]==[.20,0.,.60] and sm["min_velocity"]==[-.08,0.,-.60] and sm["max_accel"]==[.25,0.,.60] and sm["max_decel"]==[-.25,0.,-.60],"QW06_SMOOTHER_CAP")
    need((f["time_steps"],f["model_dt"],f["iteration_count"],f["batch_size"])==(56,.05,1,2000),"QW06_BASELINE_PROFILE")
    return f
def candidate(p):
    params(p);c=copy.deepcopy(p)
    c["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"]=1500
    verify(p,c)
    return c
def verify(base,proposed):
    params(base)
    f=proposed["controller_server"]["ros__parameters"]["FollowPath"]
    need(type(f["batch_size"]) is int and f["batch_size"]==1500,"QW06_BATCH")
    reverse=copy.deepcopy(proposed);reverse["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"]=2000
    need(reverse==base,"QW06_UNRELATED_PARAM_DRIFT")
    return True
def summarize(rows):
    groups={k:[] for k in LEGS}
    for x in rows:
        phase=x["phase"];leg=phase.rsplit("_",1)[-1]
        # phase names contain underscores; use exact existing suffix.
        matches=[k for k in LEGS if phase=="e-product_"+k]
        need(len(matches)==1,"QW06_PHASE")
        groups[matches[0]].append(x)
    out={}
    for leg,r in groups.items():
        need(len(r)>=2,"QW06_ROWS")
        s=[x["robot_world"]["sim_ns"] for x in r]
        need(all(type(t) is int and t>0 for t in s) and all(a<b for a,b in zip(s,s[1:])),"QW06_SIM_ORDER")
        v=[x["odom_linear_mps"] for x in r];w=[x["odom_angular_radps"] for x in r]
        need(all(math.isfinite(x) and x>=0 for x in v+w),"QW06_VELOCITY")
        distance=sum(math.dist(a["robot_world"]["xyz"][:2],b["robot_world"]["xyz"][:2]) for a,b in zip(r,r[1:]))
        relative=[q for x in r for q in x["relative"]]
        need((len(relative)==3*len(r)) if leg=="TO_RETURN" else not relative,"QW06_LOADED_SCOPE")
        out[leg]=dict(rows=len(r),sim_s=(s[-1]-s[0])/1e9,path_m=distance,linear_median=statistics.median(v),linear_max=max(v),near_cap_rows=sum(x>=.18 for x in v),slow_rows=sum(x<.02 for x in v),angular_max=max(w),min_clearance=min(x["clearance_m"] for x in r),
            max_center_m=max((x["center_m"] for x in relative),default=None),max_dish_tilt_rad=max((x["tilt_rad"] for x in relative),default=None))
    return out
def analyze(root):
    root=Path(root)
    need(all(sha(root/k)==v for k,v in BASE_HASHES.items()),"QW06_SOURCE_HASH")
    e=json.loads((root/"evidence.json").read_text())
    need(e["source_sha"]==SOURCE and e["run_id"]==RUN and e["ai_enabled"] is False and e["first_error"] is not None,"QW06_RED_SCOPE")
    events=[json.loads(x) for x in (root/"raw_stop/nav_events.jsonl").read_text().splitlines()]
    need(len(events)==9,"QW06_NAV_COUNT")
    for i,leg in enumerate(LEGS):
        a,b,c=events[3*i:3*i+3]
        need([x["kind"] for x in (a,b,c)]==["accepted","terminal","stop_verified"] and all(x["source_sha"]==SOURCE and x["run_id"]==RUN and x["leg"]==leg and x["goal_uuid"]==a["goal_uuid"] and x["request_id"]==a["request_id"] for x in (a,b,c)) and b["terminal_status"]==c["terminal_status"]=="SUCCEEDED" and a["steady_ns"]<b["steady_ns"]<c["steady_ns"],"QW06_NAV_ID")
    with (root/"motion_pose.jsonl").open() as f:stats=summarize(json.loads(x) for x in f)
    need(all(v["near_cap_rows"]==0 for v in stats.values()),"QW06_SPEED_HYPOTHESIS_CHANGED")
    return dict(scope="RED_ARCHIVE_DIAGNOSTIC_NOT_ACCEPTANCE",source_sha=SOURCE,run_id=RUN,input_hashes=BASE_HASHES,legs=stats,
                candidate="MPPI_BATCH_1500",trajectory_samples_per_iteration=1500,baseline_samples=2000,
                sample_reduction_fraction=.25,speed_accel_limits_unchanged=True,goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE")
def main():
    p=argparse.ArgumentParser();p.add_argument("--session",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    import yaml
    result=analyze(a.session);base=yaml.safe_load((a.session/"static/live_nav2.yaml").read_text());proposed=candidate(base)
    a.out.mkdir(parents=True,exist_ok=False)
    f=a.out/"live_nav2.candidate.yaml";f.write_text(yaml.safe_dump(proposed,sort_keys=False));verify(base,yaml.safe_load(f.read_text()))
    result["candidate_sha256"]=sha(f);(a.out/"result.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n");print(json.dumps(result,allow_nan=False))
if __name__=="__main__":main()
