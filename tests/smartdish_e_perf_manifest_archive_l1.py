"""Real archive writer/intake boundary, synthetic metadata fixture only, no motion."""
import copy
import hashlib
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path
from smartdish_a04_clearance import save
from smartdish_e_product_qa_adapter import intake
from smartdish_e_perf_runtime_binding import RUNTIME, attach, verify_archive

REPO=Path(__file__).resolve().parents[1]
SOURCE=subprocess.check_output(["git","-C",str(REPO),"rev-parse","HEAD"],text=True).strip()
RUN=os.environ.get("GITHUB_RUN_ID","local-fixture")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def evidence(profile=None,off=True):
    e={k:hashlib.sha256(k.encode()).hexdigest() for k in RUNTIME}
    e.update(source_sha=SOURCE,run_id=RUN)
    attach(e,profile,off)
    return e
def archive(e,base,*,bad_index=False):
    root=base/"a04_live";p=root/"session";p.mkdir(parents=True)
    save(p/"evidence.json",e)
    digest=sha(p/"evidence.json")
    (root/"SHA256SUMS").write_text(("0"*64 if bad_index else digest)+"  ./session/evidence.json\n")
    t=base/"archive.tar.gz"
    with tarfile.open(t,"w:gz") as z:z.add(root,arcname="a04_live")
    side=base/"archive.tar.gz.sha256";side.write_text(sha(t)+"  archive.tar.gz\n")
    return t,side
def check(e,off=True,*,reject=None,bad_index=False,source=SOURCE,run=RUN):
    with tempfile.TemporaryDirectory() as d:
        base=Path(d);t,s=archive(e,base,bad_index=bad_index);dst=base/"extract";dst.mkdir()
        try:
            root,identity=intake(t,s,dst)
            if identity!={"tar_sha256":sha(t),"internal_files":1}:raise AssertionError("ARCHIVE_IDENTITY")
            loaded=json.loads((root/"session/evidence.json").read_text())
            got=verify_archive(loaded,REPO,source,run,off)
            if reject is not None:raise AssertionError("UNEXPECTED_PASS:"+reject)
            if got!=e["perf_runtime_manifest"]:raise AssertionError("ROUND_TRIP")
        except ValueError as exc:
            if reject is None or str(exc)!=reject:raise
            return str(exc)
        return "PASS"
def main():
    results={}
    for off in (True,False):
        mode="OFF" if off else "ON"
        for profile in (None,"ACCEPT"):results[mode+str(profile)]=check(evidence(profile,off),off)
        for profile in ("DEV","PRODUCT","FORENSIC"):results[mode+profile]=check(evidence(profile,off),off,reject="PERF_RUNTIME_PROFILE_NOT_ACCEPT")
    e=evidence()
    missing=copy.deepcopy(e);del missing["perf_runtime_manifest"]
    results["missing"]=check(missing,reject="PERF_RUNTIME_MANIFEST_MISSING")
    bad=copy.deepcopy(e);bad["perf_runtime_manifest"]["profile_contract"]["motion_authorization"]="YES"
    results["authority"]=check(bad,reject="PERF_RUNTIME_MANIFEST_DRIFT")
    bad=copy.deepcopy(e);bad["perf_runtime_manifest"]["profile_contract"]["profile_eligible"]=1
    results["type"]=check(bad,reject="PERF_RUNTIME_MANIFEST_DRIFT")
    bad=copy.deepcopy(e);bad["robot_sha256"]="b"*64
    results["runtime_hash"]=check(bad,reject="PERF_RUNTIME_MANIFEST_DRIFT")
    results["mode"]=check(e,False,reject="PERF_RUNTIME_MANIFEST_DRIFT")
    results["source"]=check(e,source="b"*40,reject="PERF_RUNTIME_IDENTITY")
    results["run"]=check(e,run=RUN+"-bad",reject="PERF_RUNTIME_IDENTITY")
    results["index"]=check(e,bad_index=True,reject="E_INTERNAL_SHA")
    print(json.dumps(dict(result="PERF05_MANIFEST_ARCHIVE_L1_PASS",scope="ACTUAL_ARCHIVE_IO_SYNTHETIC_METADATA_NOT_GAZEBO",source_sha=SOURCE,run_id=RUN,cases=results,case_count=len(results),owner_acceptance="HOLD",motion_authorization="NONE"),indent=2))
if __name__=="__main__":main()
