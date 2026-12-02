import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_owner_scope import fixture_receipt,model_receipt,check_identity,FIXTURE_VERSION,FIXTURE_SCOPE,MODEL_SHA

def test_fixture_distinct_from_private():
    d=dict(scope=FIXTURE_SCOPE,model_version=FIXTURE_VERSION,checkpoint_sha256="a"*64,private_model_loaded=False,synthetic_model_loaded=True,model_performance_pass=False,general_product_approved=False,test4_opened=False)
    assert fixture_receipt(d) and not model_receipt(d)
    assert not fixture_receipt(d|{"checkpoint_sha256":MODEL_SHA})
    assert not fixture_receipt(d|{"private_model_loaded":True})
    assert not fixture_receipt(d|{"model_performance_pass":True})

def test_distinct_explicit_consent():
    pin="a"*40;run="20261129T010000Z-1"
    env=dict(WSL_DISTRO_NAME="Ubuntu",DISPLAY=":0",SMARTDISH_E_OWNER_PRODUCT_RUN=run,SMARTDISH_E_SOURCE_SHA=pin,GZ_PARTITION="smartdish_a04_owner_"+run,SMARTDISH_E_OWNER_CONSENT="YES-E-INTEGRATION-TEST-GO",ROS_DOMAIN_ID="80",SMARTDISH_E_MODEL_MODE="fixture")
    check_identity(env,"microsoft",True,pin,run)
    with pytest.raises(RuntimeError):check_identity(env|{"SMARTDISH_E_OWNER_CONSENT":"YES-E-PRODUCT-GO"},"microsoft",True,pin,run)
    with pytest.raises(RuntimeError):check_identity(env|{"SMARTDISH_E_MODEL_MODE":"private"},"microsoft",True,pin,run)
