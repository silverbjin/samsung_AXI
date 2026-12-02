"""Collect only exact current invocation receipts, not newest-files globbing."""
import argparse, hashlib, json, os, re, shutil, stat, tarfile
from pathlib import Path,PurePosixPath

def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def read_receipt(text):
    result={}
    for line in text.splitlines():
        if "=" not in line:continue
        key,value=line.split("=",1)
        if key in result:raise ValueError("DUPLICATE_RECEIPT_KEY")
        result[key]=value
    return result

def unique_path(text,pattern):
    found=set(re.findall(pattern,text,re.M))
    if not found:return None
    if len(found)!=1:raise ValueError("AMBIGUOUS_RECEIPT")
    return Path(found.pop())

def regular_under(path,root):
    path=Path(path);root=Path(root).resolve()
    if not path.is_absolute() or path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError("INVALID_EVIDENCE_PATH")
    return path

def check_archive(path,root):
    path=regular_under(path,root)
    side=regular_under(Path(str(path)+".sha256"),root)
    actual=digest(path)
    if side.read_text().split()[0]!=actual:raise ValueError("ARCHIVE_SHA_MISMATCH")
    return path,side,actual

def verify_nested(path,label):
    """Inspect originals without extracting; stream all indexed regular members."""
    prefix="a04_live/" if label=="owner" else ""
    indexed={};members={};seen=set();total=0
    with tarfile.open(path,"r:gz") as tf:
        for m in tf:
            name=m.name.removeprefix("./")
            if name in ("",".","a04_live") and m.isdir():continue
            if (name.startswith("/") or "\\\\" in name or any(x in ("",".","..") for x in name.split("/")) or
                    name in seen or not (m.isfile() or m.isdir()) or m.issparse()):
                raise ValueError("NESTED_UNSAFE_MEMBER")
            seen.add(name)
            if label=="owner" and not name.startswith(prefix):raise ValueError("OWNER_ARCHIVE_ROOT")
            parts=PurePosixPath(name).parts;leaf=parts[-1].lower()
            if (PurePosixPath(leaf).suffix in (".pt",".pth",".ckpt",".safetensors",".onnx") or
                    leaf in (".env","credentials","credentials.json","token","token.json","id_rsa","id_ed25519") or
                    any(x.lower() in ("test4","dataset","datasets","weights") for x in parts)):
                raise ValueError("NESTED_PRIVATE_MEMBER_FORBIDDEN")
            if not m.isfile():continue
            total+=m.size
            if len(seen)>3000 or m.size>400_000_000 or total>1_000_000_000:raise ValueError("NESTED_ARCHIVE_LIMIT")
            rel=name.removeprefix(prefix)
            with tf.extractfile(m) as f:
                if rel=="SHA256SUMS":
                    if m.size>1024*1024:raise ValueError("NESTED_INDEX_LIMIT")
                    for line in f.read().decode().splitlines():
                        h,k=line.split("  ",1);k=k.removeprefix("./")
                        if not re.fullmatch("[0-9a-f]{64}",h) or k in indexed:raise ValueError("NESTED_INDEX_INVALID")
                        indexed[k]=h
                else:members[rel]=hashlib.file_digest(f,"sha256").hexdigest()
    if label in ("bootstrap","owner"):
        if not indexed or indexed!=members:raise ValueError("NESTED_INTERNAL_SHA_MISMATCH")
        return dict(internal_index="VERIFIED",files=len(members),uncompressed_bytes=total)
    # Original C installer is immutable, with outer digest and source receipt only.
    receipt=read_receipt(tar_text(path,"status.txt"))
    if receipt.get("C_V1_INSTALL_PIN")!="ea0de9ce0c5b9ee1c500421b9de0feea5f68cffc" or receipt.get("C_V1_INSTALL_EXIT_CODE") not in ("0","1","2","3","4","130","143"):
        raise ValueError("C_INSTALL_RECEIPT_INVALID")
    return dict(internal_index="NOT_EMITTED_BY_PINNED_C_INSTALLER",files=len(members),uncompressed_bytes=total)

def tar_text(path,name):
    with tarfile.open(path,"r:gz") as tf:
        matches=[m for m in tf.getmembers() if m.name.removeprefix("./")==name]
        if len(matches)!=1 or not matches[0].isreg() or matches[0].size>1024*1024:
            raise ValueError("ARCHIVE_RECEIPT_INVALID:"+name)
        return tf.extractfile(matches[0]).read().decode()

