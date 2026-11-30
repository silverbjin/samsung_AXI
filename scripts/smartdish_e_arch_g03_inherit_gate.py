"""Scoped v2 inheritance: original actual OFF/B PASS, original shadow RED,
new observer replay + real DDS/IPC boundary proof. No original verdict rewrite.
G04 fresh actual synthetic ON + independent strict QA, compare common bytes.
"""
import argparse,gzip,hashlib,json,re,subprocess,tempfile
from pathlib import Path
from smartdish_e_arch_mode_pair_gate import gate,need,js,sha
from smartdish_e_product_qa_adapter import intake
from smartdish_e_arch_g03_registration_replay import SOURCE,RUN,TAR
REPLAY_PIN="6e4726927aaf0410ed07ba14cb029d84b9d66881"
REPLAY_SHA="0d2ea8118ea0394f468348db9fa5ca90d2487658c76484ff05864dab8bc71503"
QA_HASHES={"e_independent_qa.json":"207b9be00b2db14a9d351be478de3dc6f127dce74530186fc241199c992d8d74",
           "arch_shadow_review.json":"ef90475d10b5434e8184c1adf70c0ed53f65138d008d7e60a7504e87d9d5ce3a",
           "arch_safety_live_review.json":"e7b22d910ec4b0171780ef607154edc85482f7cafc8ce513e04c2eccb2105ce7"}
CHANGED_RUNTIME={"scripts/smartdish_e_arch_nominal_registration.py","scripts/smartdish_e_arch_safety_process.py","scripts/smartdish_e_arch_session_shadow.py"}
OFFLINE={"scripts/smartdish_e_arch_safety_live_review.py","scripts/smartdish_e_arch_g03_registration_replay.py","scripts/smartdish_e_arch_mode_pair_gate.py","scripts/smartdish_e_arch_g03_inherit_gate.py","scripts/smartdish_ci_agent_patch.py"}
FIXTURE={"tests/fixtures/smartdish_ci_agent_probe.py","tests/test_smartdish_ci_agent_patch.py","tests/test_smartdish_e_arch_nominal_registration.py","tests/smartdish_e_arch_nominal_transition_dds.py"}
# Narrow infrastructure-only change, proven by the mandatory apt-policy
# prerequisite; exact installed package manifest comparison is unchanged.
INFRA={"scripts/smartdish_e_ci_apt_policy.sh","tests/test_smartdish_e_ci_apt_policy.sh"}
# Startup repair is a distinct changed runtime boundary. Its mandatory
# L0/actual DDS prerequisite proves transport, not actual AMCL. Original OFF
# never had an AMCL-only discovery gap; fresh ON still must pass all gates.
STARTUP={"scripts/smartdish_a04_no_goal.py","scripts/smartdish_e_product_startup_amcl.py","tests/test_smartdish_e_product_startup_amcl.py","tests/smartdish_e_startup_amcl_dds.py"}
def git(repo,*args):return subprocess.check_output(["git","-C",str(repo),*args],text=True,timeout=60).strip()
def metadata(p):return p.startswith(("docs/reports/smartdish/e/architecture/",".github/workflows/",".github/ci-agent/"))
def delta(repo,base,head):return set(git(repo,"diff","--name-only",base,head).splitlines())
def common_diff(repo,candidate,dds_pin):
    need(git(repo,"rev-parse","HEAD")==candidate,"INHERIT_CANDIDATE_HEAD")
    for pin in (SOURCE,REPLAY_PIN,dds_pin):
        subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",pin,candidate],check=True,timeout=30)
    changes=delta(repo,SOURCE,candidate)
    need(CHANGED_RUNTIME<=changes and all(metadata(p) or p in CHANGED_RUNTIME|OFFLINE|FIXTURE|INFRA|STARTUP for p in changes),"INHERIT_UNEXPECTED_COMMON_CHANGE:"+str(sorted(changes-CHANGED_RUNTIME-OFFLINE-FIXTURE-INFRA-STARTUP)))
    # The live observer path must be identical at both the replay and actual
    # focused DDS pins and the new G04 candidate. Only fixture or QA changes.
    for pin in (REPLAY_PIN,dds_pin):
        need(all(metadata(p) or p in FIXTURE|INFRA|STARTUP or p in OFFLINE-{"scripts/smartdish_e_arch_safety_live_review.py"} for p in delta(repo,pin,candidate)),"INHERIT_OBSERVER_PROOF_DRIFT")
    return sorted(changes)
def static_receipt(root,run):
    p=root/"session/static"
    paths=["geometry.json","contact_sources.json","candidate.pgm","candidate.yaml","localization.pgm","localization.yaml","localization_manifest.json","nav_recovery.original.xml","nav_recovery.safe.xml","nav_recovery_manifest.json","launch_overlay/launch_overlay_manifest.json"]
    paths += [f"launch_overlay/{name}.{suffix}" for name in ("restaurant","nav_bringup","nav_navigation") for suffix in ("launch.py","original.py","diff")]
    out={n:sha(p/n) for n in paths}
    w=js(p/"world.manifest.json")
    need(w["run_id"]=="a04-"+run+"-candidate" and w["stack_id"]==w["run_id"]+":T03","INHERIT_WORLD_ID")
    return dict(static_hashes=out,world_manifest={k:v for k,v in w.items() if k not in ("run_id","stack_id")})
