"""Final release evidence aggregator; no ROS, no Owner acceptance, no main merge."""
import argparse,hashlib,json,re,subprocess,os
from pathlib import Path
PIN="46face8766d32bbdb25edde067cc7fded7b5a790"
G04="57fecd5a055db4c3e8cc410ecea3c49be6a41abd"
DELTA=set("""scripts/smartdish_a04_no_goal.py
scripts/smartdish_e_arch_g05_release_gate.py
scripts/smartdish_e_arch_owner_manifest.py
scripts/smartdish_e_arch_owner_observation.py
scripts/smartdish_e_arch_owner_review.py
scripts/smartdish_e_arch_safety_live_review.py
scripts/smartdish_e_arch_safety_process.py
scripts/smartdish_e_arch_session_shadow.py
scripts/smartdish_e_owner_pin_history.sh
scripts/smartdish_e_product_mode.py
scripts/smartdish_e_product_owner.py
scripts/smartdish_e_product_owner_bootstrap.sh
scripts/smartdish_e_product_owner_off_ui.py
scripts/smartdish_e_product_owner_once.sh
scripts/smartdish_e_product_owner_scope.py
scripts/smartdish_e_product_owner_ui.py
scripts/smartdish_e_product_qa_adapter.py
scripts/smartdish_e_product_session.py""".splitlines())
FILES={
"aggregate/manifest.json":"d296aae4150d2f4e21134a60bbc1512c0a214f3f7017866a772e1878a8d14f2f",
"legacy/SHA256SUMS":"08a012a60fa80cf31508bc92cc322072737605971228351c87ca328ed6e95e00",
"legacy/verdict.txt":"40413b57e458bfde21a29ae227e0f840d6247125085f85ee09ea9909ae4c5189",
"off-on/off/e_independent_qa.json":"2383c8afa419476327d0df6fb9878cdd7bf462b932d86c94063a1edc1c01bfed",
"off-on/on/e_independent_qa.json":"3452ca734856901094375431d5b7f0fba7268c5faeb6e30522c87ddb8d2c25e9",
"off-on/reject.log":"8b947b911ba5419287f477286dfbe1024ab3ffc69d0ccfda9e29e031200e078c",
"observation/arch_shadow_review.json":"e77f113c2e7379d96fcbf22027b30608f6fd0b52c696d4dbc58220222275f969",
"observation/arch_safety_live_review.json":"bc0f642869a8337c0e3e3f86177fa87eb0742031c77c47a5c471635dc356b141",
"observation/reject/owner_review.json":"1c162a315d9bc7fa9da949f24753cb7a0e5c725d88287c1d2a8e5fe392240d52",
"dds/SHA256SUMS":"45ef283bbacbaf7a23f180d4d180db8cfebb91d91b764cbb7253d9632dcbb42f",
"dds/result/result.json":"2866c548d628df75991f35068f1c3f8c690693d12ad5c892a2b37999a864295f",
"runner/SHA256SUMS":"0a24881755373c781679d053ed72e26ea2b0c6455442c909844d54a6a5f35495",
"runner/runner.log":"f16a356e178953ad33c2567e56bd256449aaa928e51b1e5d12de93dd73a1fe8e",
"runner/contracts.log":"a26913ad712214885325428d14034d5dcf2c41f2e316ef07852abd2690c21cc8"}
ARTIFACTS=[
dict(run=46528999434,id=15431415331,zip_sha256="0dbf64a33cf1e40ca34cb638f9d9b90059eed7492d178ce20b0852455487ab51"),
dict(run=46530022907,id=15430804193,zip_sha256="e81ebd601ec6e5b1735ba3a2d060df006d9305c3c12e51fb940f71932cf216a3"),
dict(run=46529707504,id=15429884140,zip_sha256="544fa659a8f10d08c530a0d221915618e27c33ae9a0ba284291bcb86f18bd872"),
dict(run=46531886160,id=15433161054,zip_sha256="36882663daf29f5e94a05e40bef16a7c6c3bd7cb65453a76a8d40db85b95f7fa"),
dict(run=46531886160,id=15433255925,zip_sha256="cf16673dcc0388f29e2683f49c02f84e5f3c5aeda67df377361996a74609dd9d"),
dict(run=46532372638,id=15432502864,zip_sha256="36fa769f5183c25a7480fc3742e51f494c99cb8276acce8cfbea3877f441f570")]
def need(v,c):
    if not v:raise ValueError(c)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def js(p):return json.loads(Path(p).read_text())
def git(repo,*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=60)
def index(root,count):
    names={}
    for line in (root/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1);n=n.removeprefix("./");p=Path(n)
        need(n not in names and not p.is_absolute() and ".." not in p.parts and re.fullmatch("[0-9a-f]{64}",h),"G05_INDEX")
        need(sha(root/p)==h,"G05_INTERNAL:"+n);names[n]=h
    need(len(names)==count and set(names)=={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}-{"SHA256SUMS"},"G05_INDEX_SET")
    return names
