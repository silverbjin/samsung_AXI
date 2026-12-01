"""Independent sealed archive gate for sequential G03 OFF / G04 synthetic ON.
No ROS imports or control authority. Exact common manifests, no drift waiver.
"""
import argparse,hashlib,json,re,tempfile
from pathlib import Path
from smartdish_e_product_qa_adapter import intake
from smartdish_e_product_mode import OFF_QA,audit_mode

def need(ok,reason):
    if not ok:raise ValueError(reason)
def js(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hexhash(v):return isinstance(v,str) and re.fullmatch(r"[0-9a-f]{64}",v) is not None
BASE="ros:jazzy-ros-base-noble@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"
INPUTS={"robot_source","nav2_source","bridge_source","world_source","map_yaml","poses","observer_binary"}
RUNTIME=("world_sha256","robot_sha256","bridge_sha256","map_sha256","localization_map_sha256","params_sha256","observer_plugin_sha256")
TRACKED={"bridge_source":"src/restaurant_bringup/config/bridge.yaml","world_source":"src/restaurant_world/worlds/restaurant.sdf","map_yaml":"maps/restaurant_map.yaml","poses":"src/smartdish_robot/config/table_poses.yaml"}

def compare(off,on):
    need(off["gate"]=="G03_OFF_PASS" and on["gate"]=="G04_ON_PASS" and off["mode"]=="OFF" and on["mode"]=="ON","PAIR_MODE")
    need(off["source_sha"]==on["source_sha"] and off["run_id"]==on["run_id"],"PAIR_SOURCE")
    for k in ("base_ref","inputs","installed_common_modules","packages_sha256","resolved_runtime","nav_recovery","amcl_policy","launch_policy","launch_argv"):
        need(off["common"][k]==on["common"][k],"PAIR_COMMON_DRIFT:"+k)
    need(off["common"].get("contact_projection")==on["common"].get("contact_projection"),"PAIR_CONTACT_PROJECTION")
    return dict(result="G03_G04_COMMON_MODE_REGRESSION_PASS",source_sha=on["source_sha"],run_id=on["run_id"],off_tar_sha256=off["tar_sha256"],on_tar_sha256=on["tar_sha256"],motion_authorization="NONE",safety_equivalence="NOT_PROVEN",owner_l3="NOT_RUN",release="HOLD")

def gate(root,repo,qa,source,run,mode,archive,*,original_shadow_red=False):
    p=root/"session";e=js(p/"evidence.json");off=mode=="OFF";audit_mode(e,off)
    if original_shadow_red:
        need(off and source=="447e5995046f7d9c8de25cee938aadd58861f7aa" and run=="46430062898" and archive==dict(tar_sha256="0bf0e7435eac7899e6d09ebfa802722c2cb0d341c0573d4e9e3c3f31e5138d01",internal_files=126),"MODE_HISTORICAL_RED_SCOPE")
    m=js(root/"common_input_manifest.json");origin=js(root/"installed_origin.json")
    need(e["source_sha"]==m["source_sha"]==origin["source_sha"]==source and str(e["run_id"])==str(m["run_id"])==run and m["mode"]==mode and m["base_ref"]==BASE,"MODE_SOURCE")
    need(set(m["inputs"])==INPUTS and all(hexhash(v) for v in m["inputs"].values()) and m["packages_sha256"]==sha(root/"ci_fixture_packages.tsv"),"MODE_INPUT_MANIFEST")
    for k,v in TRACKED.items():need(m["inputs"][k]==sha(repo/v),"MODE_TRACKED_INPUT:"+k)
    mods={}
    for r in origin["records"]:
        if "module" in r and r["package"] in ("smartdish_robot","smartdish_service"):
            name=r["package"]+"."+r["module"];path=repo/"src"/r["package"]/r["package"]/(r["module"]+".py")
            need(r["sha256"]==sha(path) and (name not in mods or mods[name]==r["sha256"]),"MODE_INSTALLED_ORIGIN")
            mods[name]=r["sha256"]
    need(mods and mods==m["installed_common_modules"],"MODE_INSTALLED_MODULES")
    need(all(hexhash(e[k]) for k in RUNTIME) and e["observer_plugin_sha256"]==m["inputs"]["observer_binary"],"MODE_RESOLVED_RUNTIME")
    # Sealed archive binds generated configuration to the original runtime receipt.
    for arg,field in (("robot_sdf","robot_sha256"),("world_file","world_sha256"),("bridge_config","bridge_sha256"),("params_file","params_sha256")):
        vals=[x.split(":=",1)[1] for x in e["launch_argv"] if x.startswith(arg+":=")]
        need(len(vals)==1 and "/static/" in vals[0],"MODE_LAUNCH_ARG:"+arg)
        rel=Path(vals[0].split("/static/",1)[1])
        need(not rel.is_absolute() and ".." not in rel.parts and sha(p/"static"/rel)==e[field],"MODE_RESOLVED_BYTES:"+arg)
    sup=js(root/"supervisor.json");cleanup=js(root/"archive_cleanup.json")
    need(sup["process_exit"]==0 and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"] and cleanup["clean"] and not cleanup["remaining"],"MODE_SUPERVISOR_CLEANUP")
    files={"e_independent_qa.json":("verdict",OFF_QA if off else "E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS"),
           "arch_shadow_review.json":("result","OBSERVATION_INTEGRITY_PASS"),
           "arch_safety_live_review.json":("result","NOMINAL_SHADOW_COMPARISON_FAIL" if original_shadow_red else "NOMINAL_SHADOW_COMPARISON_PASS")}
    hashes={}
    for name,(key,result) in files.items():
        q=js(qa/name)
        need(q[key]==result and q["source_sha"]==source and str(q["run_id"])==run,"MODE_QA:"+name)
        a=q["archive"] if name=="e_independent_qa.json" else q
        need(a["tar_sha256"]==archive["tar_sha256"] and a["internal_files"]==archive["internal_files"],"MODE_QA_ARCHIVE:"+name)
        if name!="e_independent_qa.json":need(q["motion_authorization"]=="NONE" and q["safety_equivalence"]=="NOT_PROVEN","MODE_SHADOW_SCOPE")
        hashes[name]=sha(qa/name)
    if off:
        need(not (root/"model_preflight.json").exists() and not (root/"ci_fixture_pip.txt").exists(),"MODE_OFF_MODEL")
    else:need(e["synthetic_model_loaded"] is True and e["private_model_loaded"] is False,"MODE_ON_MODEL")
    # Exact bytes/paths are deliberately compared on the same isolated CI run.
    common={k:m[k] for k in ("base_ref","inputs","installed_common_modules","packages_sha256")}
    common.update(resolved_runtime={k:e[k] for k in RUNTIME},nav_recovery=e["nav_recovery_policy"],amcl_policy=e["amcl_sensor_policy"],launch_policy=e["launch_shutdown_policy"],launch_argv=e["launch_argv"])
    if (root/"contact_projection/manifest.json").exists():
        from smartdish_e_arch_contact_admission import verify
        common["contact_projection"]=verify(root,source,run,repo)
        need(js(qa/"arch_safety_live_review.json").get("contact_projection",{}).get("library_sha256")==common["contact_projection"]["library_sha256"],"MODE_CONTACT_PROJECTION_REVIEW")
    return dict(gate="G03_ORIGINAL_OFF_PHYSICAL_PASS_SHADOW_RED" if original_shadow_red else "G03_OFF_PASS" if off else "G04_ON_PASS",mode=mode,source_sha=source,run_id=run,qa_sha256=hashes,common=common,**archive)

def main():
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","repo","qa","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True)
    p.add_argument("--mode",choices=("OFF","ON"),required=True);p.add_argument("--off-gate",type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,archive=intake(a.tar,a.sidecar,d)
        g=gate(root,a.repo,a.qa,a.source_sha,a.run_id,a.mode,archive)
    if a.mode=="ON":
        need(a.off_gate is not None,"PAIR_OFF_GATE_REQUIRED")
        g["pair"]=compare(js(a.off_gate),g)
    else:need(a.off_gate is None,"PAIR_OFF_SCOPE")
    a.out.write_text(json.dumps(g,indent=2,sort_keys=True)+"\n")
    print(g["gate"])
if __name__=="__main__":main()
