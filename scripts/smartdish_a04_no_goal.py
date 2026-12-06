#!/usr/bin/env python3
"""A04 actual restaurant Nav2 ComputePathToPose diagnostic, NO NavigateToPose.
No velocity publisher. Generated candidate maps are diagnostic only.
"""
import argparse, json, math, os, subprocess, time, sys
from pathlib import Path
from collections import deque
import numpy as np
import yaml
from scipy.ndimage import distance_transform_edt
from scipy.spatial.transform import Rotation
from smartdish_a04_clearance import (
    ROOT, HALF, PADDING, REGISTRATION_MARGIN, NOMINAL, TARGETS,
    prepare, read_map, sha, save, require,
)
from prepare_nav2_params import build
from smartdish_a04_launch_overlay import prepare_launch_overlay
from smartdish_product_startup_probe import stop, quiesce_world
from smartdish_robot.product_physics import PhysicalOperations, ROBOT
from smartdish_robot.product_gazebo_backend import GazeboEntityServices, FIXTURE

def overlay(source,dst):
    base=dst.with_suffix(".s7.yaml")
    build(source,base,auto_initial_pose=True,s6_bt_ack_ms=200)
    p=yaml.safe_load(base.read_text())
    footprint=json.dumps([[-HALF,-HALF],[HALF,-HALF],[HALF,HALF],[-HALF,HALF]])
    for name in ("local_costmap","global_costmap"):
        n=p[name][name]["ros__parameters"]
        n["footprint"]=footprint;n["footprint_padding"]=PADDING;n.pop("robot_radius",None)
        if name=="global_costmap":n["track_unknown_space"]=True
    cm=p["collision_monitor"]["ros__parameters"]
    require(cm["cmd_vel_in_topic"]=="cmd_vel_smoothed" and cm["cmd_vel_out_topic"]=="cmd_vel","CM_CHAIN")
    require("FootprintApproach" in cm["polygons"] and "S4ForwardStop" in cm["polygons"],"CM_POLYGON")
    cm["S4ForwardStop"]["points"]="[[0.10,0.30],[0.58,0.30],[0.58,-0.30],[0.10,-0.30]]"
    planners=p["planner_server"]["ros__parameters"]
    for name in planners["planner_plugins"]:
        require("NavfnPlanner" in planners[name]["plugin"],"UNREVIEWED_PLANNER")
        planners[name]["allow_unknown"]=False
        planners[name]["tolerance"]=.05
    dst.write_text(yaml.safe_dump(p,sort_keys=False))
    return p

def yaw(q):
    return math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
def stamp(m):return m.sec*10**9+m.nanosec

def transform_map_to_world(gt,map_pose):
    r=math.atan2(math.sin(gt[2]-map_pose[2]),math.cos(gt[2]-map_pose[2]))
    c,s=math.cos(r),math.sin(r)
    return [gt[0]-c*map_pose[0]+s*map_pose[1],gt[1]-s*map_pose[0]-c*map_pose[1],r]
def world_xy(tf,x,y):
    c,s=math.cos(tf[2]),math.sin(tf[2])
    return np.array([tf[0]+c*x-s*y,tf[1]+s*x+c*y])
def points_dense(points,step=.025):
    require(len(points)>=2,"PATH_EMPTY")
    out=[]
    for a,b in zip(points,points[1:]):
        d=math.dist(a[:2],b[:2]);n=max(1,math.ceil(d/step))
        for i in range(n):
            out.append((a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n))
    return np.array(out+[tuple(points[-1][:2])])
def map_disk_clearance(cfg,a,points):
    res=cfg["resolution"];ox,oy=cfg["origin"][:2]
    dist=distance_transform_edt(np.pad(a==0,1,constant_values=False))[1:-1,1:-1]*res
    i=np.floor((points[:,1]-oy)/res).astype(int);j=np.floor((points[:,0]-ox)/res).astype(int)
    if not ((i>=0)&(i<a.shape[0])&(j>=0)&(j<a.shape[1])).all():return -1.
    # center-to-cell quantization + cell half-diagonal + path interpolation
    return float(np.min(dist[i,j])-math.sqrt(2)*(HALF+PADDING)-math.sqrt(2)*res-.0125)
def physical_disk_clearance(g,points,tf):
    wp=np.array([world_xy(tf,*p) for p in points]);x,y=wp[:,0],wp[:,1]
    distances=[]
    f=g["floor"]
    distances.append(("floor_boundary",np.min(np.stack([x-f["lo"][0],f["hi"][0]-x,y-f["lo"][1],f["hi"][1]-y]))))
    for c in g["obstacles"]:
        lo,hi=c["lo"],c["hi"]
        dx=np.maximum(np.maximum(lo[0]-x,x-hi[0]),0)
        dy=np.maximum(np.maximum(lo[1]-y,y-hi[1]),0)
        distances.append((c["model"]+"/"+c["collision"],np.min(np.hypot(dx,dy))))
    name,d=min(distances,key=lambda z:z[1])
    return {"obstacle":name,"all_yaw_clearance_m":float(d-math.sqrt(2)*(HALF+PADDING)-.0125),
            "registration_margin_remaining_m":float(d-math.sqrt(2)*(HALF+PADDING)-.0125-REGISTRATION_MARGIN)}
def endpoints(node,topic):
    return [{"name":x.node_name,"namespace":x.node_namespace} for x in node.get_publishers_info_by_topic(topic)]
def make_manager_clients(node,names):
    from nav2_msgs.srv import ManageLifecycleNodes
    from std_srvs.srv import Trigger
    return {name:(node.create_client(ManageLifecycleNodes,"/"+name+"/manage_nodes"),
                  node.create_client(Trigger,"/"+name+"/is_active")) for name in names}

def manager_response(node,proc,rclpy,client,request,seconds,*,spin=None):
    """Bounded real service response; preserve discovery/timeout/exception distinctions."""
    start=time.monotonic()
    deadline=start+seconds
    tick=spin if spin is not None else lambda:rclpy.spin_once(node,timeout_sec=.05)
    while not client.service_is_ready() and time.monotonic()<deadline and proc.poll() is None:
        tick()
    if not client.service_is_ready():return {"status":"SERVICE_NOT_READY","elapsed_s":time.monotonic()-start}
    f=client.call_async(request)
    try:
        while not f.done() and time.monotonic()<deadline and proc.poll() is None:
            tick()
    except BaseException:
        if not f.done():client.remove_pending_request(f)
        raise
    row={"status":"TIMEOUT","elapsed_s":time.monotonic()-start}
    if f.done():
        try:
            response=f.result()
            row.update(status="RESPONSE",success=bool(response.success))
            if hasattr(response,"message"):row["message"]=response.message
        except Exception as exc:row.update(status="EXCEPTION",error=repr(exc))
    else:
        # Avoid orphaned future; no second shutdown if actual outcome uncertain.
        client.remove_pending_request(f)
    return row

def verify_manager_ready(node,proc,rclpy,manager_clients,*,product_guard=None,result=None):
    from std_srvs.srv import Trigger
    if result is None:result={}
    for name,(manage,active) in manager_clients.items():
        def probe(seconds):
            row=manager_response(node,proc,rclpy,active,Trigger.Request(),seconds,spin=product_guard)
            row["manage_service_ready"]=manage.service_is_ready()
            return row
        if product_guard is None:row=probe(8.)
        else:
            from smartdish_e_product_manager_gate import retry_manager
            def between(seconds):
                until=time.monotonic()+seconds
                while time.monotonic()<until:
                    product_guard()
                    time.sleep(min(.05,max(0.,until-time.monotonic())))
            row=retry_manager(probe,product_guard,between=between)
        result[name]=row
    return result

def shutdown_managers(node,proc,rclpy,manager_clients,detail):
    """Use startup-discovered clients, real is_active response, then exact SHUTDOWN."""
    from nav2_msgs.srv import ManageLifecycleNodes
    from std_srvs.srv import Trigger
    result={}
    for name,(manage,active) in manager_clients.items():
        row=detail.setdefault(name,{})
        row["before"]=manager_response(node,proc,rclpy,active,Trigger.Request(),8.)
        req=ManageLifecycleNodes.Request();req.command=ManageLifecycleNodes.Request.SHUTDOWN
        row["command"]=int(req.command)
        row["response"]=manager_response(node,proc,rclpy,manage,req,40.)
        response=row["response"]
        result[name]="ACK" if response.get("status")=="RESPONSE" and response.get("success") is True else "NO_ACK"
        row["after"]=manager_response(node,proc,rclpy,active,Trigger.Request(),5.)
        if result[name]=="ACK" and not (row["after"].get("status")=="RESPONSE" and row["after"].get("success") is False):
            result[name]="POST_SHUTDOWN_STATE_UNPROVEN"
    return result

