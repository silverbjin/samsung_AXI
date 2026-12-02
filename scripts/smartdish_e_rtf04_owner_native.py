"""Owner OFF native recorder admission and post-session evidence custody.
Read-only observation, no motion or release authority. Default disabled.
"""
import argparse,hashlib,json,os,re,subprocess,tempfile
from pathlib import Path
from smartdish_e_rtf80_manifest import compile_fixture
from smartdish_e_rtf80_spool import sha,records,need,MAX_TOTAL
from smartdish_e_rtf80_product_spool import finalize
from smartdish_e_arch_observation import CanonicalRowEncoder
FLAG="SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER"
CI_FLAG="SMARTDISH_E_RTF04_CI_NATIVE_RECORDER"
CI_SCOPE="CI_OFF_NATIVE_RAW_SPOOL_CANDIDATE"
SCOPE="OWNER_NATIVE_RAW_SPOOL_CANDIDATE"
BINARY="rtf04_native_protocol"
CHUNK=128*1024*1024
FILES=("tests/rtf80_native_spool/recorder_core.hpp","tests/rtf80_native_spool/product_protocol.cpp",
       "tests/rtf80_native_spool/CMakeLists.txt","scripts/smartdish_e_rtf04_owner_native.py",
       "scripts/smartdish_e_rtf80_native_lifecycle.py","scripts/smartdish_e_rtf80_product_spool.py",
       "scripts/smartdish_e_arch_session_shadow.py","scripts/smartdish_e_product_owner_once.sh","scripts/smartdish_e_ci_synthetic_l2.sh")
