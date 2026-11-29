"""Collect only exact current invocation receipts, not newest-files globbing."""
import argparse, hashlib, json, os, re, shutil, stat, tarfile
from pathlib import Path

def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def read_receipt(text):
    return dict(line.split("=",1) for line in text.splitlines() if "=" in line)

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

def tar_text(path,name):
    with tarfile.open(path,"r:gz") as tf:
        matches=[m for m in tf.getmembers() if m.name.removeprefix("./")==name]
        if len(matches)!=1 or not matches[0].isreg() or matches[0].size>1024*1024:
            raise ValueError("ARCHIVE_RECEIPT_INVALID:"+name)
        return tf.extractfile(matches[0]).read().decode()

def collect(log,work,pin,home,exit_code,*,run_id=None,host=None):
    text=log.read_text(errors="replace");meta={"schema":1,"source_pin":pin,"child_exit":exit_code,
        "scope":"SYNTHETIC_INTEGRATION_DIAGNOSTICS_ONLY","run_id":run_id,"host":host,"archives":{},"missing":[],"missing_reasons":{},"errors":[]}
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
            info={"sha256":h,"basename":path.name}
            if label=="bootstrap":
                r=read_receipt(tar_text(path,"status.txt"))
                if r.get("bootstrap_pin")!=pin or r.get("owner_pin")!=pin or r.get("mode")!="--integration-test":
                    raise ValueError("BOOTSTRAP_PIN_OR_MODE_MISMATCH")
                if r.get("exit_code")!=str(exit_code):raise ValueError("BOOTSTRAP_EXIT_MISMATCH")
                if run_id and (r.get("run_id")!=run_id or path.name!=run_id+".tar.gz" or r.get("host")!=host):raise ValueError("BOOTSTRAP_RUN_HOST_MISMATCH")
                info["receipt"]=r
            if label=="owner":
                r=read_receipt(tar_text(path,"a04_live/runner_receipt.txt"))
                if r.get("source_sha")!=pin or r.get("mode")!="--integration-test" or tar_text(path,"a04_live/source_sha.txt").strip()!=pin:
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
                if exit_code==0 and (r.get("exit_code")!="0" or info.get("qa_verdict")!="E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS"):
                    raise ValueError("SUCCESS_WITHOUT_SYNTHETIC_QA_PASS")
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
    p=argparse.ArgumentParser();p.add_argument("--work",type=Path,required=True);p.add_argument("--pin",required=True);p.add_argument("--exit-code",type=int,required=True);p.add_argument("--home",type=Path,required=True);p.add_argument("--run-id",required=True);p.add_argument("--host",required=True);a=p.parse_args()
    if not re.fullmatch("[0-9a-f]{40}",a.pin):raise ValueError("PIN_REQUIRED")
    if not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",a.run_id) or a.work.name!=a.run_id:raise ValueError("RUN_ID_REQUIRED")
    meta=collect(a.work/"terminal.log",a.work,a.pin,a.home,a.exit_code,run_id=a.run_id,host=a.host)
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
