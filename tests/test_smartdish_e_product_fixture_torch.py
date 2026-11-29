"""Real CPU torch smoke, synthetic only; no ROS or WSL2 claim."""
import sys,json,hashlib,math
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_ai")]
from smartdish_e_product_fixture_model import generate,load_fixture
from smartdish_e_product_owner_scope import FIXTURE_VERSION,MODEL_SHA
from smartdish_ai.model_runtime import load_predictor
def test_real_cpu_fixture(tmp_path):
    import torch,torchvision,numpy,PIL
    assert (torch.__version__,torchvision.__version__,numpy.__version__,PIL.__version__)==("2.5.1+cpu","0.20.1+cpu","1.26.4","10.2.0")
    assert torch.version.cuda is None
    torch.set_num_threads(2)
    path=tmp_path/"fixture.pt";r=generate(path,tmp_path/"receipt.json")
    assert r["checkpoint_sha256"]==hashlib.sha256(path.read_bytes()).hexdigest()!=MODEL_SHA
    assert not r["private_model_loaded"] and not r["model_performance_pass"]
    predictor,version=load_fixture(path,r["checkpoint_sha256"])
    assert version==FIXTURE_VERSION
    for rgb in (bytes(640*480*3),bytes([255])*640*480*3):
        status,confidence=predictor(rgb,640,480)
        assert status=="UNSTABLE" and math.isclose(confidence,.75,abs_tol=1e-5)
    with pytest.raises(ValueError):load_fixture(path,"0"*64)
    # Existing real owner SHA gate must refuse synthetic bytes before torch load.
    with pytest.raises(PermissionError):load_predictor(path,owner_gazebo_integration=True)
    with pytest.raises(PermissionError):load_predictor(path)