def collect(log,work,pin,home,exit_code,*,run_id=None,host=None,mode="--integration-test"):
    if mode not in ("--integration-test","--run"):raise ValueError("DIAGNOSTIC_MODE_INVALID")
    private=mode=="--run"
    expected_qa="E_INDEPENDENT_OWNER_PRODUCT_PHYSICAL_QA_PASS" if private else "E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS"
    text=log.read_text(errors="replace");meta={"schema":1,"source_pin":pin,"child_exit":exit_code,"mode":mode,
        "scope":"OWNER_PRIVATE_INTEGRATION_DIAGNOSTICS_REVIEW_REQUIRED" if private else "SYNTHETIC_INTEGRATION_DIAGNOSTICS_ONLY","run_id":run_id,"host":host,"archives":{},"missing":[],"missing_reasons":{},"errors":[]}
    home=Path(home)
    specs=[
        ("bootstrap",r"^E_BOOTSTRAP_EVIDENCE=(/[^\r\n]+)$",home/".local/state/smartdish-e-bootstrap"),
        ("owner",r"^E_OWNER_EVIDENCE=(/[^\r\n]+)$",home/".local/state/smartdish-e-product"/pin/"runs"),
        ("c_install",r"^C_V1_INSTALL_RESULT exit_code=\d+ archive=(/[^\r\n]+?) sidecar=/[^\r\n]+$",home/"smartdish_c_v1_venv_install_evidence")]
    for label,pattern,root in specs:
        try:
            path=unique_path(text,pattern)
            if path is None:
                meta["missing"].append(label);meta["missing_reasons"][label]="NO_CURRENT_INVOCATION_RECEIPT (may be not run, reused, or interrupted)";continue
            path,side,h=check_archive(path,root)
            info={"sha256":h,"basename":path.name,**verify_nested(path,label)}
            if label=="bootstrap":
                r=read_receipt(tar_text(path,"status.txt"))
                if r.get("bootstrap_pin")!=pin or r.get("owner_pin")!=pin or r.get("mode")!=mode:
                    raise ValueError("BOOTSTRAP_PIN_OR_MODE_MISMATCH")
                if r.get("exit_code")!=str(exit_code):raise ValueError("BOOTSTRAP_EXIT_MISMATCH")
                if run_id and (r.get("run_id")!=run_id or path.name!=run_id+".tar.gz" or r.get("host")!=host):raise ValueError("BOOTSTRAP_RUN_HOST_MISMATCH")
                info["receipt"]=r
            if label=="owner":
                r=read_receipt(tar_text(path,"a04_live/runner_receipt.txt"))
                if r.get("source_sha")!=pin or r.get("mode")!=mode or tar_text(path,"a04_live/source_sha.txt").strip()!=pin:
                    raise ValueError("OWNER_PIN_OR_MODE_MISMATCH")
                if run_id and (r.get("run_id")!=run_id or path.parent.name!=run_id or r.get("host")!=host):raise ValueError("OWNER_RUN_HOST_MISMATCH")
                info.update(run_id=path.parent.name,receipt=r)
            dest=work/label;dest.mkdir()
            shutil.copyfile(path,dest/path.name);shutil.copyfile(side,dest/side.name)
            meta["archives"][label]=info
            if label=="owner":
                qa_log=path.parent/"qa_console.log"
                if qa_log.exists():shutil.copyfile(regular_under(qa_log,root),dest/qa_log.name)
                qa=path.parent/"qa"/"e_independent_qa.json"
                if qa.exists():
                    qa=regular_under(qa,root);q=json.loads(qa.read_text())
                    if q.get("source_sha")!=pin or q.get("run_id")!=path.parent.name:
                        raise ValueError("QA_IDENTITY_MISMATCH")
                    shutil.copyfile(qa,dest/qa.name)
                    info["qa_verdict"]=q.get("verdict")
                if exit_code==0 and (r.get("exit_code")!="0" or info.get("qa_verdict")!=expected_qa):
                    raise ValueError("SUCCESS_WITHOUT_OWNER_QA_PASS" if private else "SUCCESS_WITHOUT_SYNTHETIC_QA_PASS")
        except (OSError,ValueError,KeyError,IndexError,tarfile.TarError) as exc:
            meta["errors"].append(label+":"+str(exc))
    if "owner" not in meta["archives"] and exit_code==0:
        meta["errors"].append("SUCCESS_WITHOUT_OWNER_ARCHIVE")
    if "bootstrap" not in meta["archives"] and exit_code==0:
        meta["errors"].append("SUCCESS_WITHOUT_BOOTSTRAP_ARCHIVE")
    meta["archive_status"]="INCOMPLETE" if meta["errors"] or ("bootstrap" not in meta["archives"] or "owner" not in meta["archives"]) else "PACKAGED"
    (work/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
    return meta

def main():
    p=argparse.ArgumentParser();p.add_argument("--work",type=Path,required=True);p.add_argument("--pin",required=True);p.add_argument("--exit-code",type=int,required=True);p.add_argument("--home",type=Path,required=True);p.add_argument("--run-id",required=True);p.add_argument("--host",required=True);p.add_argument("--mode",choices=("--integration-test","--run"),default="--integration-test");a=p.parse_args()
    if not re.fullmatch("[0-9a-f]{40}",a.pin):raise ValueError("PIN_REQUIRED")
    if not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",a.run_id) or a.work.name!=a.run_id:raise ValueError("RUN_ID_REQUIRED")
    meta=collect(a.work/"terminal.log",a.work,a.pin,a.home,a.exit_code,run_id=a.run_id,host=a.host,mode=a.mode)
    entries=sorted(x for x in a.work.rglob("*") if x.is_file())
    with (a.work/"SHA256SUMS").open("x") as f:
        for x in entries:f.write(digest(x)+"  "+str(x.relative_to(a.work))+"\n")
    archive=a.work.with_suffix(".tar.gz");tmp=Path(str(archive)+".tmp")
    with tarfile.open(tmp,"x:gz") as tf:
        for x in sorted(a.work.rglob("*")):
            if x.is_file() and not x.is_symlink():tf.add(x,arcname="smartdish_diagnostics/"+str(x.relative_to(a.work)),recursive=False)
    os.replace(tmp,archive)
    Path(str(archive)+".sha256").write_text(digest(archive)+"  "+archive.name+"\n")
    print("E_UNIFIED_DIAGNOSTICS="+str(archive))
    print("E_UNIFIED_DIAGNOSTICS_SHA256="+str(archive)+".sha256")
    if meta["archive_status"]!="PACKAGED":print("E_UNIFIED_DIAGNOSTICS_INCOMPLETE");return 2
    print("E_UNIFIED_DIAGNOSTICS_PACKAGED")
    return 0
if __name__=="__main__":raise SystemExit(main())
