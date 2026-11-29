"""E-only low-speed MPPI and safe default NavigateToPose recovery overlay."""
from pathlib import Path
from xml.etree import ElementTree as ET
import hashlib,json,math

BT_NAME="navigate_to_pose_w_replanning_and_recovery.xml"
POLICY="E_LOW_SPEED_MPPI_NO_TRANSLATIONAL_RECOVERY"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def remove_backup(source):
    root=ET.fromstring(source)
    hits=[(parent,ch) for parent in root.iter() for ch in parent if ch.tag=="BackUp"]
    if len(hits)!=1:raise RuntimeError("E_BT_BACKUP_COUNT")
    parent,node=hits[0]
    if parent.tag!="RoundRobin" or parent.get("name")!="RecoveryActions" or node.get("backup_dist")!="0.30":
        raise RuntimeError("E_BT_BACKUP_SOURCE_DRIFT")
    parent.remove(node)
    if not any(ch.tag=="Wait" for ch in parent) or not any(ch.tag=="Spin" for ch in parent):
        raise RuntimeError("E_BT_RECOVERY_STRUCTURE_DRIFT")
    return ET.tostring(root,encoding="unicode")+"\n"

def tune(config):
    c=config["controller_server"]["ros__parameters"];f=c["FollowPath"]
    if f["plugin"]!="nav2_mppi_controller::MPPIController" or c["general_goal_checker"]["xy_goal_tolerance"]!=.25:
        raise RuntimeError("E_LOW_SPEED_CONFIG_DRIFT")
    horizon=float(f["time_steps"])*f["model_dt"]*f["vx_max"]
    if not math.isclose(horizon,.56,abs_tol=1e-9):raise RuntimeError("E_MPPI_HORIZON_DRIFT")
    expected={"GoalCritic":1.4,"PathFollowCritic":1.4,"GoalAngleCritic":.5,"PathAngleCritic":.5,"PreferForwardCritic":.5}
    if any(f[k]["threshold_to_consider"]!=v for k,v in expected.items()) or c["progress_checker"]["required_movement_radius"]!=.5 or c["progress_checker"]["movement_time_allowance"]!=10.:
        raise RuntimeError("E_LOW_SPEED_ORIGINAL_PARAM_DRIFT")
    values={"GoalCritic":round(horizon,6),"PathFollowCritic":round(horizon,6),
            "GoalAngleCritic":.25,"PathAngleCritic":.25,"PreferForwardCritic":.25}
    for k,v in values.items():f[k]["threshold_to_consider"]=v
    c["progress_checker"]["required_movement_radius"]=.20
    return {"FollowPath."+k+".threshold_to_consider":v for k,v in values.items()}|{"progress_checker.required_movement_radius":.20,"progress_checker.movement_time_allowance":10.,"general_goal_checker.xy_goal_tolerance":.25,"general_goal_checker.yaw_goal_tolerance":c["general_goal_checker"]["yaw_goal_tolerance"]}

def prepare(config,static,*,source=None):
    if source is None:
        from ament_index_python.packages import get_package_share_directory
        source=Path(get_package_share_directory("nav2_bt_navigator"))/"behavior_trees"/BT_NAME
    source=Path(source);static=Path(static)
    original=static/"nav_recovery.original.xml";generated=static/"nav_recovery.safe.xml"
    raw=source.read_bytes();original.write_bytes(raw)
    generated.write_text(remove_backup(raw))
    if source.read_bytes()!=raw:raise RuntimeError("E_BT_INSTALLED_MUTATED")
    expected=tune(config)
    config["bt_navigator"]["ros__parameters"]["default_nav_to_pose_bt_xml"]=str(generated.resolve())
    receipt=dict(policy=POLICY,source_path=str(source),original_sha256=sha(original),
                 generated_sha256=sha(generated),generated_path=str(generated.resolve()),
                 backup_removed=True,expected_controller_params=expected)
    (static/"nav_recovery_manifest.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    return receipt
