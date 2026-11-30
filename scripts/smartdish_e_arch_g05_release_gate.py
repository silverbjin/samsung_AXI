"""G05 read-only aggregate of exact previously verified G03/G04 evidence.
Never grants Owner acceptance or replaces B/physical gates. No ROS, no model.
"""
import argparse,hashlib,json,re,subprocess,tarfile
from pathlib import Path
PIN="57fecd5a055db4c3e8cc410ecea3c49be6a41abd"
OFF_PIN="447e5995046f7d9c8de25cee938aadd58861f7aa"
LEGACY="cc66b66a16ffc8020498d973ebe31a5c4ca439e0"
ON_RUN="46450821263";OFF_RUN="46430062898"
ON_TAR="f5af6809deeacf7df81333bd632df1d006ecbfdc2abe60ceef4a3870978ad30f"
OFF_TAR="0bf0e7435eac7899e6d09ebfa802722c2cb0d341c0573d4e9e3c3f31e5138d01"
QA={"mode_gate.json":"4bded7ebe9838eecf57427a41b4a9fc3ab15249ffd658550fe55e3947afee370","e_independent_qa.json":"46ab7d294bc0efb492af64a7fd7873e0000f41a813de21763c347eabe2d8f8d5","arch_shadow_review.json":"e77f113c2e7379d96fcbf22027b30608f6fd0b52c696d4dbc58220222275f969","arch_safety_live_review.json":"bc0f642869a8337c0e3e3f86177fa87eb0742031c77c47a5c471635dc356b141"}
LEGACY_RX=re.compile(r"^(src/restaurant_|maps/|models/|scripts/(s[234567]_|prepare_|ci_|owner_|gui_)|tests/test_(s[234567]_|static_contract|ros_setup_nounset|owner_wsl2_once|evidence_bundle|perf_profile|samsungaxi_hw_probe))")
def need(v,c):
    if not v:raise ValueError(c)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def js(p):return json.loads(Path(p).read_text())
def git(repo,*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=60)
def tree(repo,pin):
    out={}
    for row in git(repo,"ls-tree","-r","-z",pin).split(b"\0"):
        if not row:continue
        meta,path=row.decode().split("\t",1);mode,typ,h=meta.split()
        if typ=="blob" and LEGACY_RX.search(path):out[path]=h
    return out
def verify_archive(p,expected,count,source,run):
    need(sha(p)==expected,"G05_TAR_SHA")
    side=Path(str(p)+".sha256").read_text().split()
    need(len(side)==2 and side[0]==expected,"G05_TAR_SIDECAR")
    files={};data={};index=None
    selected={"session/evidence.json","common_input_manifest.json","installed_origin.json","supervisor.json","archive_cleanup.json"}
    with tarfile.open(p,"r|gz") as t:
        for m in t:
            parts=Path(m.name).parts
            need(parts and parts[0]=="a04_live" and ".." not in parts and not Path(m.name).is_absolute(),"G05_TAR_PATH")
            if m.isdir():continue
            name=Path(*parts[1:]).as_posix()
            need(m.isfile() and name not in files and name!="." and m.size<=2000000000,"G05_TAR_MEMBER")
            with t.extractfile(m) as f:
                if name in selected or name=="SHA256SUMS":
                    need(m.size<=50000000,"G05_JSON_SIZE")
                    b=f.read();h=hashlib.sha256(b).hexdigest()
                    if name=="SHA256SUMS":index=b.decode()
                    else:data[name]=json.loads(b)
                else:h=hashlib.file_digest(f,"sha256").hexdigest()
            files[name]=h
    need(index is not None and len(files)==count+1,"G05_INDEX_COUNT")
    claimed={}
    for row in index.splitlines():
        h,n=row.split("  ",1);n=n.removeprefix("./")
        need(n not in claimed and re.fullmatch("[0-9a-f]{64}",h),"G05_INDEX_ROW")
        claimed[n]=h
    files.pop("SHA256SUMS");need(files==claimed,"G05_INTERNAL_HASHES")
    e=data["session/evidence.json"];m=data["common_input_manifest.json"];o=data["installed_origin.json"]
    need(e["source_sha"]==m["source_sha"]==o["source_sha"]==source and str(e["run_id"])==str(m["run_id"])==run,"G05_SOURCE_RUN")
    need(e["first_error"] is None and e["navigate_to_pose_goals_sent"]==3 and e["velocity_commands_published"]==0 and all(x["status"]=="SUCCEEDED" for x in e["moving"]["legs"]),"G05_MISSION")
    sup=data["supervisor.json"];clean=data["archive_cleanup.json"]
    need(sup["process_exit"]==0 and sup["cleanup"]["clean"] and not sup["cleanup"]["remaining"] and clean["clean"] and not clean["remaining"],"G05_CLEANUP")
    need(m["packages_sha256"]==files["ci_fixture_packages.tsv"] and m["inputs"]["observer_binary"]==e["observer_plugin_sha256"],"G05_PACKAGE_OR_OBSERVER")
    need(m["installed_common_modules"] and all(re.fullmatch("[0-9a-f]{64}",h) for h in m["installed_common_modules"].values()),"G05_INSTALLED")
    return e,m,files
