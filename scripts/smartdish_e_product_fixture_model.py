"""WSL2 integration-only checkpoint, no private model, no training or downloads."""
import argparse,hashlib,io,json,math
from pathlib import Path
from smartdish_e_product_owner_scope import FIXTURE_SCOPE,FIXTURE_VERSION,MODEL_SHA

def sha(data):return hashlib.sha256(data).hexdigest()
def make_model():
    import torch
    from torchvision.models import resnet18
    model=resnet18(weights=None)
    model.fc=torch.nn.Linear(model.fc.in_features,2)
    # Deliberately non-learned deterministic network. Every parameter/buffer is
    # zero except variance=1 and fixed classifier bias: UNSTABLE ~0.75.
    with torch.no_grad():
        for k,v in model.state_dict().items():
            v.fill_(1 if k.endswith("running_var") else 0)
        model.fc.bias[1]=math.log(3.)
    return model.eval()

def generate(path,report):
    import torch
    path,report=Path(path),Path(report)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:
        torch.save({"scope":FIXTURE_SCOPE,"version":FIXTURE_VERSION,"model_state_dict":make_model().state_dict()},f)
    data=path.read_bytes()
    receipt=dict(scope=FIXTURE_SCOPE,checkpoint_sha256=sha(data),bytes=len(data),model_version=FIXTURE_VERSION,
                 private_model_loaded=False,model_performance_pass=False,general_product_approved=False,test4_opened=False)
    with report.open("x") as f:json.dump(receipt,f,indent=2);f.write("\n")
    return receipt

def load_fixture(path,expected):
    import torch
    from PIL import Image,ImageOps
    import torchvision.transforms.functional as F
    from smartdish_ai.model_runtime import IMAGE_SIZE,MEAN,STD,LABELS
    data=Path(path).read_bytes()
    if sha(data)!=expected or expected==MODEL_SHA:raise ValueError("E_FIXTURE_SHA")
    obj=torch.load(io.BytesIO(data),map_location="cpu",weights_only=True)
    if set(obj)!={"scope","version","model_state_dict"} or obj["scope"]!=FIXTURE_SCOPE or obj["version"]!=FIXTURE_VERSION:
        raise ValueError("E_FIXTURE_SCOPE")
    model=make_model();wanted=model.state_dict();actual=obj["model_state_dict"]
    if set(wanted)!=set(actual) or any(wanted[k].dtype!=actual[k].dtype or not torch.equal(wanted[k],actual[k]) for k in wanted):
        raise ValueError("E_FIXTURE_NOT_GENERATED")
    model.load_state_dict(actual,strict=True)
    def predict(rgb,w,h):
        image=ImageOps.fit(Image.frombytes("RGB",(w,h),rgb),(IMAGE_SIZE,IMAGE_SIZE),method=Image.Resampling.BILINEAR)
        tensor=F.normalize(F.to_tensor(image),MEAN,STD).unsqueeze(0)
        with torch.inference_mode():scores=torch.softmax(model(tensor),dim=1)[0]
        confidence,idx=scores.max(dim=0)
        return LABELS[int(idx)],float(confidence)
    return predict,FIXTURE_VERSION

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    generate(a.out,a.report)
    print("E_LOCAL_SYNTHETIC_CHECKPOINT_GENERATED_NOT_TRAINED")
if __name__=="__main__":main()