def js(p):return json.loads(Path(p).read_text())
def save(p,row):
    with Path(p).open("x") as f:
        json.dump(row,f,indent=2,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
def requested(env):
    value=env.get(FLAG,"0");need(value in ("0","1"),"RTF04_OWNER_FLAG");return value=="1"
def ci_requested(env):
    value=env.get(CI_FLAG,"0");need(value in ("0","1"),"RTF04_CI_FLAG");return value=="1"
def expected(root,repo,source,run,*,ci=False):
    root=Path(root);repo=Path(repo);b=root/"native_recorder"/BINARY
    need(b.is_file() and not b.is_symlink() and 0<b.stat().st_size<=20_000_000,"RTF04_BINARY")
    return dict(scope=CI_SCOPE if ci else SCOPE,source_sha=source,run_id=run,mode="off",binary_sha256=sha(b),
                source_files={p:sha(repo/p) for p in FILES},packages_sha256=sha(root/("ci_fixture_packages.tsv" if ci else "owner_packages.tsv")),motion_authorization="NONE")
def exact_root(root,source,run):
    need(Path(root).resolve()==(Path.home()/".local/state/smartdish-e-product"/source/"runs"/run/"a04_live").resolve(),"RTF04_OWNER_ROOT")
def admit(root,repo,source,run,owner_observation,rows):
    from smartdish_e_perf_owner_admission import require_candidate
    from smartdish_e_arch_owner_observation import expected_receipt
    need(requested(os.environ) and owner_observation==expected_receipt(source,run,"off") and os.environ.get("SMARTDISH_E_RTF80_MEASURE")=="1","RTF04_OWNER_ADMISSION")
    require_candidate(dict(pin=source,run_id=run,off=True,fixture=False),product=True)
    exact_root(root,source,run);compile_fixture(rows)
    root=Path(root);m=expected(root,repo,source,run);b=root/"native_recorder"/BINARY
    need(os.access(b,os.X_OK),"RTF04_BINARY_EXECUTABLE")
    save(root/"native_recorder/manifest.json",m)
    return b
def check_ci(env,source,run,*,container,session):
    from smartdish_e_product_mode import off_ci
    off_ci(env,container=container)
    need(ci_requested(env) and not requested(env) and not env.get("SMARTDISH_RTF04_PROTOCOL_FIXTURE") and not env.get("SMARTDISH_E_OWNER_CONSENT") and re.fullmatch("[0-9a-f]{40}",source) is not None and re.fullmatch("[0-9]+",run) is not None and env.get("GITHUB_SHA")==source and env.get("GITHUB_RUN_ID")==run and env.get("GZ_PARTITION")=="smartdish_a04_e_"+run+"_off","RTF04_CI_SCOPE")
    need(all(env.get(k)=="1" for k in ("SMARTDISH_E_ARCH_LIVE_SHADOW","SMARTDISH_E_ARCH_SAFETY_SHADOW","SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW","SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE","SMARTDISH_E_ARCH_CONTACT_NATIVE")),"RTF04_CI_FLAGS")
    if session:need(env.get("SMARTDISH_E_SESSION_TOKEN")=="smartdish-e-"+run+"-"+env.get("GITHUB_RUN_ATTEMPT","1"),"RTF04_CI_TOKEN")
def exact_ci_root(root,source,run,*,session):
    check_ci(os.environ,source,run,container=Path("/.dockerenv").is_file(),session=session)
    need(Path(root).resolve()==(Path(os.environ["GITHUB_WORKSPACE"])/"generated/a04_live").resolve(),"RTF04_CI_ROOT")
def admit_ci(root,repo,source,run,rows):
    exact_ci_root(root,source,run,session=True);compile_fixture(rows)
    root=Path(root);m=expected(root,repo,source,run,ci=True);b=root/"native_recorder"/BINARY
    need(os.access(b,os.X_OK),"RTF04_BINARY_EXECUTABLE")
    save(root/"native_recorder/manifest.json",m)
    return b
def verify(root,repo,source,run,*,ci=False):
    m=js(Path(root)/"native_recorder/manifest.json")
    need(m==expected(root,repo,source,run,ci=ci),"RTF04_BINARY_CUSTODY")
    return m
def split_spool(raw,expected_sha,*,chunk=CHUNK):
    raw=Path(raw);p=raw/"raw.spool";dst=raw/"spool_parts";tmp=raw/"spool_parts.tmp"
    need(type(chunk) is int and 0<chunk<=CHUNK and p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=MAX_TOTAL and sha(p)==expected_sha and not dst.exists() and not tmp.exists(),"RTF04_SPLIT_SOURCE")
    tmp.mkdir();pieces=[];h=hashlib.sha256();total=0
    with p.open("rb") as f:
        while True:
            b=f.read(chunk)
            if not b:break
            name=f"part-{len(pieces):04d}.bin";h.update(b);total+=len(b)
            with (tmp/name).open("xb") as o:o.write(b);o.flush();os.fsync(o.fileno())
            pieces.append(dict(file=name,size=len(b),sha256=hashlib.sha256(b).hexdigest()))
    need(h.hexdigest()==expected_sha and sha(p)==expected_sha,"RTF04_SPLIT_DRIFT")
    index=dict(scope="LOSSLESS_NATIVE_SPOOL_PARTS",spool_sha256=expected_sha,total_bytes=total,chunk_bytes=chunk,pieces=pieces)
    save(tmp/"manifest.json",index)
    os.rename(tmp,dst)
    # Verify the actual on-disk chunks before removing the redundant unsplit
    # file. Exact original bytes remain in ordered, independently hashed parts.
    with tempfile.TemporaryFile() as joined:join_parts(raw,expected_sha,joined,allow_unsplit=True)
    p.unlink()
    return index
def join_parts(raw,expected_sha,out,*,allow_unsplit=False):
    raw=Path(raw);dst=raw/"spool_parts";m=js(dst/"manifest.json")
    need(allow_unsplit or not (raw/"raw.spool").exists(),"RTF04_REDUNDANT_UNSPLIT")
    need(m["scope"]=="LOSSLESS_NATIVE_SPOOL_PARTS" and m["spool_sha256"]==expected_sha and type(m["chunk_bytes"]) is int and 0<m["chunk_bytes"]<=CHUNK and 0<m["total_bytes"]<=MAX_TOTAL,"RTF04_PARTS_ID")
    pieces=m["pieces"];need(isinstance(pieces,list) and 0<len(pieces)<=3000,"RTF04_PARTS_COUNT")
    need({p.name for p in dst.iterdir()}=={"manifest.json",*(f"part-{i:04d}.bin" for i in range(len(pieces)))},"RTF04_PARTS_SET")
    h=hashlib.sha256();total=0
    for i,x in enumerate(pieces):
        name=f"part-{i:04d}.bin";p=dst/name
        need(x["file"]==name and p.is_file() and not p.is_symlink() and type(x["size"]) is int and 0<x["size"]<=m["chunk_bytes"] and (i==len(pieces)-1 or x["size"]==m["chunk_bytes"]) and p.stat().st_size==x["size"],"RTF04_PART_SIZE")
        b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==x["sha256"],"RTF04_PART_HASH")
        total+=len(b);need(total<=MAX_TOTAL,"RTF04_PART_TOTAL");h.update(b);out.write(b)
    need(total==m["total_bytes"] and h.hexdigest()==expected_sha,"RTF04_PARTS_HASH")
    return m
def clean_children(root,source,run):
    root=Path(root);p=js(root/"session/architecture_shadow/processes.json");s=js(root/"supervisor.json")
    need(p["source_sha"]==source and p["run_id"]==run and p["motion_authorization"]=="NONE" and not p["errors"] and set(p["children"])=={"recorder","tf"} and all(x["early_exit"] is None and x["forced"] is False and x["exit"]==0 for x in p["children"].values()),"RTF04_CHILD_CLEAN")
    need(s["process_exit"]==0 and s["reason"] is None and s["cleanup"]["clean"] is True and not s["cleanup"]["remaining"],"RTF04_SUPERVISOR_CLEAN")
