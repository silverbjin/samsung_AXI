import hashlib,io,json,sys,tarfile
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_diagnostic_bundle import collect
PIN="a"*40
def archive(path,files):
    path.parent.mkdir(parents=True,exist_ok=True)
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