def main():
    p=argparse.ArgumentParser()
    for k in ("repo","proof","gui","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();repo=a.repo;proof=a.proof
    need(git(repo,"rev-parse","HEAD").decode().strip()==PIN and not git(repo,"status","--porcelain","--untracked-files=no").strip(),"G05_SOURCE")
    changed=set(git(repo,"diff","--name-only",G04,PIN).decode().splitlines())
    runtime={x for x in changed if not x.startswith(("docs/","tests/",".github/workflows/"))}
    need(runtime==DELTA,"G05_UNREVIEWED_DELTA:"+str(sorted(runtime^DELTA)))
    need(not any(x.startswith(("src/","maps/","models/")) for x in changed),"G05_CORE_DRIFT")
    need(all(sha(proof/k)==h for k,h in FILES.items()),"G05_PRIOR_RECEIPT_HASH")
    for name,n in (("legacy",12),("dds",19),("runner",2)):index(proof/name,n)
    m=js(proof/"aggregate/manifest.json")
    need(m["result"]=="G05_CORE_EVIDENCE_AGGREGATE_PASS" and m["functional_pin"]==G04 and m["legacy_identical_blobs"]==99 and m["off"]["physical"]==m["on"]["physical"]=="PASS" and m["off"]["shadow_original"]=="FAIL","G05_AGGREGATE_SCOPE")
    need((proof/"legacy/verdict.txt").read_text().strip()=="LEGACY_NO_GOAL_SMOKE_PASS","G05_LEGACY")
    need(js(proof/"off-on/off/e_independent_qa.json")["verdict"]=="E_INDEPENDENT_CI_PRODUCT_AI_OFF_PHYSICAL_QA_PASS" and js(proof/"off-on/on/e_independent_qa.json")["verdict"]=="E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS" and "E_OFF_VERDICT_SCOPE" in (proof/"off-on/reject.log").read_text(),"G05_B_SCOPE")
    raw=js(proof/"observation/arch_shadow_review.json");s=js(proof/"observation/arch_safety_live_review.json")
    need(raw["result"]=="OBSERVATION_INTEGRITY_PASS" and s["result"]=="NOMINAL_SHADOW_COMPARISON_PASS" and s["motion_authorization"]=="NONE" and s["safety_equivalence"]=="NOT_PROVEN","G05_OBSERVATION_SCOPE")
    need(js(proof/"observation/reject/owner_review.json")["result"]=="HOLD","G05_OWNER_REJECT")
    need(js(proof/"dds/result/result.json")["result"]=="G03_NOMINAL_TRANSITION_ACTUAL_DDS_IPC_PASS","G05_DDS")
    need("Ran 3 tests" in (proof/"runner/runner.log").read_text() and "33 passed" in (proof/"runner/contracts.log").read_text(),"G05_RUNNER")
    g=js(a.gui);need(g["result"]=="G05_ACTUAL_TK_OWNER_OFF_WIDGET_FIXTURE_PASS" and g["source_sha"]==PIN and g["validation_sha"]==os.environ["GITHUB_SHA"] and g["run_id"]==os.environ["GITHUB_RUN_ID"] and g["request_count"]==1 and g["owner_actual"]=="NOT_RUN","G05_GUI")
    state=js(repo/"docs/reports/smartdish/e/architecture/ARCH_DEVELOPMENT_STATE.json")
    need(state["g02_exit"]["old_guard_retained"] is True and state["g02_exit"]["safety_equivalence"]=="NOT_PROVEN" and state["g02_exit"]["original_dish_negative"].startswith("FAIL"),"G05_GUARD")
    need(state["g03_original"]["original_shadow"]=="FAIL" and state["g04_final"]["source_sha"]==G04 and state["g04_final"]["amcl_update_calls"]==0,"G05_HISTORY")
    bootstrap=repo/"scripts/smartdish_e_product_owner_bootstrap.sh"
    need(git(repo,"rev-parse",PIN+":scripts/smartdish_e_c_runtime_guard.py").decode().strip()=="f0e08373d887c03c7f7cd3692f39cc26e1bdd92b","G05_C_GUARD")
    manifest=dict(result="G05_RELEASE_CANDIDATE_READY_FOR_OWNER_L3",functional_pin=PIN,tree=git(repo,"rev-parse","HEAD^{tree}").decode().strip(),
        validation_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],g04_physical_pin=G04,core=m,prior_artifacts=ARTIFACTS,receipt_sha256=FILES,
        changed_runtime_sha256={k:sha(repo/k) for k in sorted(DELTA)},gui=g,bootstrap_sha256=sha(bootstrap),
        impact=dict(R1="LEGACY_NO_GOAL_PASS_SCOPE_ONLY",R2="COMMON_CORE_INHERITED_PLUS_OWNER_MODE_BOUNDARY_FOCUSED",R3="OLD_GUARD_RETAINED_NO_NEW_AUTHORITY",R4="INHERITED_RAW_AND_SHADOW_PLUS_OWNER_ADMISSION_L0_DDS",R5="ORIGINAL_OFF_ON_STRICT_PHYSICAL_PASS",R6="SYNTHETIC_ON_ONLY_PRIVATE_NOT_RUN",R7="CI_TEST_APPROVAL_AND_OWNER_OFF_WIDGET_FIXTURE",R8="ORIGINAL_STRICT_B_REPLAY_MATCH",R9="ORIGINAL_ACTUAL_CLEAN_EXIT_OWNER_NOT_RUN",R10="PINNED_RUNNER_AND_INSTALLED_MANIFEST_FIXTURE_PASS"),
        owner_l3="NOT_RUN",release_scope="OWNER_TEST_CANDIDATE_ONLY",main="HOLD",motion_authorization="NONE",safety_equivalence="NOT_PROVEN",
        limitations=["Owner actual WSL2 performance and observation not run","private model not loaded or approved","AMCL recovery actual trigger not exercised","historical OFF shadow RED preserved; changed boundary replay/DDS qualified","original dish negative RED preserved; new safety authority not adopted"])
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(manifest["result"])
if __name__=="__main__":main()
