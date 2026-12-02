import hashlib,io,json,sys,tarfile
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_diagnostic_bundle import collect
PIN="a"*40
def archive(path,files,*,index=True):
    path.parent.mkdir(parents=True,exist_ok=True)
    files=dict(files)
    if index:
        prefix="a04_live/" if any(n.startswith("a04_live/") for n in files) else ""
        files[prefix+"SHA256SUMS"]="".join(hashlib.sha256(v.encode()).hexdigest()+"  ./"+n.removeprefix(prefix).removeprefix("./")+"\n" for n,v in sorted(files.items()))
    with tarfile.open(path,"w:gz") as t:
        for name,text in files.items():
            data=text.encode();info=tarfile.TarInfo(name);info.size=len(data);t.addfile(info,io.BytesIO(data))
    Path(str(path)+".sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest()+"  "+path.name+"\n")
    return path
def inputs(tmp,pin=PIN):
    home=tmp/"home";work=tmp/"out";work.mkdir()
    b=archive(home/".local/state/smartdish-e-bootstrap"/"now.tar.gz",{"./status.txt":f"bootstrap_pin={pin}\nowner_pin={pin}\nmode=--integration-test\nexit_code=1\n"})
    a=archive(home/".local/state/smartdish-e-product"/PIN/"runs"/"new"/"a04-live.tar.gz",{"a04_live/runner_receipt.txt":f"source_sha={PIN}\nmode=--integration-test\nexit_code=1\n","a04_live/source_sha.txt":PIN})
    log=work/"terminal.log";log.write_text(f"E_OWNER_EVIDENCE={a}\nE_BOOTSTRAP_EVIDENCE={b}\n")
    return home,work,log,b,a
def test_same_invocation_only(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    r=collect(l,w,PIN,h,1)
    assert set(r["archives"])=={"bootstrap","owner"} and not r["errors"]
    assert r["archives"]["owner"]["run_id"]=="new"
    assert (w/"owner"/a.name).read_bytes()==a.read_bytes()
def test_reject_mixed_pin(tmp_path):
    h,w,l,b,a=inputs(tmp_path,"b"*40)
    r=collect(l,w,PIN,h,1)
    assert "bootstrap" not in r["archives"] and r["errors"]
def test_reject_corrupt_archive(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    a.write_bytes(b"corrupt")
    r=collect(l,w,PIN,h,1)
    assert "owner" not in r["archives"] and r["errors"]
def test_missing_success_is_error(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    l.write_text("no receipts\n")
    r=collect(l,w,PIN,h,0)
    assert r["errors"] and set(r["missing"])=={"owner","bootstrap","c_install"}

def test_shared_run_host_mismatch_rejected(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    r=collect(l,w,PIN,h,1,run_id="20261129T000000Z-1",host="HOST")
    assert not r["archives"] and len(r["errors"])==2
def test_shared_run_host_matched(tmp_path):
    h=tmp_path/"home";w=tmp_path/"out";w.mkdir();run="20261129T000000Z-1";host="HOST"
    b=archive(h/".local/state/smartdish-e-bootstrap"/(run+".tar.gz"),{"status.txt":f"bootstrap_pin={PIN}\nowner_pin={PIN}\nmode=--integration-test\nexit_code=1\nrun_id={run}\nhost={host}\n"})
    a=archive(h/".local/state/smartdish-e-product"/PIN/"runs"/run/"a04-live.tar.gz",{"a04_live/runner_receipt.txt":f"source_sha={PIN}\nmode=--integration-test\nexit_code=1\nrun_id={run}\nhost={host}\n","a04_live/source_sha.txt":PIN})
    l=w/"terminal.log";l.write_text(f"E_OWNER_EVIDENCE={a}\nE_BOOTSTRAP_EVIDENCE={b}\n")
    r=collect(l,w,PIN,h,1,run_id=run,host=host)
    assert set(r["archives"])=={"bootstrap","owner"} and r["archive_status"]=="PACKAGED"

def test_early_failure_creates_archive_without_downloading(tmp_path):
    import os,subprocess
    script=Path(__file__).resolve().parents[1]/"scripts/smartdish_e_product_diagnostic_once.sh"
    env=dict(os.environ,HOME=str(tmp_path),SMARTDISH_E_DIAGNOSTIC_SHA="not-a-pin")
    result=subprocess.run(["bash",str(script)],env=env,capture_output=True,text=True,timeout=15)
    assert result.returncode==2 and "E_UNIFIED_DIAGNOSTICS_INCOMPLETE" in result.stdout
    path=Path(next(x.split("=",1)[1] for x in result.stdout.splitlines() if x.startswith("E_UNIFIED_DIAGNOSTICS=")))
    assert hashlib.sha256(path.read_bytes()).hexdigest()==Path(str(path)+".sha256").read_text().split()[0]
    with tarfile.open(path) as f:
        assert json.load(f.extractfile("./fallback_manifest.json"))["archive_status"]=="INCOMPLETE"
        assert b"E_DIAGNOSTIC_PIN_AND_TTY_REQUIRED" in f.extractfile("./terminal.log").read()
def test_success_requires_actual_synthetic_qa(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    b=archive(b,{"status.txt":f"bootstrap_pin={PIN}\nowner_pin={PIN}\nmode=--integration-test\nexit_code=0\n"})
    a=archive(a,{"a04_live/runner_receipt.txt":f"source_sha={PIN}\nmode=--integration-test\nexit_code=0\n","a04_live/source_sha.txt":PIN})
    r=collect(l,w,PIN,h,0)
    assert "owner:SUCCESS_WITHOUT_SYNTHETIC_QA_PASS" in r["errors"]

def test_valid_outer_digest_cannot_hide_wrong_internal_hash(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    a=archive(a,{"a04_live/runner_receipt.txt":f"source_sha={PIN}\nmode=--integration-test\nexit_code=1\n","a04_live/source_sha.txt":PIN,
        "a04_live/SHA256SUMS":"0"*64+"  ./source_sha.txt\n"},index=False)
    r=collect(l,w,PIN,h,1)
    assert "owner:NESTED_INTERNAL_SHA_MISMATCH" in r["errors"] and "owner" not in r["archives"]
def test_private_payload_is_not_bundled(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    a=archive(a,{"a04_live/source_sha.txt":PIN,"a04_live/fixture.pt":"dummy"})
    r=collect(l,w,PIN,h,1)
    assert "owner:NESTED_PRIVATE_MEMBER_FORBIDDEN" in r["errors"] and "owner" not in r["archives"]
def test_traversal_member_not_bundled(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    a=archive(a,{"a04_live/../escape":"dummy"})
    r=collect(l,w,PIN,h,1)
    assert "owner:NESTED_UNSAFE_MEMBER" in r["errors"] and "owner" not in r["archives"]

def test_private_diagnostics_mode_rejects_synthetic_receipts(tmp_path):
    h,w,l,b,a=inputs(tmp_path)
    r=collect(l,w,PIN,h,1,mode="--run")
    assert r["mode"]=="--run" and not r["archives"]
    assert set(r["errors"])=={"bootstrap:BOOTSTRAP_PIN_OR_MODE_MISMATCH","owner:OWNER_PIN_OR_MODE_MISMATCH"}

def private_inputs(tmp_path,qa_verdict):
    h,w,l,b,a=inputs(tmp_path)
    b=archive(b,{"status.txt":f"bootstrap_pin={PIN}\nowner_pin={PIN}\nmode=--run\nexit_code=0\n"})
    a=archive(a,{"a04_live/runner_receipt.txt":f"source_sha={PIN}\nmode=--run\nexit_code=0\n","a04_live/source_sha.txt":PIN})
    qa=a.parent/"qa";qa.mkdir();(qa/"e_independent_qa.json").write_text(json.dumps(dict(source_sha=PIN,run_id="new",verdict=qa_verdict)))
    return h,w,l,b,a

def test_private_bundle_requires_private_qa(tmp_path):
    h,w,l,b,a=private_inputs(tmp_path,"E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS")
    r=collect(l,w,PIN,h,0,mode="--run")
    assert "owner:SUCCESS_WITHOUT_OWNER_QA_PASS" in r["errors"] and r["archive_status"]=="INCOMPLETE"

def test_private_bundle_only_candidate_never_model_release(tmp_path):
    h,w,l,b,a=private_inputs(tmp_path,"E_INDEPENDENT_OWNER_PRODUCT_PHYSICAL_QA_PASS")
    r=collect(l,w,PIN,h,0,mode="--run")
    assert not r["errors"] and r["archive_status"]=="PACKAGED"
    assert r["scope"]=="OWNER_PRIVATE_INTEGRATION_DIAGNOSTICS_REVIEW_REQUIRED"
    assert not any(x.suffix==".pt" for x in w.rglob("*"))

def test_private_early_failure_preserves_archive_without_download(tmp_path):
    import os,subprocess
    script=Path(__file__).resolve().parents[1]/"scripts/smartdish_e_product_diagnostic_once.sh"
    env=dict(os.environ,HOME=str(tmp_path),SMARTDISH_E_DIAGNOSTIC_SHA=PIN,SMARTDISH_E_OWNER_RELEASE_SHA="b"*40)
    result=subprocess.run(["bash",str(script),"--run"],env=env,capture_output=True,text=True,timeout=15)
    assert result.returncode==2 and "E_DIAGNOSTIC_PRIVATE_RELEASE_PIN_REQUIRED" in result.stdout
    path=Path(next(x.split("=",1)[1] for x in result.stdout.splitlines() if x.startswith("E_UNIFIED_DIAGNOSTICS=")))
    assert hashlib.sha256(path.read_bytes()).hexdigest()==Path(str(path)+".sha256").read_text().split()[0]
    with tarfile.open(path) as f:
        assert b"mode=--run" in f.extractfile("./wrapper_status.txt").read()
        assert json.load(f.extractfile("./fallback_manifest.json"))["archive_status"]=="INCOMPLETE"
