"""A-PROD-03 backend geometry, named IDs and relative pose (L0 fixtures)."""
import math
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"src/smartdish_robot"))
from s6_scene import fixture_sdf
from smartdish_robot.product_gazebo_backend import (
    build_dish_sdf, parse_scene_models, relative_xyz, DISH_NAMES,
)
from smartdish_robot.product_contract import ContractError

def test_dynamic_dishes_reuse_s6_visuals():
    fixture=ET.fromstring(fixture_sdf()).find("model")
    for i,name in enumerate(DISH_NAMES):
        model=ET.fromstring(build_dish_sdf(fixture,i,(1.,2.,.5+i*.037),0.)).find("model")
        assert model.attrib["name"]==name
        assert model.findtext("static")=="false"
        assert model.findtext("link/gravity")=="true"
        assert float(model.findtext("link/inertial/mass"))==.22
        assert len(model.findall("link/visual"))==2
        assert float(model.findtext("link/collision/geometry/cylinder/radius"))==.245
        assert model.findtext("plugin/topic")=="/smartdish/product/gz_pose/"+name
        assert model.find("joint") is None
        for v in model.findall("link/visual"):
            original=fixture.find(f"./link/visual[@name='{v.attrib['name']}']")
            assert ET.tostring(v.find("geometry"))==ET.tostring(original.find("geometry"))

def test_scene_model_identity_not_link_id_or_index():
    sample='''name: "restaurant"
model {
  id: 31
  name: "table_3"
  link {
    id: 99
    name: "body"
  }
}
model {
  name: "waffle_pi"
  id: 41
}
'''
    assert parse_scene_models(sample)=={"table_3":31,"waffle_pi":41}
    with pytest.raises(ContractError):parse_scene_models(sample.replace("id: 41","id: 31"))
    with pytest.raises(ContractError):parse_scene_models(sample[:-2])

def test_inverse_quaternion_relative_pose():
    q=(0,0,math.sin(math.pi/4),math.cos(math.pi/4))
    assert relative_xyz((1,2,3),q,(1,3,3.5))==pytest.approx((1,0,.5))
    with pytest.raises(ContractError):relative_xyz((1,2,3),(0,0,0,0),(1,3,3.5))

# R4: actual R3 CLI failure was exit=0, stdout empty, stderr timeout.
def test_scene_read_only_timeout_recovery(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from smartdish_robot.product_gazebo_backend import GazeboEntityServices
    now=[10.];calls=[]
    valid='model {\n  name: "table_3"\n  id: 1\n}\nmodel {\n  name: "floor"\n  id: 2\n}\n'
    def run(argv,**kw):
        calls.append((argv,kw));now[0]+=.5
        return SimpleNamespace(returncode=0,stdout="" if len(calls)==1 else valid,
                               stderr="Service call timed out\n" if len(calls)==1 else "")
    monkeypatch.setattr("smartdish_robot.product_gazebo_backend.subprocess.run",run)
    s=GazeboEntityServices(tmp_path,timeout_s=2.,deadline=13.,clock=lambda:now[0])
    assert s.scene()=={"table_3":1,"floor":2}
    assert len(calls)==2 and all("/world/restaurant/scene/info" in a for a,_ in calls)
    assert s.calls[0]["stderr"].strip()=="Service call timed out"
    assert calls[1][1]["timeout"]<=2.5

def test_scene_timeout_exhaustion_and_no_mutation_retry(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from smartdish_robot.product_gazebo_backend import GazeboEntityServices
    calls=[]
    def run(argv,**kw):
        calls.append(argv)
        return SimpleNamespace(returncode=0,stdout="",stderr="Service call timed out\n")
    monkeypatch.setattr("smartdish_robot.product_gazebo_backend.subprocess.run",run)
    s=GazeboEntityServices(tmp_path,deadline=20.,clock=lambda:10.)
    with pytest.raises(ContractError,match="RESTAURANT_SCENE_NOT_OBSERVED"):s.scene()
    assert len(calls)==2
    with pytest.raises(ContractError,match="REMOVE_REJECTED"):s.remove(42)
    assert len(calls)==3 and "/world/restaurant/remove" in calls[-1]

def test_scene_deadline_or_malformed_response_never_retried(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from smartdish_robot.product_gazebo_backend import GazeboEntityServices
    calls=[];now=[10.]
    def run(argv,**kw):
        calls.append(argv);now[0]=10.5
        return SimpleNamespace(returncode=0,stdout="",stderr="Service call timed out\n")
    monkeypatch.setattr("smartdish_robot.product_gazebo_backend.subprocess.run",run)
    s=GazeboEntityServices(tmp_path,deadline=10.5,clock=lambda:now[0])
    with pytest.raises(ContractError,match="TRANSFER_DEADLINE"):s.scene()
    assert len(calls)==1
    def invalid(argv,**kw):
        calls.append(argv)
        return SimpleNamespace(returncode=0,stdout='model {\n  name: "floor"\n  id: 1\n}\n',stderr="")
    monkeypatch.setattr("smartdish_robot.product_gazebo_backend.subprocess.run",invalid)
    s=GazeboEntityServices(tmp_path,deadline=20.,clock=lambda:now[0])
    with pytest.raises(ContractError,match="RESTAURANT_SCENE_NOT_OBSERVED"):s.scene()
    assert len(calls)==2
