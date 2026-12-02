import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_owner_scope import check_ci_fixture_identity,ci_fixture_receipt,fixture_receipt,model_receipt,CI_FIXTURE_SCOPE,FIXTURE_VERSION,MODEL_SHA
PIN="a"*40
ENV=dict(CI="true",GITHUB_ACTIONS="true",SMARTDISH_E_CI_SYNTHETIC_L2="1",GITHUB_SHA=PIN,GITHUB_RUN_ID="123",GZ_PARTITION="smartdish_a04_e_123",ROS_DOMAIN_ID="193")
def test_ci_synthetic_scope():
    check_ci_fixture_identity(ENV,"linux",True,PIN,"123")
    for delta in ({"CI":"false"},{"WSL_DISTRO_NAME":"Ubuntu"},{"SMARTDISH_E_MODEL_MODE":"fixture"},{"SMARTDISH_E_OWNER_CONSENT":"YES-E-PRODUCT-GO"},{"GITHUB_SHA":"b"*40},{"GITHUB_RUN_ID":"456"},{"SMARTDISH_E_CI_SYNTHETIC_L2":"0"}):
        with pytest.raises(RuntimeError):check_ci_fixture_identity(ENV|delta,"linux",True,PIN,"123")
    with pytest.raises(RuntimeError):check_ci_fixture_identity(ENV,"microsoft",True,PIN,"123")
    with pytest.raises(RuntimeError):check_ci_fixture_identity(ENV,"linux",False,PIN,"123")
def test_ci_receipt_not_owner():
    d=dict(scope=CI_FIXTURE_SCOPE,model_version=FIXTURE_VERSION,checkpoint_sha256="c"*64,private_model_loaded=False,synthetic_model_loaded=True,model_performance_pass=False,general_product_approved=False,test4_opened=False)
    assert ci_fixture_receipt(d) and not fixture_receipt(d) and not model_receipt(d)
    assert not ci_fixture_receipt(d|{"checkpoint_sha256":MODEL_SHA})
    assert not ci_fixture_receipt(d|{"private_model_loaded":True})