def post_session(root,repo,source,run,*,ci=False):
    if ci:
        exact_ci_root(root,source,run,session=False)
        need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True,timeout=10).strip()==source,"RTF04_CI_SOURCE")
    else:
        from smartdish_e_product_owner_scope import require_owner
        need(requested(os.environ) and os.environ.get("SMARTDISH_E_MODEL_MODE")=="off","RTF04_POST_SCOPE")
        require_owner(source,run);exact_root(root,source,run)
    verify(root,repo,source,run,ci=ci);clean_children(root,source,run)
    a=Path(root)/"session/architecture_shadow";raw=a/"raw";rows=js(a/"manifest.json")
    result=finalize(raw,rows,source,run,child_exit=0,forced=False,scope=CI_SCOPE if ci else SCOPE)
    parts=split_spool(raw,result["native_spool_sha256"])
    from smartdish_e_rtf05_runtime import finish
    finish(root,source,run,ci=ci)
    return dict(scope=CI_SCOPE if ci else SCOPE,source_sha=source,run_id=run,parts=len(parts["pieces"]),spool_sha256=parts["spool_sha256"],motion_authorization="NONE")
def preserve_ci_red(root,repo,source,run):
    """Lossless custody ONLY for a sealed failed CI capture; no finalization."""
    exact_ci_root(root,source,run,session=False)
    root=Path(root);raw=root/"session/architecture_shadow/raw"
    need(not (raw/"receipt.json").exists() and not (raw/"raw_dds.jsonl.gz").exists(),"RTF04_RED_CANONICAL_EXISTS")
    verify(root,repo,source,run,ci=True)
    n=js(raw/"native_receipt.json");p=js(root/"session/architecture_shadow/processes.json");s=js(root/"supervisor.json")
    need(s["process_exit"]!=0 and s["cleanup"]["clean"] is True and not s["cleanup"]["remaining"],"RTF04_RED_SCOPE")
    need(p["source_sha"]==source and p["run_id"]==run and not p["errors"] and p["children"]["recorder"]["exit"]==0 and p["children"]["recorder"]["forced"] is False,"RTF04_RED_CHILD")
    need(n["scope"]==CI_SCOPE and n["source_sha"]==source and n["run_id"]==run and n["motion_authorization"]=="NONE" and n["complete"] is True and n["writer_stopped"] is True and n["received"]==n["written"]>0 and n["dropped"]==0,"RTF04_RED_RECEIPT")
    parts=split_spool(raw,n["spool_sha256"])
    result=dict(scope="FAILED_CI_CAPTURE_CUSTODY_ONLY",source_sha=source,run_id=run,parts=len(parts["pieces"]),spool_sha256=parts["spool_sha256"],motion_authorization="NONE",product_pass=False)
    save(raw/"red_custody.json",result);return result
def audit(root,repo,source,run,mode,*,ci=False):
    root=Path(root);raw=root/"session/architecture_shadow/raw"
    declared=(root/"native_recorder/manifest.json").exists()
    if not declared:
        need(not any((raw/x).exists() for x in ("native_receipt.json","raw.spool","spool_parts")) and not (root/"native_recorder").exists(),"RTF04_UNDECLARED_NATIVE")
        return None
    need(mode=="off","RTF04_ARCHIVE_OFF_ONLY");verify(root,repo,source,run,ci=ci);clean_children(root,source,run)
    n=js(raw/"native_receipt.json");r=js(raw/"receipt.json")
    need(n["scope"]==(CI_SCOPE if ci else SCOPE) and n["source_sha"]==r["source_sha"]==source and n["run_id"]==r["run_id"]==run and n["motion_authorization"]=="NONE" and n["complete"] is True and n["writer_stopped"] is True and n["dropped"]==r["dropped"]==0 and n["received"]==n["written"]==r["received"]==r["written"] and n["spool_sha256"]==r["native_spool_sha256"],"RTF04_ARCHIVE_RECEIPT")
    with tempfile.TemporaryFile() as fp:
        m=join_parts(raw,n["spool_sha256"],fp);fp.seek(0);h=hashlib.sha256();enc=CanonicalRowEncoder()
        for row in records(fp,n["written"]):h.update(enc.encode(*row))
    need(h.hexdigest()==r["raw_sha256"],"RTF04_ARCHIVE_CDR_PARITY")
    return dict(scope=CI_SCOPE if ci else SCOPE,source_sha=source,run_id=run,parts=len(m["pieces"]),spool_sha256=n["spool_sha256"],result="RTF04_NATIVE_ARCHIVE_PARITY_PASS",motion_authorization="NONE")
def main():
    a=argparse.ArgumentParser()
    for k in ("root","repo","source-sha","run-id"):a.add_argument("--"+k,required=True)
    a.add_argument("--ci-off",action="store_true")
    p=a.parse_args();print(json.dumps(post_session(p.root,p.repo,p.source_sha,p.run_id,ci=p.ci_off)))
if __name__=="__main__":main()