def verified_dds(p,request):
    index={}
    for line in (p/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1);n=n.removeprefix("./")
        need(n not in index and not Path(n).is_absolute() and ".." not in Path(n).parts and re.fullmatch("[0-9a-f]{64}",h),"INHERIT_DDS_INDEX")
        need((p/n).is_file() and not (p/n).is_symlink() and sha(p/n)==h,"INHERIT_DDS_HASH")
        index[n]=h
    need(set(index)=={x.relative_to(p).as_posix() for x in p.rglob("*") if x.is_file()}-{"SHA256SUMS"},"INHERIT_DDS_INDEX_SET")
    file=p/"result/result.json";r=js(file)
    need(sha(file)==request["dds_result_sha256"] and r["source_sha"]==request["dds_source_sha"] and str(r["run_id"])==str(request["dds_run_id"]),"INHERIT_DDS_ID")
    need(r["result"]=="G03_NOMINAL_TRANSITION_ACTUAL_DDS_IPC_PASS" and r["scope"]=="ACTUAL_CHILD_DDS_IPC_FIXTURE_NOT_GAZEBO" and r["pending_count"]>0 and r["child_exit"]==0 and r["motion_authorization"]=="NONE" and r["safety_equivalence"]=="NOT_PROVEN" and r["velocity_messages_published"]==0,"INHERIT_DDS_SCOPE")
    return r,len(index)
def off_gate(root,repo,qa,archive,request,replay_file,dds,candidate):
    need(archive==dict(tar_sha256=TAR,internal_files=126),"INHERIT_TAR")
    need(request["scope"]=="G04_SYNTHETIC_ON_AFTER_G03_INHERITANCE" and request["original_off_run"]==int(RUN) and request["replay_run_id"]==46441170721,"INHERIT_REQUEST")
    need({k:sha(qa/k) for k in QA_HASHES}==QA_HASHES,"INHERIT_ORIGINAL_QA_HASH")
    need(sha(replay_file)==REPLAY_SHA,"INHERIT_REPLAY_HASH")
    r=js(replay_file)
    need(r["result"]=="G03_ORIGINAL_RED_NOMINAL_TRANSITION_REPLAY_PASS" and r["source_sha"]==SOURCE and r["run_id"]==RUN and r["tar_sha256"]==TAR and r["internal_files"]==126 and r["history_rows"]==8489 and r["candidate_faults"]=={} and r["original_shadow"]=="FAIL" and r["scope"]=="OFFLINE_REPLAY_NOT_LIVE_GREEN" and r["motion_authorization"]=="NONE","INHERIT_REPLAY_SCOPE")
    d,n=verified_dds(dds,request);changes=common_diff(repo,candidate,request["dds_source_sha"])
    original_evidence=js(root/"session/evidence.json")
    need(not any(x["flags"].get("amcl") is False and all(v is True for k,v in x["flags"].items() if k!="amcl") for x in original_evidence["navigation_startup_control"]["discovery_changes"]),"INHERIT_OFF_STARTUP_FALLBACK_WOULD_CHANGE")
    orig=gate(root,repo,qa,SOURCE,RUN,"OFF",archive,original_shadow_red=True)
    return dict(gate="G03_OFF_INHERITED_PHYSICS_CHANGED_SHADOW_L1_PASS",candidate_sha=candidate,original_off=orig,
        original_shadow="FAIL",original_actual="PASS",original_b="PASS",shadow_replay_sha256=REPLAY_SHA,
        dds_source_sha=d["source_sha"],dds_run_id=d["run_id"],dds_result_sha256=request["dds_result_sha256"],dds_internal_files=n,
        changed_files=changes,static=static_receipt(root,RUN),motion_authorization="NONE",safety_equivalence="NOT_PROVEN",owner_l3="NOT_RUN",release="HOLD")
def on_gate(root,repo,qa,archive,source,run,off):
    need(off["gate"]=="G03_OFF_INHERITED_PHYSICS_CHANGED_SHADOW_L1_PASS" and off["candidate_sha"]==source and off["original_shadow"]=="FAIL","PAIR_INHERITED_SCOPE")
    a=off["original_off"];need(a["source_sha"]==SOURCE and a["run_id"]==RUN and a["tar_sha256"]==TAR and a["gate"]=="G03_ORIGINAL_OFF_PHYSICAL_PASS_SHADOW_RED","PAIR_ORIGINAL_SCOPE")
    on=gate(root,repo,qa,source,run,"ON",archive)
    with gzip.open(root/"session/architecture_shadow/safety/history.jsonl.gz","rt") as f:
        need("nominal_registration_handoff" in json.loads(next(f)),"PAIR_NOMINAL_OBSERVER_NOT_ENABLED")
    # Live reviewer independently joined every nominal receipt and recomputed
    # each registration sample; exact common runtime bytes are still required.
    for key in ("base_ref","inputs","installed_common_modules","packages_sha256","resolved_runtime","nav_recovery","amcl_policy","launch_policy","launch_argv"):
        need(a["common"][key]==on["common"][key],"PAIR_COMMON_DRIFT:"+key)
    need(off["static"]==static_receipt(root,run),"PAIR_STATIC_DRIFT")
    return dict(result="G03_G04_COMMON_MODE_REGRESSION_PASS",source_sha=source,run_id=run,off=off,on=on,
        scope="G03_INHERITED_ACTUAL_OFF_AND_FRESH_ACTUAL_SYNTHETIC_ON",motion_authorization="NONE",safety_equivalence="NOT_PROVEN",owner_l3="NOT_RUN",release="HOLD")
def main():
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","repo","qa","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("request","replay","dds","off-gate"):p.add_argument("--"+k,type=Path)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);p.add_argument("--mode",choices=("OFF","ON"),required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,meta=intake(a.tar,a.sidecar,d)
        if a.mode=="OFF":
            result=off_gate(root,a.repo,a.qa,meta,js(a.request),a.replay,a.dds,a.source_sha)
        else:result=on_gate(root,a.repo,a.qa,meta,a.source_sha,a.run_id,js(a.off_gate))
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(result.get("result",result.get("gate")))
if __name__=="__main__":main()
