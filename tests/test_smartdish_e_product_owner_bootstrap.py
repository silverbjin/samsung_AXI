"""L0 filesystem fixtures only. Never use actual private model or install host packages."""
import hashlib,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_owner_model_import import install,verify

@pytest.fixture
def sample(tmp_path):
    data=b"synthetic fixture NOT a model"
    p=tmp_path/"source.pt";p.write_bytes(data)
    return p,hashlib.sha256(data).hexdigest(),len(data)

def test_import_valid_once_and_preserve_existing(tmp_path,sample):
    src,h,n=sample;dest=tmp_path/"private"/"model.pt"
    assert install(src,dest,expected=h,size=n)=="IMPORTED"
    assert verify(dest,h,n) and dest.stat().st_mode&0o777==0o600
    src.unlink()
    assert install(src,dest,expected=h,size=n)=="REUSED"

def test_wrong_source_leaves_no_destination(tmp_path,sample):
    src,h,n=sample;dest=tmp_path/"private"/"model.pt";src.write_bytes(b"bad")
    with pytest.raises(ValueError):install(src,dest,expected=h,size=n)
    assert not dest.exists() and not list(dest.parent.iterdir())

def test_existing_wrong_file_preserved(tmp_path,sample):
    src,h,n=sample;dest=tmp_path/"model.pt";dest.write_bytes(b"wrong")
    with pytest.raises(ValueError):install(src,dest,expected=h,size=n)
    assert dest.read_bytes()==b"wrong"

def test_symlink_rejected(tmp_path,sample):
    src,h,n=sample;link=tmp_path/"link.pt";link.symlink_to(src)
    with pytest.raises(ValueError):install(link,tmp_path/"new.pt",expected=h,size=n)
    with pytest.raises(ValueError):install(src,link,expected=h,size=n)

def test_same_length_wrong_digest_rejected(tmp_path,sample):
    src,h,n=sample;src.write_bytes(b"x"*n);dest=tmp_path/"private"/"model.pt"
    with pytest.raises(ValueError):install(src,dest,expected=h,size=n)
    assert not dest.exists()

def test_runner_reuses_exact_pins_and_does_not_train():
    script=(Path(__file__).resolve().parents[1]/"scripts/smartdish_e_product_owner_bootstrap.sh").read_text()
    assert 'OWNER_PIN="$BOOT_PIN"' in script and 'RUNTIME_PIN="$BOOT_PIN"' in script
    assert "103d13be6edd99e6367eec382adc93d95a9b1a39" not in script
    assert 'fetch "$BOOT_PIN" smartdish_e_product_owner_once.sh' in script
    assert 'E_BOOTSTRAP_EXPLICIT_OWNER_RELEASE_PIN_REQUIRED' in script
    assert "C_PIN=ea0de9ce0c5b9ee1c500421b9de0feea5f68cffc" in script
    assert "--with-weights" not in script and "p2_frozen_owner" not in script
    assert "YES-E-INSTALL-DEPS" in script and "E_BOOTSTRAP_SOFTWARE_RENDERER_BLOCKED" in script

@pytest.mark.parametrize("mode", ["--run","--preflight"])
@pytest.mark.parametrize("release", ["", "b"*40])
def test_private_pin_mismatch_rejected_before_platform(mode,release):
    import os,subprocess
    script=Path(__file__).resolve().parents[1]/"scripts/smartdish_e_product_owner_bootstrap.sh"
    result=subprocess.run(["bash",str(script),mode],env={**os.environ,
        "SMARTDISH_E_BOOTSTRAP_SHA":"a"*40,"SMARTDISH_E_OWNER_RELEASE_SHA":release},
        capture_output=True,text=True)
    assert result.returncode==2
    assert "E_BOOTSTRAP_EXPLICIT_OWNER_RELEASE_PIN_REQUIRED" in result.stdout
