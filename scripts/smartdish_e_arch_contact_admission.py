"""Explicit nominal Contact projection admission; Owner decode-only, CI legacy retry."""
import argparse,json,os,re,subprocess
from pathlib import Path
from smartdish_e_arch_contact_projection import ABI,SCOPE,sha,need
FLAG="SMARTDISH_E_ARCH_CONTACT_NATIVE"
OWNER_FLAG="SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT"
LIBRARY="libsmartdish_perf_projection.so"
FILES=("tests/perf_native_projection/projection.cpp","tests/perf_native_projection/CMakeLists.txt",
       "scripts/smartdish_e_arch_contact_projection.py","scripts/smartdish_e_arch_contact_admission.py",
       "scripts/smartdish_e_arch_safety_inputs.py","scripts/smartdish_e_arch_safety_process.py","scripts/smartdish_e_arch_safety_executor.py",
       "scripts/smartdish_e_arch_session_shadow.py","scripts/smartdish_e_arch_registration_shadow.py")
FORBIDDEN=("WSL_DISTRO_NAME","SMARTDISH_E_ARCH_OWNER_OBSERVATION","SMARTDISH_E_ARCH_PREACCEPT_L2",
           "SMARTDISH_E_ARCH_PREACCEPT_CHILD_FIXTURE","SMARTDISH_E_ARCH_PROCESS_FIXTURE",
           "SMARTDISH_E_ARCH_NEGATIVE_L2","SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE","SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE")
def check_scope(env,container,source,run):
    off=env.get("SMARTDISH_E_CI_PRODUCT_OFF")=="1";on=env.get("SMARTDISH_E_CI_SYNTHETIC_L2")=="1"
    need(container and env.get(FLAG)=="1" and env.get("GITHUB_ACTIONS")=="true" and env.get("CI")=="true" and
        not any(env.get(k) for k in FORBIDDEN) and off!=on and env.get("ROS_DOMAIN_ID")==("198" if off else "199") and
        env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and
        all(env.get(k)=="1" for k in ("SMARTDISH_E_ARCH_LIVE_SHADOW","SMARTDISH_E_ARCH_SAFETY_SHADOW","SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW")) and
        re.fullmatch("[0-9a-f]{40}",source) is not None and re.fullmatch("[0-9]+",run) is not None and
        env.get("GITHUB_SHA")==source and env.get("GITHUB_RUN_ID")==run,"ARCH_CONTACT_PROJECTION_SCOPE")
def check_owner_scope(env,kernel,tty,source,run,*,container=False):
    from smartdish_e_perf_owner_admission import check_candidate
    need(env.get(OWNER_FLAG)=="1" and env.get(FLAG,"0")=="0" and env.get("SMARTDISH_E_RTF80_MEASURE")=="1","RTF80_NATIVE_OWNER_FLAG")
    return check_candidate(env,kernel,tty,dict(pin=source,run_id=run,off=True,fixture=False),product=True,container=container)
def admit(root,source,run,*,owner=False):
    if owner:
        from smartdish_e_perf_owner_admission import require_candidate
        check_owner_scope(os.environ,Path("/proc/sys/kernel/osrelease").read_text(),os.isatty(0),source,run,container=Path("/.dockerenv").is_file())
        require_candidate(dict(pin=source,run_id=run,off=True,fixture=False),product=True)
        need(Path(root).resolve()==(Path.home()/".local/state/smartdish-e-product"/source/"runs"/run/"a04_live").resolve(),"RTF80_NATIVE_OWNER_ROOT")
        return
    need(os.environ.get(OWNER_FLAG,"0")=="0","RTF80_NATIVE_CI_SCOPE")
    check_scope(os.environ,Path("/.dockerenv").is_file(),source,run)
    need(Path(root).resolve()==(Path(os.environ["GITHUB_WORKSPACE"])/"generated/a04_live").resolve(),"ARCH_CONTACT_PROJECTION_ROOT")
def requested(env):
    value=env.get(FLAG,"0");owner=env.get(OWNER_FLAG,"0");need(value in ("0","1") and owner in ("0","1") and not (value==owner=="1"),"ARCH_CONTACT_PROJECTION_FLAG")
    return value=="1" or owner=="1"