def main():
    p=argparse.ArgumentParser()
    for k in ("repo","off","on","qa","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(git(a.repo,"rev-parse","HEAD").decode().strip()==PIN,"G05_FUNCTION_PIN")
    legacy=tree(a.repo,LEGACY);candidate=tree(a.repo,PIN)
    need(len(legacy)==99 and legacy==candidate,"G05_LEGACY_SOURCE_DRIFT")
    off,om,of=verify_archive(a.off,OFF_TAR,126,OFF_PIN,OFF_RUN)
    on,nm,nf=verify_archive(a.on,ON_TAR,144,PIN,ON_RUN)
    need(off["verdict"]=="E_SINGLE_WORLD_CI_PRODUCT_AI_OFF_L2_PASS" and off["ai_enabled"] is False and on["verdict"]=="E_SINGLE_WORLD_CI_SYNTHETIC_L2_PASS" and on["synthetic_model_loaded"] is True and on["private_model_loaded"] is False and on["model_performance_pass"] is False,"G05_MODE")
    need(all(sha(a.qa/k)==h for k,h in QA.items()),"G05_QA_BYTES")
    pair=js(a.qa/"mode_gate.json");b=js(a.qa/"e_independent_qa.json");raw=js(a.qa/"arch_shadow_review.json");s=js(a.qa/"arch_safety_live_review.json")
    need(pair["result"]=="G03_G04_COMMON_MODE_REGRESSION_PASS" and pair["source_sha"]==PIN and pair["off"]["original_shadow"]=="FAIL","G05_PAIR")
    need(pair["off"]["original_off"]["tar_sha256"]==OFF_TAR and pair["on"]["tar_sha256"]==ON_TAR and pair["off"]["original_off"]["common"]==pair["on"]["common"],"G05_PAIR_COMMON")
    for k in ("base_ref","inputs","installed_common_modules","packages_sha256"):
        need(om[k]==nm[k] and nm[k]==pair["on"]["common"][k],"G05_COMMON:"+k)
    need(b["verdict"]=="E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS" and b["archive"]==dict(tar_sha256=ON_TAR,internal_files=144) and b["shutdown"]["manager_ack"]==3 and b["child_exit"]["pass"] and b["writer_exit"]["all_writers_exited"],"G05_B")
    need(raw["result"]=="OBSERVATION_INTEGRITY_PASS" and s["result"]=="NOMINAL_SHADOW_COMPARISON_PASS" and s["safety_equivalence"]=="NOT_PROVEN" and s["motion_authorization"]=="NONE" and all(not x["faults"] for x in s["legs"].values()),"G05_SHADOW")
    need(all(x["source_sha"]==PIN and x["run_id"]==ON_RUN for x in (pair,b,raw,s)),"G05_QA_ID")
    need(all(raw["raw_topic_counts"]["/collection/"+k]==1 for k in ("capture_request","capture_result","ai_check_request","stability","staff_confirm")),"G05_ON_CAUSAL_COUNT")
    manifest=dict(result="G05_CORE_EVIDENCE_AGGREGATE_PASS",functional_pin=PIN,legacy_baseline=LEGACY,legacy_identical_blobs=len(legacy),legacy_blobs=legacy,off=dict(source_sha=OFF_PIN,run_id=OFF_RUN,tar_sha256=OFF_TAR,internal_files=126,physical="PASS",shadow_original="FAIL",qualified_scope="INHERITED_OFF_PLUS_CHANGED_BOUNDARY"),on=dict(source_sha=PIN,run_id=ON_RUN,tar_sha256=ON_TAR,internal_files=144,physical="PASS",model_scope=b["model"]["scope"],qa_hashes=QA,amcl_nomotion_calls=on["navigation_startup_control"]["amcl_nomotion_update"]["update_calls"]),common=pair["on"]["common"],release="HOLD_OWNER_OFF_ENTRY_AND_LEGACY_SMOKE",owner_l3="NOT_RUN",motion_authorization="NONE",safety_equivalence="NOT_PROVEN")
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(manifest["result"])
if __name__=="__main__":main()
