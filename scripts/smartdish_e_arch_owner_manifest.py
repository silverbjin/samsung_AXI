"""Sealed Owner common input inventory. Host versions are not CI equivalence."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
TRACKED={"bridge_source":"src/restaurant_bringup/config/bridge.yaml","world_source":"src/restaurant_world/worlds/restaurant.sdf","map_yaml":"maps/restaurant_map.yaml","poses":"src/smartdish_robot/config/table_poses.yaml"}
COMMON_MODULES=frozenset(["smartdish_robot.contract","smartdish_robot.navigation_adapter","smartdish_robot.product_capture","smartdish_robot.product_capture_node","smartdish_robot.product_contract","smartdish_robot.product_gazebo_backend","smartdish_robot.product_goal_gate","smartdish_robot.product_navigation","smartdish_robot.product_physics","smartdish_robot.product_runtime","smartdish_robot.product_transfer","smartdish_service.manager_node","smartdish_service.mission_manager","smartdish_service.product_admission","smartdish_service.product_recovery_fsm","smartdish_service.product_recovery_thresholds","smartdish_service.product_recovery_transport","smartdish_service.product_recovery_ui","smartdish_service.ui_app"])
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def js(p):return json.loads(Path(p).read_text())
def need(ok,code):
    if not ok:raise ValueError(code)
def installed(root,repo,source):
    o=js(root/"installed_origin.json");need(o["source_sha"]==source,"OWNER_MANIFEST_INSTALL_SOURCE")
    mods={}
    for r in o["records"]:
        if "module" not in r or r["package"] not in ("smartdish_robot","smartdish_service"):continue
        pkg=r["package"];mod=r["module"]
        need(re.fullmatch(r"[a-zA-Z0-9_]+",mod) is not None,"OWNER_MANIFEST_MODULE")
        h=sha(repo/"src"/pkg/pkg/(mod+".py"));key=pkg+"."+mod
        need(h==r["sha256"] and (key not in mods or mods[key]==h),"OWNER_MANIFEST_MODULE_HASH")
        mods[key]=h
    need(set(mods)==COMMON_MODULES,"OWNER_MANIFEST_MODULE_SET")
    return mods
def common(root,repo,source,run,mode,observer_hash):
    need(mode in ("off","fixture","private") and re.fullmatch("[0-9a-f]{64}",observer_hash) is not None,"OWNER_MANIFEST_MODE")
    need((root/"source_sha.txt").read_text().strip()==source and (root/"upstream_sha.txt").read_text().strip()=="45633014a14e8f438495b532a723e4ad45cbbd31","OWNER_MANIFEST_PIN")
    inputs={k:sha(repo/v) for k,v in TRACKED.items()}
    inputs.update(robot_source=sha(root/"owner_robot_source.sdf"),nav2_source=sha(root/"owner_nav2_source.yaml"),observer_binary=observer_hash)
    return dict(scope="OWNER_WSL2_LOCAL_INPUTS_NOT_CI_PARITY",source_sha=source,run_id=run,mode=mode,inputs=inputs,
        installed_common_modules=installed(root,repo,source),packages_sha256=sha(root/"owner_packages.tsv"))
def verify(root,repo,source,run,mode):
    p=root/"session";e=js(p/"evidence.json");m=js(root/"owner_common_input_manifest.json")
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True,timeout=10).strip()==source and not subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True,timeout=10).strip(),"OWNER_MANIFEST_REPO_PIN")
    receipt=dict(line.split("=",1) for line in (root/"runner_receipt.txt").read_text().splitlines())
    need(receipt["source_sha"]==source and receipt["run_id"]==run and receipt["exit_code"]=="0" and receipt["mode"]=={"off":"--off-test","fixture":"--integration-test","private":"--run"}[mode],"OWNER_MANIFEST_RUNNER")
    sup=js(root/"supervisor.json");clean=js(root/"archive_cleanup.json")
    need(sup["process_exit"]==0 and sup["reason"] is None and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"] and clean["clean"] and not clean["remaining"],"OWNER_MANIFEST_CLEANUP")
    h=(root/"ecm_binary.sha256").read_text().split()[0]
    need(m==common(root,repo,source,run,mode,h),"OWNER_MANIFEST_DRIFT")
    need(e["source_sha"]==source and str(e["run_id"])==run and e["observer_plugin_sha256"]==h and "gui:=true" in e["launch_argv"],"OWNER_MANIFEST_RUNTIME")
    for arg,field in (("robot_sdf","robot_sha256"),("world_file","world_sha256"),("bridge_config","bridge_sha256"),("params_file","params_sha256")):
        vals=[x.split(":=",1)[1] for x in e["launch_argv"] if x.startswith(arg+":=")]
        need(len(vals)==1 and "/static/" in vals[0],"OWNER_MANIFEST_LAUNCH_ARG:"+arg)
        rel=Path(vals[0].split("/static/",1)[1]);need(not rel.is_absolute() and ".." not in rel.parts and sha(p/"static"/rel)==e[field],"OWNER_MANIFEST_RESOLVED:"+arg)
    from smartdish_e_rtf07_passive_rviz import verify as verify_rviz
    rviz=verify_rviz(p,e,mode)
    return m|{"passive_rviz":rviz,"resolved_runtime":{k:e[k] for k in ("world_sha256","robot_sha256","bridge_sha256","map_sha256","localization_map_sha256","params_sha256","observer_plugin_sha256")}}
def main():
    p=argparse.ArgumentParser()
    for k in ("root","repo","observer"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("source-sha","run-id","mode"):p.add_argument("--"+k,required=True)
    a=p.parse_args();m=common(a.root,a.repo,a.source_sha,a.run_id,a.mode,sha(a.observer))
    with (a.root/"owner_common_input_manifest.json").open("x") as f:json.dump(m,f,indent=2,sort_keys=True);f.write("\n")
if __name__=="__main__":main()