def registration_policy(*,owner):
    # QW03: matched Owner typed baseline has no historical-pair retry.
    # Keep the already qualified legacy CI policy separate, not a decoder side effect.
    return "DISABLED" if owner else "BOUNDED_ORIGINAL_V1"
def retry_from_manifest(manifest):
    if manifest is None:return False
    policy=manifest.get("registration_retry")
    need(policy in ("DISABLED","BOUNDED_ORIGINAL_V1"),"ARCH_CONTACT_REGISTRATION_POLICY")
    return policy=="BOUNDED_ORIGINAL_V1"
def expected(root,source,run,repo,*,owner=False):
    root=Path(root);repo=Path(repo);lib=root/"contact_projection"/LIBRARY
    need(lib.parent.resolve()==root.resolve()/"contact_projection" and 0<lib.stat().st_size<=20_000_000,"ARCH_CONTACT_PROJECTION_FILE_SCOPE")
    result=dict(scope=SCOPE,abi=ABI,source_sha=source,run_id=run,library_sha256=sha(lib),registration_retry=registration_policy(owner=owner),
                source_files={p:sha(repo/p) for p in FILES},
                packages_sha256=sha(root/("owner_packages.tsv" if owner else "ci_fixture_packages.tsv")),motion_authorization="NONE")
    if owner:result["admission_scope"]="OWNER_RTF80_OFF_ONLY"
    return result
def verify(root,source,run,repo,*,owner=False):
    root=Path(root);m=json.loads((root/"contact_projection/manifest.json").read_text())
    need(m==expected(root,source,run,repo,owner=owner),"ARCH_CONTACT_PROJECTION_MANIFEST")
    return m
def verify_receipt(root,source,run,repo,cfg):
    root=Path(root);s=root/"session/architecture_shadow/safety";p=s/"contact_projection_receipt.json"
    if "contact_projection" not in cfg:
        need(not (root/"contact_projection/manifest.json").exists() and not p.exists(),"ARCH_CONTACT_PROJECTION_UNDECLARED")
        return None
    owner=cfg.get("owner_observation") is not None
    if owner:
        from smartdish_e_arch_owner_observation import expected_receipt
        need(cfg["owner_observation"]==expected_receipt(source,run,"off"),"RTF80_NATIVE_OWNER_REVIEW_SCOPE")
    m=verify(root,source,run,repo,owner=owner);need(cfg["contact_projection"]==m,"ARCH_CONTACT_PROJECTION_CONFIG")
    r=json.loads(p.read_text());counts=r["contact_counts"]
    need(r["scope"]==SCOPE and r["abi"]==ABI and r["source_sha"]==source and r["run_id"]==run and
         r["library_sha256"]==m["library_sha256"] and r["motion_authorization"]=="NONE" and r["complete"] is True and
         r["failed"]==0 and r["attempted"]==r["decoded"]==sum(counts.values())>0 and
         all(type(v) is int and v>=0 for v in counts.values()),"ARCH_CONTACT_PROJECTION_RECEIPT")
    return r
def seal_owner(root,source,run,repo):
    admit(root,source,run,owner=True)
    m=expected(root,source,run,repo,owner=True)
    with (Path(root)/"contact_projection/manifest.json").open("x") as f:json.dump(m,f,indent=2,sort_keys=True)
    return m
def main():
    p=argparse.ArgumentParser()
    for k in ("root","repo","source-sha","run-id"):p.add_argument("--"+k,required=True)
    a=p.parse_args();root=Path(a.root);repo=Path(a.repo).resolve()
    admit(root,a.source_sha,a.run_id)
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True,timeout=10).strip()==a.source_sha,"ARCH_CONTACT_PROJECTION_PIN")
    m=expected(root,a.source_sha,a.run_id,repo)
    with (root/"contact_projection/manifest.json").open("x") as f:json.dump(m,f,indent=2,sort_keys=True)
    print("ARCH_CONTACT_PROJECTION_SEALED",m["library_sha256"])
if __name__=="__main__":main()