def run(a, *, product_session=None,owner=None,ci_fixture=False,ai_off=False,p3_no_goal=False,p3_route=False):
    require(not (p3_no_goal and p3_route),"P3_PHASE_CONFLICT")
    if p3_no_goal or p3_route:
        from smartdish_qw_to_return_p3_runtime import validate_scope
        require(product_session is not None and not ci_fixture,"P3_RUNTIME_SCOPE")
        validate_scope(os.environ,owner,ai_off)
    if ai_off:
        from smartdish_e_product_mode import off_ci,OFF_SCOPE,OFF_VERDICT,OWNER_OFF_SCOPE,OWNER_OFF_VERDICT
        if owner is None:off_ci(os.environ,container=Path('/.dockerenv').is_file(),fixture=ci_fixture)
        else:require(not ci_fixture and owner.get("off") is True,"E_OWNER_OFF_SCOPE")
        require(product_session is not None,"E_OFF_PRODUCT_SESSION_REQUIRED")
    require(not (ci_fixture and owner is not None),"E_CI_SYNTHETIC_OWNER_CONFLICT")
    if owner is None:
        require(os.environ.get("CI")=="true" and os.environ.get("GITHUB_ACTIONS")=="true" and
                os.environ.get("GZ_PARTITION","").startswith("smartdish_a04_") and not os.environ.get("WSL_DISTRO_NAME"),"CI_ONLY")
    else:
        from smartdish_e_product_owner_scope import require_owner,OWNER_VERDICT,OWNER_SCOPE,FIXTURE_VERDICT,FIXTURE_SESSION
        require(product_session is not None,"E_OWNER_PRODUCT_SESSION_REQUIRED")
        require_owner(owner["pin"],owner["run_id"])
        from smartdish_e_product_owner_scope import off_mode
        require(off_mode() is ai_off and owner.get("off",False) is ai_off and not (ai_off and owner.get("fixture")),"E_OWNER_MODE_MISMATCH")
        if owner.get("fixture"):OWNER_VERDICT,OWNER_SCOPE=FIXTURE_VERDICT,FIXTURE_SESSION
    if ci_fixture:
        from smartdish_e_product_owner_scope import require_ci_fixture,CI_FIXTURE_SESSION,CI_FIXTURE_VERDICT
        require_ci_fixture(os.environ["GITHUB_SHA"],os.environ["GITHUB_RUN_ID"])
        require(product_session is not None,"E_CI_SYNTHETIC_PRODUCT_SESSION_REQUIRED")
    product_scope=CI_FIXTURE_SESSION if ci_fixture else "ACTUAL_E_SINGLE_WORLD_CI_C_PREDICTOR_DOUBLE" if owner is None else OWNER_SCOPE
    product_verdict=CI_FIXTURE_VERDICT if ci_fixture else "E_SINGLE_WORLD_CI_DOUBLE_L2_PASS" if owner is None else OWNER_VERDICT
    if ai_off:product_scope,product_verdict=(OWNER_OFF_SCOPE,OWNER_OFF_VERDICT) if owner is not None else (OFF_SCOPE,OFF_VERDICT)
    if p3_no_goal or p3_route:
        from smartdish_qw_to_return_p3_runtime import SCOPE
        product_scope=SCOPE;product_verdict="P3_ACTUAL_ROUTE_COMPLETE_NOT_ACCEPTANCE" if p3_route else "P3_ACTUAL_NO_GOAL_COMPLETE_NOT_ACCEPTANCE"
    if product_session is not None:require(a.motion and a.mode=="candidate" and a.mission=="product","E_PRODUCT_SCOPE")
    from smartdish_mvp_g01_runtime import requested as mvp_requested,VERDICT as MVP_VERDICT
    mvp_light=mvp_requested(os.environ,product=product_session is not None,owner=owner,p3=p3_no_goal or p3_route,ci_fixture=ci_fixture,container=Path("/.dockerenv").is_file())
    from smartdish_mvp_owner_ecm_diag import requested as owner_diag_requested, SCOPE as OWNER_DIAG_SCOPE, VERDICT as OWNER_DIAG_VERDICT
    owner_diag=owner_diag_requested(os.environ,owner=owner,product=product_session is not None,ai_off=ai_off,p3=p3_no_goal or p3_route,fixture=ci_fixture,container=Path("/.dockerenv").is_file())
    if mvp_light:product_verdict=MVP_VERDICT
    from smartdish_mvp_ecm_screen import requested as ecm_screen_requested, SCREEN_VERDICT
    ecm_screen=ecm_screen_requested(os.environ,mvp_light=mvp_light,ai_off=ai_off,product=product_session is not None,owner=owner,p3=p3_no_goal or p3_route,fixture=ci_fixture,container=Path("/.dockerenv").is_file())
    from smartdish_mvp_ecm_screen import compact_requested
    compact_qa=compact_requested(os.environ,ecm_screen=ecm_screen)
    if ecm_screen:product_verdict=SCREEN_VERDICT
    if owner_diag:
        mvp_light=True;ecm_screen=True;product_scope=OWNER_DIAG_SCOPE;product_verdict=OWNER_DIAG_VERDICT
    from smartdish_mvp_i3_live_no_goal import requested as i3_requested,admit as i3_admit
    i3_candidate=None;i3_ledger=None
    if i3_requested(os.environ):
        require(owner is not None and p3_no_goal and not p3_route and ai_off and not owner_diag and not ci_fixture,"MVP_I3_NO_GOAL_SCOPE")
        from smartdish_qw_to_return_p3_runtime import verify_lock
        verify_lock(Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock")
        root=Path(__file__).resolve().parents[1]
        from smartdish_mvp_i3_live_admission import read as i3_read,LEDGER
        i3_candidate=i3_admit(os.environ,owner["pin"],owner["run_id"],root)
        i3_ledger,_=i3_read(root,LEDGER)
    ecm_pair_arm=None;i2_candidate=None;i3_route=None
    from smartdish_mvp_off_acceptance_profile import selected as formal_selected,admit as formal_admit,PROFILE as FORMAL_PROFILE
    formal=formal_selected(os.environ)
    if formal:
        require(owner is not None and ai_off and product_session is not None and not owner_diag and not p3_no_goal and not p3_route and not ci_fixture and not ecm_screen and not compact_qa,"MVP_OFF_FORMAL_SCOPE")
        from smartdish_qw_to_return_p3_runtime import verify_lock
        verify_lock(Path.home()/".local/state/smartdish-rtf-stage-evidence/delegated-d.lock")
        from smartdish_mvp_i3_live_admission import read as i3_read,LEDGER
        root=Path(__file__).resolve().parents[1]
        i3_route=formal_admit(os.environ,owner["pin"],owner["run_id"],root)
        i3_ledger,_=i3_read(root,LEDGER)
        mvp_light=True
    if owner_diag:
        from smartdish_mvp_owner_ecm_diag import release as owner_diag_release
        from smartdish_mvp_ecm_ab import arm_for_run
        _release=owner_diag_release(Path(__file__).resolve().parents[1],owner["pin"])
        from smartdish_mvp_i2_mppi_profile import admission as i2_admission
        if _release.get("i3_route") is not None:
            from smartdish_mvp_i3_live_route import admit as route_admit
            from smartdish_mvp_i3_live_admission import read as i3_read,LEDGER
            root=Path(__file__).resolve().parents[1]
            i3_route=route_admit(os.environ,owner["pin"],owner["run_id"],root)
            require(i3_route is not None and i3_candidate is None,"MVP_I3_ROUTE_ADMISSION")
            i3_ledger,_=i3_read(root,LEDGER)
        else:i2_candidate=i2_admission(_release,owner["pin"],owner["run_id"],Path(__file__).resolve().parents[1])
        if _release.get("ecm_comparison") is not None:
            ecm_pair_arm=arm_for_run(_release,os.environ["SMARTDISH_E_DIAGNOSTIC_RUN_ID"])
    detailed_ecm=True if i2_candidate is not None or i3_route is not None else (ecm_pair_arm["detailed_ecm"] if ecm_pair_arm is not None else not ecm_screen)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    evidence={"scope":"ACTUAL_NAV2_COMPUTE_PATH_ONLY_NO_MOTION","mode":a.mode,
              "source_sha":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
              "run_id":os.environ["GITHUB_RUN_ID"] if owner is None else owner["run_id"],"navigate_to_pose_goals_sent":0,
              "velocity_commands_published":0,"first_error":None,"motion_authorized":False,"paths":[]}
    if product_session is not None:
        evidence["scope"]=product_scope
        evidence["private_model_loaded"]=False;evidence["synthetic_model_loaded"]=False
    proc=node=None;log=None;qw08=None;mvp=None;initialized=False;clock=deque(maxlen=4096);manager_clients={};scan_receiver=None;tf_ingress=None;stop_odom_ingress=None
    import rclpy
    from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy,qos_profile_sensor_data
    from rclpy.parameter import Parameter
    from rclpy.parameter_client import AsyncParameterClient
    from rclpy.action import ActionClient
    from rclpy.time import Time
    from tf2_ros import Buffer,TransformListener
    from geometry_msgs.msg import PolygonStamped,PoseStamped,PoseWithCovarianceStamped,Twist
    from nav_msgs.msg import Odometry,OccupancyGrid
    from nav2_msgs.action import ComputePathToPose
    from nav2_msgs.srv import GetCostmap
    from sensor_msgs.msg import LaserScan
    from rosgraph_msgs.msg import Clock
    from lifecycle_msgs.srv import GetState
    from lifecycle_msgs.msg import State
    from PIL import Image
    try:
        scene,g,audit=prepare(out/"static",a.robot_source,a.bridge_source,a.world_source,a.map,a.poses,
                              "a04-"+evidence["run_id"]+"-"+a.mode)
        phys=PhysicalOperations()
        static=out/"static"
        robot,bridge=phys.prepare(static,static/"overlay/robot.sdf",yaml.safe_load((static/"overlay/bridge.yaml").read_text()))
        # Current Owner contract: preserve every original product sensor.
        # Historical FRONT_OFF archives remain immutable. Trigger activation is
        # a separate R08 qualification, not silently enabled in this baseline.
        if product_session is not None:
            from smartdish_qw02_camera_policy import verify_product_sensor_baseline
            evidence["front_camera_policy"]=verify_product_sensor_baseline(robot)
        from smartdish_qw08_runtime import mode as qw08_mode,overlay as qw08_overlay
        camera_mode=qw08_mode(os.environ,owner,ai_off)
        if camera_mode is not None:
            require(product_session is not None,"QW08_PRODUCT_REQUIRED")
            evidence["qw08_camera"]=qw08_overlay(robot,bridge,camera_mode)
        if mvp_light:
            from smartdish_mvp_g01_runtime import apply_overlay
            evidence["mvp_camera_policy"]=apply_overlay(robot,bridge)
            evidence["product_acceptance"]=False
        sources=None
        if a.motion:
            from smartdish_a04_motion import instrument,moving_params,localization_map
            require(a.mode=="candidate","MOTION_REQUIRES_CANDIDATE")
            sources=instrument(static/"world.sdf",robot,bridge,scene,a.observer_plugin,pose_transport_diagnostics=product_session is not None,detailed_ecm=detailed_ecm)
            if owner_diag:
                from smartdish_mvp_owner_ecm_diag import BASE,OPT_FLAGS
                evidence["mvp_owner_execution_profile"]=os.environ.get("SMARTDISH_E_SENTINELX_OFF_PROFILE",BASE)
                evidence["mvp_owner_optimization_flags"]={k:os.environ.get(k) for k in OPT_FLAGS}
            if ecm_screen:evidence["mvp_ecm_screen"]=dict(scope=OWNER_DIAG_SCOPE if owner_diag else "ISOLATED_OFF_HEADLESS_DIAGNOSTIC_NOT_ACCEPTANCE",detailed_ecm=detailed_ecm,pose_transport=True,live_guards_unchanged=True,strict_b="NOT_RUN",product_acceptance=False,owner_acceptance="HOLD",compact_qa=compact_qa)
            if ecm_pair_arm is not None:evidence["mvp_ecm_comparison"]=ecm_pair_arm
            if i2_candidate is not None:evidence["mvp_i2_admission"]=i2_candidate
            if i3_candidate is not None:evidence["mvp_i3_stationary_admission"]=i3_candidate
            if formal:
                from smartdish_mvp_off_acceptance_profile import OPTIONS
                evidence["mvp_off_acceptance_profile"]=FORMAL_PROFILE
                evidence["mvp_owner_execution_profile"]=FORMAL_PROFILE
                evidence["mvp_owner_optimization_flags"]={k:os.environ.get(k) for k in OPTIONS}
            if i3_route is not None:evidence["mvp_i3_route_admission"]=i3_route
            evidence["observer_plugin_sha256"]=sha(a.observer_plugin)
        from smartdish_mvp_i3_live_route import apply_p01_odom_writer
        writer=apply_p01_odom_writer(bridge,i3_route)
        if writer is not None:evidence["p01_d06_writer"]=writer
        bridgefile=static/"live_bridge.yaml";bridgefile.write_text(yaml.safe_dump(bridge,sort_keys=False))
        params=static/"live_nav2.yaml";config=overlay(a.params,params)
        if a.motion:
            config=moving_params(config)
            if product_session is not None:
                from smartdish_e_product_nav_recovery import prepare as prepare_recovery
                evidence["nav_recovery_policy"]=prepare_recovery(config,static)
                from smartdish_e_product_localization import tune_sensor_model
                evidence["amcl_sensor_policy"]=tune_sensor_model(config)
                from smartdish_qw_p4_mppi import requested as p4_requested, apply_profile
                from smartdish_qw_p4_native_owner import route_requested
                if route_requested(os.environ):
                    require(p3_route and owner is not None,"P4_NATIVE_ROUTE_SCOPE")
                    from smartdish_qw_to_return_p3_runtime import verify_route_release
                    from smartdish_qw_p4_mppi import normalized_digest,BASELINE_PARAMS
                    release=verify_route_release(os.environ,owner)
                    require(config["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"]==2000 and normalized_digest(config,evidence["nav_recovery_policy"])==BASELINE_PARAMS,"P4_NATIVE_PARAMS")
                    evidence["p4_native_profile"]=dict(factor=release["factor"],mode=release["claim"]["mode"],params=BASELINE_PARAMS,batch=2000)
                elif p4_requested(os.environ):
                    require(p3_route and owner is not None,"P4_ROUTE_SCOPE")
                    from smartdish_qw_to_return_p3_runtime import verify_route_release
                    release=verify_route_release(os.environ,owner)
                    config,evidence["p4_profile"]=apply_profile(config,evidence["nav_recovery_policy"],release)
                elif i3_candidate is not None or i3_route is not None:
                    from smartdish_mvp_promoted_mppi import prepare_promoted
                    config,evidence["mvp_i3_promoted_profile"]=prepare_promoted(config,evidence["nav_recovery_policy"],i3_ledger,owner["pin"],owner["run_id"])
                elif i2_candidate is not None:
                    require(owner_diag and detailed_ecm and not compact_qa,"MVP_I2_RUNTIME_SCOPE")
                    from smartdish_mvp_i2_mppi_profile import apply_runtime
                    config,evidence["mvp_i2_profile"]=apply_runtime(config,evidence["nav_recovery_policy"],i2_candidate)
            params.write_text(yaml.safe_dump(config,sort_keys=False))
        map_path=a.map.resolve() if a.mode=="original" else static/"candidate.yaml"
        cfg,grid=read_map(map_path)
        amcl_map=localization_map(g,static,surface_only=product_session is not None) if a.motion else map_path
        loc_cfg,loc_grid=read_map(amcl_map)
        evidence["localization_map_sha256"]=sha(amcl_map.parent/loc_cfg["image"])
        evidence["separate_localization_map"]=bool(a.motion)
        if i3_route is not None and i3_route.get("i5_server_probe") is not None:
            from smartdish_mvp_i5_full_owner_probe import apply_collision_candidate
            collision=apply_collision_candidate(static/"world.sdf",i3_route,scene)
            if collision is not None:evidence["i5_collision_candidate"]=collision
        evidence.update(world_sha256=sha(static/"world.sdf"),robot_sha256=sha(robot),bridge_sha256=sha(bridgefile),
                        map_sha256=sha(map_path.parent/cfg["image"]),params_sha256=sha(params),
                        map_static_screen=audit["original" if a.mode=="original" else "candidate"])
        log=(out/"launch.log").open("w")
        from smartdish_e_rtf07_passive_rviz import requested,admit,frame_rate
        passive=requested(os.environ)
        if passive:admit(owner,product=product_session is not None,ai_off=ai_off)
        evidence["passive_rviz_requested"]=passive
        fps=frame_rate(os.environ)
        if fps==10:evidence["qw02_rviz_fps"]=fps
        i5_probe=i3_route is not None and i3_route.get("i5_server_probe") is not None
        launch_file,launch_manifest=prepare_launch_overlay(static/"launch_overlay",map_path if a.motion else None,explicit_nav_start=product_session is not None,passive_rviz=passive,rviz_fps=fps,explicit_localization_start=p3_route or i5_probe,nav_composition=bool(i3_route and i3_route.get("p03_nav_composition") is True))
        evidence["launch_overlay"]=launch_manifest
        cmd=["ros2","launch",str(launch_file),"gui:=false" if owner is None else "gui:=true",
             "robot_sdf:="+str(robot),"world_file:="+str(static/"world.sdf"),"bridge_config:="+str(bridgefile),
             "map:="+str(amcl_map),"params_file:="+str(params),"s6_stagger_nav_start:=true"]
        if product_session is not None:
            from smartdish_e_product_launch_shutdown import POLICY
            cmd.insert(2,"--noninteractive")
            evidence["launch_shutdown_policy"]=POLICY
        if i3_route and i3_route.get("p04_launch_partition") is True:
            require(not i3_route.get("p03_nav_composition") and i3_route.get("p02_solver_affinity")==[12,13],"P04_LAUNCH_SCOPE")
            cmd=["/usr/bin/taskset","-c","0-11,14-15"]+cmd
        evidence["launch_argv"]=cmd
        if product_session is not None:
            from smartdish_e_perf_runtime_binding import attach
            attach(evidence,"DEV" if ecm_screen else os.environ.get("SMARTDISH_E_PERF_PROFILE"),ai_off)
        launch_env=None
        if i3_route is not None and i3_route.get("i5_server_probe") is not None:
            from smartdish_mvp_i5_full_owner_probe import prepare_launch
            launch_env,probe_receipt=prepare_launch(out,i3_route,os.environ)
            evidence["i5_server_probe"]=probe_receipt
        proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=launch_env)
        rclpy.init(domain_id=int(os.environ["ROS_DOMAIN_ID"]));initialized=True
        node=rclpy.create_node("smartdish_navigation_adapter" if product_session is not None else "smartdish_a04_no_goal",parameter_overrides=[Parameter("use_sim_time",value=True)])
        if mvp_light:
            phys.attach(node,clock,isolated_odom=True,odom_diagnostics=bool(i3_route and (i3_route.get("i5_server_probe",{}).get("collision_detector")=="bullet" or i3_route.get("dds_stop_reliable") is True)),odom_reliable=bool(i3_route and i3_route.get("dds_stop_reliable") is True),odom_history_depth=i3_route.get("stop_odom_history_depth") if i3_route else None)
            stop_odom_ingress=phys.odom_ingress
            evidence["mvp_stop_odom_ingress_requested"]=True
        else:phys.attach(node,clock)
        if camera_mode is not None:
            from smartdish_qw08_runtime import Phase
            qw08=Phase(camera_mode,out,evidence["source_sha"],evidence["run_id"],node)
        if mvp_light:
            from smartdish_mvp_g01_runtime import MVPPhase
            mvp=MVPPhase(out,evidence["source_sha"],evidence["run_id"],node,ai_off)
        if a.motion:manager_clients=make_manager_clients(node,("lifecycle_manager_navigation","lifecycle_manager_localization","a04_clearance_lifecycle"))
        qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE)
        latched=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        state={"scan":0,"odom":0,"amcl":None,"footprints":{},"map":None,"odom_first":None,"odom_max":0.,"cmd_nonzero":0,"times":{}}
        if formal or (owner_diag and evidence.get("mvp_owner_execution_profile")=="MVP_LIGHT_INTEGRATED"):
            from smartdish_mvp_odom_consumption import OdomConsumption
            state["_odom_consumer"]=OdomConsumption(state)
            phys.odom_consumer=state["_odom_consumer"].apply
        from smartdish_e_perf_scan_ingress import enabled,admit,ScanReceiver
        if enabled():
            admit(product=product_session is not None,owner=owner)
            scan_receiver=ScanReceiver(evidence["source_sha"],evidence["run_id"],out,owner=owner is not None)
            state["_scan_sync"]=lambda:scan_receiver.sync(state)
        def clk(m):
            ns=stamp(m.clock)
            if clock and ns<clock[-1]:raise RuntimeError("CLOCK_REVERSED")
            if not clock or ns>clock[-1]:clock.append(ns)
        def odom(m):
            xy=(m.pose.pose.position.x,m.pose.pose.position.y)
            if state["odom_first"] is None:state["odom_first"]=xy
            state["odom_max"]=max(state["odom_max"],math.dist(xy,state["odom_first"]))
            state["odom"]+=1;state["times"]["odom"]=time.monotonic();state["odom_msg"]=m
        def scan(m):
            if len(m.ranges)>10 and any(math.isfinite(x) for x in m.ranges):
                state["scan"]+=1;state["times"]["scan"]=time.monotonic();state["scan_msg"]=m
        def amcl(m):state.update(amcl=m);state["times"]["amcl"]=time.monotonic()
        def footprint(m,n):state["footprints"][n]=m;state["times"][n]=time.monotonic()
        def cmdvel(m):
            if max(abs(m.linear.x),abs(m.linear.y),abs(m.angular.z))>1e-5:state["cmd_nonzero"]+=1
        subs=[node.create_subscription(Clock,"/clock",clk,qos),
              node.create_subscription(PoseWithCovarianceStamped,"/amcl_pose",amcl,qos),
              node.create_subscription(OccupancyGrid,"/map",lambda m:state.update(map=m),latched),
              node.create_subscription(Twist,"/cmd_vel",cmdvel,qos)]
        if "_odom_consumer" not in state:subs.append(node.create_subscription(Odometry,"/odom",odom,qos_profile_sensor_data))
        if scan_receiver is None:subs.append(node.create_subscription(LaserScan,"/scan",scan,qos_profile_sensor_data))
        if a.motion:
            subs.append(node.create_subscription(OccupancyGrid,"/a04/clearance_map",lambda m:state.update(clearance_map=m),latched))
        for n in ("global_costmap","local_costmap"):
            subs.append(node.create_subscription(PolygonStamped,"/"+n+"/published_footprint",lambda m,n=n:footprint(m,n),qos_profile_sensor_data))
        buffer=Buffer()
        from smartdish_e_rtf06_product_ingress import requested,admit,check
        if requested(os.environ):
            admit(os.environ,evidence["source_sha"],evidence["run_id"],owner=owner,product=product_session is not None,ai_off=ai_off)
            from smartdish_e_rtf80_tf_ingress import IsolatedTFIngress
            tf_ingress=IsolatedTFIngress(buffer)
            state["_tf_check"]=lambda:check(tf_ingress)
            evidence["tf_ingress_requested"]=True
        elif mvp_light:
            # MVP_LIGHT is already admitted only for the isolated native CI product.
            # Keep the original Buffer, exact timestamps, listener QoS and fail-closed checks.
            from smartdish_e_rtf80_tf_ingress import IsolatedTFIngress
            tf_ingress=IsolatedTFIngress(buffer)
            state["_tf_check"]=lambda:check(tf_ingress)
            if formal:evidence["tf_ingress_requested"]=True
            else:evidence["mvp_tf_ingress_requested"]=True
        else:listener=TransformListener(buffer,node,spin_thread=False)
        action=ActionClient(node,ComputePathToPose,"/compute_path_to_pose")
        def spin():
            require(proc.poll() is None,"LAUNCH_EARLY_EXIT")
            if stop_odom_ingress is not None:phys.sync_odom()
            rclpy.spin_once(node,timeout_sec=.10)
            if stop_odom_ingress is not None:phys.sync_odom()
            if scan_receiver is not None:scan_receiver.sync(state)
            if tf_ingress is not None:check(tf_ingress)
            require(not phys.callback_error,"PHYS_CALLBACK:"+str(phys.callback_error))
            if not evidence.get("motion_authorized"):require(state["odom_max"]<=.03 and state["cmd_nonzero"]==0,"NO_GOAL_MOTION_DETECTED")
        def wait(check,seconds,label):
            until=time.monotonic()+seconds
            while time.monotonic()<until:
                spin()
                if check():return
            raise RuntimeError("TIMEOUT_"+label)
        def future(f,seconds,label):
            wait(f.done,seconds,label);return f.result()
        def tf_ready():
            if tf_ingress is not None:check(tf_ingress)
            return all(buffer.can_transform("map",n,Time()) for n in ("odom","base_footprint","base_link"))
        def camera_ready():
            if mvp is not None:return mvp.ready(phys)
            return qw08.ready(phys) if qw08 is not None else phys.cache.select(0,time.monotonic()) is not None
        def ready():
            return (len(clock)>=3 and state["scan"]>=3 and state["odom"]>=3 and state["amcl"] is not None and
                    state["map"] is not None and (not a.motion or state.get("clearance_map") is not None) and len(state["footprints"])==2 and tf_ready() and
                    phys.fresh_pose(ROBOT) and phys.stop.verified(time.monotonic()) and
                    camera_ready() and action.server_is_ready())
        if product_session is not None:
            # Keep the original 200 s aggregate startup budget. Start the
            # navigation manager only after the base/localization and graph are
            # observable; do not issue individual lifecycle transitions.
            from nav2_msgs.srv import ManageLifecycleNodes
            from std_srvs.srv import Trigger,Empty
            from smartdish_e_product_startup_amcl import StartupAmclUpdate
            from smartdish_a04_launch_overlay import NAV_MANAGED_NODES
            from smartdish_e_product_manager_gate import explicit_navigation_start
            nav_manage,nav_active=manager_clients["lifecycle_manager_navigation"]
            deadline=time.monotonic()+200.
            if p3_route or i5_probe:
                from smartdish_e_product_manager_gate import explicit_localization_start
                lm,la=manager_clients["lifecycle_manager_localization"]
                local_services={"/"+n+"/"+verb for n in ("map_server","amcl") for verb in ("change_state","get_state")}
                loc_control=dict(source_sha=evidence["source_sha"],run_id=evidence["run_id"],activation_scope="I5_FULL_OWNER_PROBE" if i5_probe else "P3")
                evidence["localization_startup_control"]=loc_control
                def local_discovery():
                    names={n for n,_ in node.get_service_names_and_types()}
                    flags={n:n in names for n in sorted(local_services)}
                    flags.update(local_manage=lm.service_is_ready(),local_active=la.service_is_ready(),clock=len(clock)>=3,scan=state["scan"]>=3,odom=state["odom"]>=3,pose=bool(phys.fresh_pose(ROBOT)),stop=phys.stop.verified(time.monotonic()))
                    return flags
                def local_start(seconds):
                    req=ManageLifecycleNodes.Request();req.command=ManageLifecycleNodes.Request.STARTUP
                    return manager_response(node,proc,rclpy,lm,req,seconds,spin=spin)
                explicit_localization_start(local_discovery,lambda seconds:manager_response(node,proc,rclpy,la,Trigger.Request(),seconds,spin=spin),local_start,spin,loc_control,deadline=deadline)
            required_services={"/"+n+"/"+verb for n in NAV_MANAGED_NODES for verb in ("change_state","get_state")}
            amcl_state=node.create_client(GetState,"/amcl/get_state")
            amcl_nomotion=node.create_client(Empty,"/request_nomotion_update")
            amcl_update_receipt={}
            amcl_update=StartupAmclUpdate(amcl_update_receipt)
            def base_flags():
                return dict(clock=len(clock)>=3,scan=state["scan"]>=3,odom=state["odom"]>=3,
                    amcl=state["amcl"] is not None,map=state["map"] is not None,
                    clearance=state.get("clearance_map") is not None,tf=tf_ready(),
                    pose=bool(phys.fresh_pose(ROBOT)),stop=phys.stop.verified(time.monotonic()),
                    **({"trigger_transport":camera_ready()} if camera_mode=="TRIGGERED" or mvp_light else {"rgb":camera_ready()}))
            def discovery():
                service_names={n for n,_ in node.get_service_names_and_types()}
                flags=base_flags()
                flags.update({n:n in service_names for n in sorted(required_services)})
                flags.update(nav_manage=nav_manage.service_is_ready(),nav_active=nav_active.service_is_ready())
                now=time.monotonic()
                amcl_update.tick(flags,now,deadline,
                    fresh=now-state["times"].get("scan",0)<=.8 and now-state["times"].get("odom",0)<=.3 and not evidence["motion_authorized"] and state["cmd_nonzero"]==0 and phys.stop.verified(now),
                    probe_ready=amcl_state.service_is_ready(),update_ready=amcl_nomotion.service_is_ready(),
                    probe=lambda:amcl_state.call_async(GetState.Request()),update=lambda:amcl_nomotion.call_async(Empty.Request()))
                return flags
            control={"policy":"E_EXPLICIT_NAV_STARTUP_ONCE","managed_nodes":list(NAV_MANAGED_NODES),
                     "source_sha":evidence["source_sha"],"run_id":evidence["run_id"]}
            evidence["navigation_startup_control"]=control
            control["amcl_nomotion_update"]=amcl_update_receipt
            def inactive_probe(seconds):
                return manager_response(node,proc,rclpy,nav_active,Trigger.Request(),seconds,spin=spin)
            def startup_once(seconds):
                req=ManageLifecycleNodes.Request();req.command=ManageLifecycleNodes.Request.STARTUP
                control["command"]=int(req.command)
                return manager_response(node,proc,rclpy,nav_manage,req,seconds,spin=spin)
            explicit_navigation_start(discovery,inactive_probe,startup_once,spin,control,deadline=deadline)
            def reviewed_ready():
                flags=base_flags()
                flags.update(local_footprint="local_costmap" in state["footprints"],
                    global_footprint="global_costmap" in state["footprints"],planner=action.server_is_ready())
                control["post_start_ready"]=flags
                return all(flags.values())
            wait(reviewed_ready,max(0.,deadline-time.monotonic()),"CLOCK_SCAN_ODOM_AMCL_TF_FOOTPRINT_RGB")
        else:
            wait(ready,200,"CLOCK_SCAN_ODOM_AMCL_TF_FOOTPRINT_RGB")
        # A planner action endpoint and published footprint may be available
        # before lifecycle_manager activates CM (observed RED 45955271845).
        names=("collision_monitor","planner_server","controller_server","velocity_smoother","amcl",
               "local_costmap/local_costmap","global_costmap/global_costmap")
        if a.motion:names=names+("a04_clearance_map_server",)
        clients={n:node.create_client(GetState,"/"+n+"/get_state") for n in names}
        evidence["lifecycle_history"]=[]
        if product_session is not None:
            from smartdish_e_product_manager_gate import manager_then_nodes
            evidence["manager_startup"]={}
            evidence["manager_postcheck_states"]={}
            evidence["manager_startup_policy"]="MANAGER_ACTIVE_THEN_SINGLE_NODE_SNAPSHOT"
            def probe_managers():
                verify_manager_ready(node,proc,rclpy,manager_clients,product_guard=spin,result=evidence["manager_startup"])
                require(len(evidence["manager_startup"])==len(manager_clients),"MANAGER_STARTUP_RESPONSE_NOT_READY")
            def probe_node(name):
                client=clients[name]
                require(client.service_is_ready(),"E_MANAGER_POSTCHECK_SERVICE_"+name)
                result=future(client.call_async(GetState.Request()),5,"E_MANAGER_POSTCHECK_"+name)
                label=result.current_state.label
                evidence["manager_postcheck_states"][name]=label
                return label
            # The manager RPCs may leave a discontinuous or stale odom tail even
            # when the robot never moved. Re-prove stop from fresh real callbacks,
            # with the same StopMonitor and bounded existing 3 s stop budget.
            from smartdish_e_product_manager_gate import wait_postcheck_stop,stop_snapshot
            raw=[];previous_witness=phys.odom_witness
            def startup_odom(m,received):
                if previous_witness is not None:previous_witness(m,received)
                v=m.twist.twist.linear;w=m.twist.twist.angular
                vals=[v.x,v.y,v.z,w.x,w.y,w.z]
                raw.append(dict(sim_ns=stamp(m.header.stamp),received_at=received,
                    duplicate=stamp(m.header.stamp)==phys.last_odom_stamp,
                    twist=[x if math.isfinite(x) else repr(x) for x in vals]))
            receipt={"before_managers":stop_snapshot(phys.stop,time.monotonic())}
            evidence["manager_postcheck_stop"]=receipt
            phys.odom_witness=startup_odom
            try:
                all_states=manager_then_nodes(evidence["manager_startup"],probe_managers,probe_node,names,spin)
                evidence["lifecycle_history"].append({"steady_s":time.monotonic(),"states":all_states})
                evidence["lifecycle"]=all_states
                require(wait_postcheck_stop(phys.stop,spin,receipt,raw),"E_MANAGER_POSTCHECK_NOT_STOPPED")
            finally:
                phys.odom_witness=previous_witness
                receipt["odom_trace_count"]=len(raw)
                save(out/"manager_postcheck_odom.json",dict(source_sha=evidence["source_sha"],
                    run_id=evidence["run_id"],receipt=receipt,callbacks=raw))
        else:
            deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                all_states={}
                for name,client in clients.items():
                    if not client.service_is_ready():
                        all_states[name]="SERVICE_NOT_READY";continue
                    result=future(client.call_async(GetState.Request()),5,"LIFECYCLE_"+name)
                    all_states[name]=result.current_state.label
                evidence["lifecycle_history"].append({"steady_s":time.monotonic(),"states":all_states})
                if all(all_states.get(n)=="active" for n in names):break
                spin()
            else:raise RuntimeError("TIMEOUT_ALL_LIFECYCLES_ACTIVE")
            evidence["lifecycle"]=all_states
            if a.motion:
                evidence["manager_startup"]={}
                verify_manager_ready(node,proc,rclpy,manager_clients,product_guard=spin if product_session is not None else None,result=evidence["manager_startup"])
                require(len(evidence["manager_startup"])==len(manager_clients) and all(v.get("status")=="RESPONSE" and v.get("success") is True and v.get("manage_service_ready") for v in evidence["manager_startup"].values()),"MANAGER_STARTUP_RESPONSE_NOT_READY")
        for name in ("global_costmap","local_costmap"):
            client=AsyncParameterClient(node,"/"+name+"/"+name)
            wait(client.services_are_ready,10,"PARAM_"+name)
            ps=future(client.get_parameters(["footprint","footprint_padding"]),8,"PARAM_"+name).values
            fp=json.loads(ps[0].string_value);pad=ps[1].double_value
            require(len(fp)==4 and all(abs(abs(v)-HALF)<1e-6 for pt in fp for v in pt) and abs(pad-PADDING)<1e-6,"LIVE_FOOTPRINT_PARAM")
            m=state["footprints"][name];pts=[(v.x,v.y) for v in m.polygon.points]
            require(len(pts)==4,"LIVE_FOOTPRINT_POINT_COUNT")
            sides=[math.dist(x,y) for x,y in zip(pts,pts[1:]+pts[:1])]
            require(all(abs(v-2*(HALF+PADDING))<.02 for v in sides),"LIVE_PADDED_FOOTPRINT_SIZE")
            evidence.setdefault("footprints",{})[name]={"parameter":fp,"padding":pad,"published_frame":m.header.frame_id,
                "published_stamp_ns":stamp(m.header.stamp),"published_points":pts,"edge_m":sides}
        # Preserve the failing graph before asserting; discovery can lag lifecycle.
        topics=("/clock","/cmd_vel","/cmd_vel_smoothed","/cmd_vel_nav","/smartdish/tray/image_raw")
        evidence["graph_history"]=[]
        deadline=time.monotonic()+20
        stable_since=None
        while time.monotonic()<deadline:
            graph={k:endpoints(node,k) for k in topics}
            evidence["publishers"]=graph
            evidence["subscribers"]={k:[{"name":x.node_name,"namespace":x.node_namespace,"type":x.topic_type}
                for x in node.get_subscriptions_info_by_topic(k)] for k in topics}
            evidence["graph_history"].append({"steady_s":time.monotonic(),"publishers":graph})
            valid=(all(len(graph[k])==1 for k in ("/clock","/cmd_vel","/cmd_vel_smoothed","/smartdish/tray/image_raw"))
                and graph["/cmd_vel"][0]["name"]=="collision_monitor"
                and graph["/cmd_vel_smoothed"][0]["name"]=="velocity_smoother")
            stable_since=(stable_since or time.monotonic()) if valid else None
            if stable_since is not None and time.monotonic()-stable_since>=3.:break
            spin()
            time.sleep(.1)
        else:raise RuntimeError("GRAPH_PUBLISHER_OR_CHAIN:"+json.dumps(graph,sort_keys=True))
        service=GazeboEntityServices(out/"actual_scene",timeout_s=2.)
        models=service.scene()
        require(FIXTURE in models and ROBOT in models and not any(n.startswith("smartdish_product_dish_") for n in models),"INITIAL_ENTITIES")
        evidence["initial_entities"]={"fixture_id":models[FIXTURE],"robot_id":models[ROBOT],"tray_dynamic_count":0}
        wait(ready,10,"FRESH_PREPATH")
        if mvp is not None:
            require(mvp.ready(phys),"MVP_G01_STARTUP_TRANSPORT")
            evidence["mvp_startup"]=dict(scope="TRANSPORT_ONLY_NO_RGB_FRAME",sim_ns=clock[-1],observer_received_frames=len(mvp.observer.frames))
        elif camera_mode=="TRIGGERED":
            require(qw08.ready(phys),"QW08_STARTUP_TRANSPORT")
            evidence["qw08_startup"]=dict(scope="TRANSPORT_ONLY_NO_RGB_FRAME",sim_ns=clock[-1],
                image_publishers=node.count_publishers("/smartdish/tray/image_raw"),trigger_subscribers=qw08.pub.get_subscription_count(),
                observer_received_frames=len(qw08.observer.frames))
        else:
            frame=phys.cache.select(0,time.monotonic())
            (out/"tray.rgb").write_bytes(frame.rgb)
            Image.frombytes("RGB",(640,480),frame.rgb).save(out/"tray.png")
            evidence["rgb"]={"stamp_ns":frame.stamp_ns,"frame_id":frame.frame_id,"rgb_sha256":sha(out/"tray.rgb"),"png_sha256":sha(out/"tray.png")}
        for topic,m,expected in (("/map",state["map"],loc_grid),("/a04/clearance_map" if a.motion else "/map",state.get("clearance_map",state["map"]),grid)):
            require(m.header.frame_id=="map" and (m.info.height,m.info.width)==expected.shape,"LIVE_MAP_SHAPE_"+topic)
            actual=np.array(m.data).reshape(expected.shape);require(np.array_equal(actual,expected),"LIVE_MAP_PIXEL_DRIFT_"+topic)
            pubs=endpoints(node,topic)
            require(len(pubs)==1,"MAP_PUBLISHER_COUNT_"+topic)
            evidence.setdefault("actual_map_topics",{})[topic]={"publishers":pubs,"shape":list(expected.shape),"content_matches":True}
        if a.motion:
            pc=AsyncParameterClient(node,"/global_costmap/global_costmap")
            wait(pc.services_are_ready,10,"GLOBAL_STATIC_MAP_PARAM")
            value=future(pc.get_parameters(["static_layer.map_topic"]),8,"GLOBAL_STATIC_MAP_PARAM").values[0].string_value
            require(value=="/a04/clearance_map","GLOBAL_STATIC_MAP_TOPIC_MISMATCH")
            evidence["live_global_static_map_topic"]=value
            amcl_client=AsyncParameterClient(node,"/amcl")
            wait(amcl_client.services_are_ready,10,"LIVE_AMCL_PARAMS")
            keys=["alpha1","alpha2","alpha3","alpha4","alpha5","update_min_d","update_min_a","sigma_hit","z_hit","z_rand","max_beams","laser_min_range","laser_max_range","min_particles","max_particles","pf_err"]
            values=future(amcl_client.get_parameters(keys),8,"LIVE_AMCL_PARAMS").values
            expected=config["amcl"]["ros__parameters"]
            observed={k:(v.integer_value if type(expected[k]) is int else v.double_value) for k,v in zip(keys,values)}
            require(all(abs(observed[k]-expected[k])<1e-9 for k in keys),"AMCL_RUNTIME_PARAMETER_DRIFT")
            evidence["live_amcl_candidate_params"]=observed
            if product_session is not None:
                sensor=future(amcl_client.get_parameters(["laser_model_type","do_beamskip"]),8,"LIVE_E_AMCL_SENSOR_MODEL").values
                live_sensor={"laser_model_type":sensor[0].string_value,"do_beamskip":sensor[1].bool_value}
                live_sensor.update({k:observed[k] for k in ("sigma_hit","max_beams","z_hit","z_rand","laser_max_range")})
                require(live_sensor==evidence["amcl_sensor_policy"]["expected"],"E_AMCL_SENSOR_RUNTIME_DRIFT")
                evidence["live_amcl_sensor_model"]=live_sensor
                expected_recovery=evidence["nav_recovery_policy"]
                controller=AsyncParameterClient(node,"/controller_server")
                wait(controller.services_are_ready,10,"LIVE_E_CONTROLLER_PARAMS")
                keys=list(expected_recovery["expected_controller_params"])
                values=future(controller.get_parameters(keys),8,"LIVE_E_CONTROLLER_PARAMS").values
                live={k:v.double_value for k,v in zip(keys,values)}
                require(live==expected_recovery["expected_controller_params"],"E_CONTROLLER_PARAM_DRIFT")
                if "p4_profile" in evidence:
                    from smartdish_qw_p4_mppi import live_batch_receipt
                    values=future(controller.get_parameters(["FollowPath.batch_size"]),8,"P4_LIVE_MPPI_BATCH").values
                    require(len(values)==1 and values[0].type==2,"P4_LIVE_MPPI_TYPE")
                    evidence["p4_live_batch"]=live_batch_receipt(evidence["p4_profile"],values[0].integer_value)
                if "mvp_i3_promoted_profile" in evidence:
                    from smartdish_mvp_promoted_mppi import review_promoted
                    values=future(controller.get_parameters(["FollowPath.batch_size"]),8,"MVP_I3_LIVE_MPPI_BATCH").values
                    require(len(values)==1 and values[0].type==2,"MVP_I3_LIVE_MPPI_TYPE")
                    evidence["mvp_i3_live_batch"]=review_promoted(config,expected_recovery,i3_ledger,evidence["mvp_i3_promoted_profile"],owner["pin"],owner["run_id"],values[0].integer_value)
                if "mvp_i2_profile" in evidence:
                    from smartdish_mvp_i2_mppi_profile import review_runtime
                    values=future(controller.get_parameters(["FollowPath.batch_size"]),8,"MVP_I2_LIVE_MPPI_BATCH").values
                    require(len(values)==1 and values[0].type==2,"MVP_I2_LIVE_MPPI_TYPE")
                    evidence["mvp_i2_live_batch"]=review_runtime(config,expected_recovery,evidence["mvp_i2_profile"],i2_candidate,values[0].integer_value)
                if "p4_native_profile" in evidence:
                    values=future(controller.get_parameters(["FollowPath.batch_size"]),8,"P4_NATIVE_LIVE_BATCH").values
                    require(len(values)==1 and values[0].type==2 and values[0].integer_value==2000,"P4_NATIVE_BATCH")
                    evidence["p4_native_live_batch"]=2000
                bt=AsyncParameterClient(node,"/bt_navigator")
                wait(bt.services_are_ready,10,"LIVE_E_BT_PARAM")
                path=future(bt.get_parameters(["default_nav_to_pose_bt_xml"]),8,"LIVE_E_BT_PARAM").values[0].string_value
                require(path==expected_recovery["generated_path"] and sha(path)==expected_recovery["generated_sha256"],"E_BT_RUNTIME_DRIFT")
                evidence["live_nav_recovery_policy"]=dict(controller=live,bt_path=path,bt_sha256=sha(path))
        tf={}
        for name in ("odom","base_footprint","base_link"):
            if tf_ingress is not None:check(tf_ingress)
            t=buffer.lookup_transform("map",name,Time())
            p=t.transform.translation;q=t.transform.rotation
            tf[name]={"xy_yaw":[p.x,p.y,yaw(q)],"stamp_ns":stamp(t.header.stamp),"z":p.z}
        evidence["tf_map"]=tf
        gt=phys.fresh_pose(ROBOT);require(gt is not None,"LIVE_GT_STALE")
        q=gt["q"];gtyaw=math.atan2(2*(q[3]*q[2]+q[0]*q[1]),1-2*(q[1]**2+q[2]**2))
        live=transform_map_to_world([*gt["xyz"][:2],gtyaw],tf["base_footprint"]["xy_yaw"])
        evidence["registration"]={"nominal":NOMINAL,"actual_map_to_world":live,"actual_robot_world":gt,
            "translation_difference_m":math.dist(live[:2],NOMINAL[:2]),"yaw_difference_rad":abs(live[2]),
            "single_station_only":True}
        # ComputePathToPose explicit start for each leg; no robot teleportation.
        # Subsequent starts are hypothetical poses, not observed arrivals.
        target=yaml.safe_load(a.poses.read_text())["poses"]
        def msg(p):
            v=PoseStamped();v.header.frame_id="map";v.header.stamp=node.get_clock().now().to_msg()
            v.pose.position.x=p["x"];v.pose.position.y=p["y"]
            v.pose.orientation.z=math.sin(p["yaw"]/2);v.pose.orientation.w=math.cos(p["yaw"]/2)
            return v
        for u,v in zip(TARGETS,(*TARGETS[1:],TARGETS[0])):
            row={"from":u,"to":v,"start_kind":"EXPLICIT_CONFIGURED_POSE","status":"NOT_RUN"}
            evidence["paths"].append(row)
            save(out/"evidence.progress.json",evidence)
            req=ComputePathToPose.Goal();req.start=msg(target[u]);req.goal=msg(target[v]);req.use_start=True
            req.planner_id=config["planner_server"]["ros__parameters"]["planner_plugins"][0]
            handle=future(action.send_goal_async(req),10,"PLAN_ACCEPT_"+u)
            require(handle.accepted,"PLAN_REJECTED_"+u)
            row["planning_uuid"]=bytes(handle.goal_id.uuid).hex()
            result=future(handle.get_result_async(),25,"PLAN_RESULT_"+u)
            row["status"]=int(result.status);row["error_code"]=int(result.result.error_code)
            if result.status!=4:continue
            path=result.result.path
            require(path.header.frame_id=="map","PLAN_FRAME")
            pts=[[p.pose.position.x,p.pose.position.y,yaw(p.pose.orientation)] for p in path.poses]
            row["path_file"]="path_"+u+"_"+v+".json";save(out/row["path_file"],pts)
            if len(pts)<2:continue
            dense=points_dense(pts)
            row["path_length_m"]=float(np.sum(np.linalg.norm(np.diff(np.array(pts)[:,:2],axis=0),axis=1)))
            row["start_error_m"]=math.dist(pts[0][:2],[target[u]["x"],target[u]["y"]])
            row["end_error_m"]=math.dist(pts[-1][:2],[target[v]["x"],target[v]["y"]])
            row["map_all_yaw_clearance_m"]=map_disk_clearance(cfg,grid,dense)
            row["physical_swept_bound"]=physical_disk_clearance(g,dense,live)
            row["max_nominal_registration_difference_m"]=float(max(math.dist(world_xy(live,*p),world_xy(NOMINAL,*p)) for p in dense))
            gc=node.create_client(GetCostmap,"/global_costmap/get_costmap")
            wait(gc.service_is_ready,8,"LIVE_GLOBAL_COSTMAP")
            raw=future(gc.call_async(GetCostmap.Request()),10,"LIVE_GLOBAL_COSTMAP").map
            meta=raw.metadata
            cgrid=np.array(raw.data).reshape((meta.size_y,meta.size_x))
            cc={"resolution":meta.resolution,"origin":[meta.origin.position.x,meta.origin.position.y,0]}
            # Lethal/unknown cells forbidden; inflation values are not physical obstacles.
            row["live_costmap_all_yaw_clearance_m"]=map_disk_clearance(cc,np.where(cgrid>=254,100,0),dense)
            np.save(out/("global_costmap_"+u+".npy"),cgrid)
            row["live_costmap_geometry"]=cc
            save(out/"evidence.progress.json",evidence)
        # E final no-goal boundary: independent fresh raw proof after synchronous path work.
        if product_session is not None:
            from smartdish_e_product_final_stop import capture_final_stop
            receipt={};raw=[];final_ok=False
            evidence["final_post_plan_stop"]=receipt
            try:
                final_ok=capture_final_stop(phys,spin,receipt,raw,now=time.monotonic)
            finally:
                evidence["stationary"]={"odom_count":state["odom"],"scan_count":state["scan"],
                    "max_displacement_m":state["odom_max"],"cmd_nonzero_count":state["cmd_nonzero"],"stop_verified":final_ok}
                save(out/"final_post_plan_odom.json",dict(source_sha=evidence["source_sha"],run_id=evidence["run_id"],
                    receipt=receipt,callbacks=raw))
        else:
            evidence["stationary"]={"odom_count":state["odom"],"scan_count":state["scan"],"max_displacement_m":state["odom_max"],
                "cmd_nonzero_count":state["cmd_nonzero"],"stop_verified":phys.stop.verified(time.monotonic())}
        require(evidence["stationary"]["stop_verified"],"FINAL_STOP_NOT_PROVEN")
        evidence["verdict"]="ACTUAL_NO_GOAL_DIAGNOSTIC_COMPLETE"
        evidence["clearance_gate"]="HOLD" # product approval remains E-owned
        if a.motion:
            if product_session is None:
                from smartdish_a04_motion import run_missions
                run_missions(node,out,phys,g,sources,buffer,state,clock,evidence,scene,static,target,spin,wait,a.mission)
                evidence["scope"]="ACTUAL_CI_MOTION_ONLY_NOT_PRODUCT_INTEGRATION"
                evidence["verdict"]="ACTUAL_A_MOTION_DIAGNOSTIC_COMPLETE"
            else:
                if qw08 is not None:state["_qw08_phase"]=qw08
                if mvp is not None:state["_mvp_phase"]=mvp
                product_session(node,out,phys,g,sources,buffer,state,clock,evidence,scene,static,target,spin,wait)
                evidence["scope"]=product_scope
                evidence["verdict"]="ACTUAL_E_MISSION_COMPLETE_PENDING_SHUTDOWN"
    except BaseException as exc:
        evidence["first_error"]=repr(exc);evidence["verdict"]="FAIL"
        if product_session is not None:
            from smartdish_e_product_pose_diagnostics import first_fault
            first_fault(out,str(exc),dict(source_sha=evidence["source_sha"],run_id=evidence["run_id"],scope=evidence["scope"]))
        raise
    finally:
        if "state" in locals():
            evidence["observed_at_exit"]={"scan_count":state["scan"],"odom_count":state["odom"],
                "amcl_received":state["amcl"] is not None,"map_received":state["map"] is not None,
                "footprint_topics":list(state["footprints"]),"clock_samples":len(clock),
                "odom_max_displacement_m":state["odom_max"],"nonzero_cmd_count":state["cmd_nonzero"],
                "physics_callback_error":phys.callback_error}
        save(out/"evidence.progress.json",evidence)
        if proc:
            if a.motion and node and (not evidence.get("navigate_to_pose_goals_sent") or
                    evidence.get("moving",{}).get("cancel_drained") is True or
                    evidence.get("moving",{}).get("nav_quiescent") is True):
                try:
                    evidence["lifecycle_shutdown_detail"]={}
                    evidence["lifecycle_shutdown"]=shutdown_managers(node,proc,rclpy,manager_clients,evidence["lifecycle_shutdown_detail"])
                except Exception as exc:evidence["lifecycle_shutdown"]={"error":repr(exc)}
            # Keep subscriptions alive until Gazebo is quiescent and launch exits.
            try:
                if product_session is not None:
                    from smartdish_e_product_shutdown_recovery import verified_pause
                    evidence["quiescence"]=verified_pause(lambda:quiesce_world(proc,node,rclpy,clock),lambda:proc.poll() is None)
                else:evidence["quiescence"]=quiesce_world(proc,node,rclpy,clock)
            except Exception as exc:evidence["quiescence"]={"error":repr(exc)}
            if product_session is not None:
                from smartdish_e_product_launch_shutdown import stop_launch,audit_children
                receipt={};evidence["launch_writer_shutdown"]=receipt
                try:
                    evidence["cleanup"]=stop_launch(proc,(out/"launch.log").read_text(errors="replace"),receipt)
                finally:
                    save(out/"launch_writer_shutdown.json",receipt)
                evidence["launch_child_review"]=audit_children((out/"launch.log").read_text(errors="replace"))
                save(out/"launch_child_review.json",evidence["launch_child_review"])
                if not receipt["all_writers_exited"]:
                    evidence["first_error"]=evidence["first_error"] or "E_LAUNCH_WRITERS_NOT_QUIESCENT"
                    evidence["verdict"]="FAIL"
            else:
                evidence["cleanup"]=stop(proc)
            save(out/"evidence.progress.json",evidence)
            if evidence["cleanup"]["forced"] or evidence["cleanup"]["exit"]!=0:
                evidence["first_error"]=evidence["first_error"] or "LAUNCH_CLEANUP_FAILED";evidence["verdict"]="FAIL"
        if scan_receiver is not None:
            try:
                sr=scan_receiver.close();evidence["scan_ingress"]=sr
                if not sr["thread_joined"] or sr["error"]:
                    evidence["first_error"]=evidence["first_error"] or "PERF_SCAN_INGRESS_SHUTDOWN";evidence["verdict"]="FAIL"
            except Exception as exc:
                evidence["first_error"]=evidence["first_error"] or repr(exc);evidence["verdict"]="FAIL"
        if tf_ingress is not None:
            try:
                from smartdish_e_rtf06_product_ingress import seal
                tr=seal(tf_ingress,evidence["source_sha"],evidence["run_id"],owner=owner is not None)
                if evidence.get("mvp_tf_ingress_requested"):
                    tr["scope"]="OWNER_MVP_LIGHT_TF_INGRESS_NOT_ACCEPTANCE" if owner_diag else "CI_MVP_LIGHT_TF_INGRESS_NOT_ACCEPTANCE"
                evidence["tf_ingress"]=tr;save(out/"tf_ingress_receipt.json",tr)
                require(tr["thread_joined"] and tr["error"] is None and tr["health_fault"] is None,"RTF06_INGRESS_SHUTDOWN")
            except Exception as exc:
                evidence["first_error"]=evidence["first_error"] or repr(exc);evidence["verdict"]="FAIL"
        if qw08 is not None:
            try:
                evidence["qw08_observer"]=qw08.close()
                require(evidence["qw08_observer"]["reported_lost"]==0 and evidence["qw08_observer"]["error"] is None,"QW08_OBSERVER_LOSS")
            except Exception as exc:
                evidence["first_error"]=evidence["first_error"] or repr(exc);evidence["verdict"]="FAIL"
        if mvp is not None:
            try:evidence["mvp_camera_observer"]=mvp.close()
            except Exception as exc:
                evidence["first_error"]=evidence["first_error"] or repr(exc);evidence["verdict"]="FAIL"
        if stop_odom_ingress is not None:
            try:
                sr=stop_odom_ingress.close();evidence["mvp_stop_odom_ingress"]=sr
                if "_odom_consumer" in state:
                    evidence["mvp_odom_consumption"]=state["_odom_consumer"].summary()
                    save(out/"mvp_odom_consumption_receipt.json",evidence["mvp_odom_consumption"])
                save(out/"mvp_stop_odom_ingress_receipt.json",sr)
                require(sr["thread_joined"] and sr["error"] is None and sr["reported_lost"]==0,"MVP_STOP_ODOM_SHUTDOWN")
            except Exception as exc:
                evidence["first_error"]=evidence["first_error"] or repr(exc);evidence["verdict"]="FAIL"
        if node:node.destroy_node()
        if initialized and rclpy.ok():rclpy.shutdown()
        if log:log.close()
        if p3_no_goal or p3_route:
            # No product verdict or synthetic moving ECM result. Preserve all
            # original shutdown errors; independently review the raw archive.
            evidence["product_acceptance"]=False;evidence["goal_pass"]=False
            evidence["owner_acceptance"]="HOLD"
            if evidence["verdict"]=="ACTUAL_E_MISSION_COMPLETE_PENDING_SHUTDOWN":
                try:
                    if p3_route:
                        require(evidence["navigate_to_pose_goals_sent"]==3 and evidence["motion_authorized"] is True and
                                evidence["moving"]["route_complete"] is True and evidence["moving"]["nav_quiescent"] is True,
                                "P3_ROUTE_FINAL")
                    else:
                        require(evidence["navigate_to_pose_goals_sent"]==0 and evidence["motion_authorized"] is False and evidence["moving"]["nav_quiescent"] is True,"P3_NO_GOAL_FINAL")
                    require(len(evidence.get("lifecycle_shutdown",{}))==3 and all(v=="ACK" for v in evidence["lifecycle_shutdown"].values()),"P3_LIFECYCLE_SHUTDOWN")
                    from smartdish_mvp_gazebo_teardown import gate as mvp_teardown_gate
                    require(evidence.get("quiescence",{}).get("paused") and evidence["quiescence"].get("clock_quiescent") and mvp_teardown_gate(evidence,i3_candidate is not None),"P3_SHUTDOWN_RED")
                    from smartdish_qw02_shutdown_discriminator import audit as audit_ecm
                    evidence["p3_ecm_audit"]=audit_ecm(out/"ecm_ticks.tsv")
                    require(evidence["p3_ecm_audit"]["bad"]==0 and evidence["p3_ecm_audit"]["gaps"]==0,"P3_ECM_SHUTDOWN_RED")
                    evidence["verdict"]=product_verdict
                except Exception as exc:
                    evidence["first_error"]=evidence["first_error"] or repr(exc);evidence["verdict"]="FAIL"
        elif ecm_screen and "moving" in evidence:
            # Explicit isolated diagnostic only; never fabricate exact-step or B QA.
            evidence["moving"]["ecm_review"]={"pass":False,"scope":"ECM_DETAIL_ON_DIAGNOSTIC_NOT_RUN" if detailed_ecm else "ECM_DETAIL_OFF_DIAGNOSTIC_NOT_RUN","completed_leg_count":sum(x.get("status")=="SUCCEEDED" for x in evidence["moving"]["legs"])}
            save(out/"ecm_review.json",evidence["moving"]["ecm_review"])
            if evidence["verdict"]=="ACTUAL_E_MISSION_COMPLETE_PENDING_SHUTDOWN":
                try:
                    from smartdish_a04_ecm import dynamics
                    from smartdish_e_product_pose_diagnostics import transport_summary
                    from smartdish_mvp_ecm_ab import detail_files_ok
                    detail_files_ok(detailed_ecm,(out/"ecm_ticks.tsv").is_file(),(out/"ecm_pairs.tsv").is_file())
                    require(evidence["navigate_to_pose_goals_sent"]==3 and evidence["moving"]["nav_quiescent"] is True and all(x["status"]=="SUCCEEDED" for x in evidence["moving"]["legs"]) and len(evidence["moving"]["legs"])==3,"MVP_ECM_SCREEN_ROUTE")
                    require(len(evidence.get("lifecycle_shutdown",{}))==3 and all(v=="ACK" for v in evidence["lifecycle_shutdown"].values()),"LIFECYCLE_SHUTDOWN_NOT_ACKED")
                    launchlog=(out/"launch.log").read_text()
                    from smartdish_mvp_gazebo_teardown import gate as mvp_teardown_gate
                    require("SIGKILL" not in launchlog and "exit code -9" not in launchlog and mvp_teardown_gate(evidence,owner_diag),"E_LAUNCH_CHILD_EXIT_UNPROVEN")
                    require(evidence.get("quiescence",{}).get("paused") and evidence["quiescence"].get("clock_quiescent"),"WORLD_NOT_QUIESCENT")
                    evidence["pose_transport_review"]=transport_summary(out/"ecm_pose_transport.tsv")
                    require(evidence["pose_transport_review"]["robot_rows"]>0 and not evidence["pose_transport_review"]["errors"],"E_TRANSPORT_DIAGNOSTICS_INCOMPLETE")
                    save(out/"motion_dynamics.json",dynamics(out/"motion_pose.jsonl"))
                    evidence["verdict"]=product_verdict;evidence["moving"]["verdict"]=product_verdict
                    if owner_diag:evidence["owner_acceptance"]="HOLD";evidence["goal_pass"]=False
                    evidence["clearance_gate"]="HOLD_REDUCED_ECM_NOT_STRICT_PHYSICAL_QA"
                except Exception as exc:
                    evidence["first_error"]=evidence["first_error"] or repr(exc);evidence["verdict"]="FAIL"
        elif product_session is not None and "moving" in evidence and evidence["verdict"]=="FAIL":
            # RED raw evidence is more valuable than spending the session budget
            # replaying a mission already known to be incomplete. Never claim PASS.
            evidence["moving"]["ecm_review"]={"pass":False,"scope":"RED_RAW_ECM_RETAINED_OFFLINE_REVIEW_REQUIRED",
                "completed_leg_count":sum(x.get("status")=="SUCCEEDED" for x in evidence["moving"]["legs"])}
            save(out/"ecm_review.json",evidence["moving"]["ecm_review"])
        elif a.motion and "moving" in evidence:
            from smartdish_a04_ecm import verify_ticks,dynamics
            from smartdish_a04_motion import contact_category
            try:
                if formal:
                    from smartdish_mvp_off_acceptance_qa import physical_ticks
                    with physical_ticks(out,evidence) as (ticks,tick_review):
                        ecm=verify_ticks(ticks,out/"ecm_pairs.tsv",evidence["moving"]["legs"],g,contact_category,a.mission)
                    evidence["mvp_formal_tick_review"]=tick_review
                else:ecm=verify_ticks(out/"ecm_ticks.tsv",out/"ecm_pairs.tsv",evidence["moving"]["legs"],g,contact_category,a.mission)
                save(out/"ecm_review.json",ecm)
                evidence["moving"]["ecm_review"]=ecm
                save(out/"motion_dynamics.json",dynamics(out/"motion_pose.jsonl"))
                if evidence["verdict"] in ("ACTUAL_A_MOTION_DIAGNOSTIC_COMPLETE","ACTUAL_E_MISSION_COMPLETE_PENDING_SHUTDOWN"):
                    require(ecm["pass"],"ECM_ACTUAL_PHYSICAL_COVERAGE_HOLD")
                    require(all(v=="ACK" for v in evidence.get("lifecycle_shutdown",{}).values()) and
                            len(evidence.get("lifecycle_shutdown",{}))==3,"LIFECYCLE_SHUTDOWN_NOT_ACKED")
                    launchlog=(out/"launch.log").read_text()
                    require("SIGKILL" not in launchlog and "exit code -9" not in launchlog,"FORCED_CHILD_CLEANUP")
                    if product_session is not None:
                        from smartdish_mvp_gazebo_teardown import gate as mvp_teardown_gate
                        require(mvp_teardown_gate(evidence,formal),"E_LAUNCH_CHILD_EXIT_UNPROVEN")
                    require(evidence.get("quiescence",{}).get("paused") and evidence["quiescence"].get("clock_quiescent"),"WORLD_NOT_QUIESCENT")
                    if product_session is not None:
                        from smartdish_e_product_pose_diagnostics import transport_summary
                        evidence["pose_transport_review"]=transport_summary(out/"ecm_pose_transport.tsv")
                        require(evidence["pose_transport_review"]["robot_rows"]>0 and not evidence["pose_transport_review"]["errors"],"E_TRANSPORT_DIAGNOSTICS_INCOMPLETE")
                        evidence["verdict"]="E_QW08_DIAGNOSTIC_COMPLETE_NOT_ACCEPTANCE" if qw08 is not None else product_verdict
                        evidence["moving"]["verdict"]=evidence["verdict"]
                        evidence["clearance_gate"]="E_ACTUAL_CI_CANDIDATE_MAP_CLEARANCE_PASS" if owner is None else "E_ACTUAL_OWNER_CANDIDATE_MAP_CLEARANCE_PASS"
                    else:
                        evidence["moving"]["verdict"]=("A_SHUTDOWN_FOCUSED_L2_PASS" if a.mission=="shutdown" else "A_LOADED_NAV_L2_PASS" if a.mission=="both" else "A_LOADED_MISSION_L2_PASS_WITH_REUSED_EMPTY_EVIDENCE")
                        evidence["clearance_gate"]="A_SHUTDOWN_FOCUSED_PASS_REVIEW_REFERENCED_MISSION" if a.mission=="shutdown" else "A_INTERNAL_L2_PASS_E_FINAL_REVIEW_REQUIRED"
            except Exception as exc:
                evidence["ecm_review_error"]=repr(exc)
                if evidence.get("first_error") is None:
                    evidence["first_error"]=repr(exc);evidence["verdict"]="FAIL"
        save(out/"evidence.json",evidence)
    require(evidence["verdict"]==(("E_QW08_DIAGNOSTIC_COMPLETE_NOT_ACCEPTANCE" if qw08 is not None else product_verdict) if product_session is not None else "ACTUAL_A_MOTION_DIAGNOSTIC_COMPLETE" if a.motion else "ACTUAL_NO_GOAL_DIAGNOSTIC_COMPLETE"),evidence["first_error"])
def main():
    p=argparse.ArgumentParser()
    for k in ("out","robot-source","bridge-source","world-source","map","poses","params"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--mode",choices=("original","candidate"),required=True)
    p.add_argument("--motion",action="store_true",help="explicit isolated CI only, real same-session preflight required")
    p.add_argument("--observer-plugin",type=Path)
    p.add_argument("--mission",choices=("both","loaded","shutdown"),default="both")
    run(p.parse_args())
if __name__=="__main__":main()
