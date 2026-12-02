import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_product_localization import surface_grid
from smartdish_e_product_pose_diagnostics import transport_summary
def test_surface_preserves_free_and_boundary():
    a=np.full((9,9),254,dtype=np.uint8);a[2:7,2:7]=0;a[0,0]=205
    b=surface_grid(a)
    assert np.array_equal(a==254,b==254) and np.all(b[3:6,3:6]==205)
    assert np.all(b[2,2:7]==0) and np.all(b[6,2:7]==0) and b[0,0]==205
    assert np.count_nonzero(a!=b)==9
def test_transport_summary_real_header_gaps(tmp_path):
    p=tmp_path/"transport.tsv"
    p.write_text("topic_model\tpose_name\tpose_stamp_ns\tvector_stamp_ns\treceive_steady_ns\tx\ty\tz\tqx\tqy\tqz\tqw\n"+"\n".join(f"waffle_pi\twaffle_pi\t{n}\t{n}\t1\t0\t0\t0\t0\t0\t0\t1" for n in (50_000_000,100_000_000,400_000_000))+"\n")
    r=transport_summary(p);assert r["robot_rows"]==3 and r["max_pose_header_gaps_ns"]["waffle_pi"]==300_000_000
    with p.open("a") as f:f.write("OVERFLOW\n")
    assert transport_summary(p)["errors"]


from smartdish_e_product_localization import tune_sensor_model
import pytest
from copy import deepcopy

def test_e_amcl_sensor_candidate_preserves_all_other_params():
    p={"laser_model_type":"likelihood_field","sigma_hit":.045,"do_beamskip":False,
       "max_beams":120,"z_hit":.90,"z_rand":.10,"laser_max_range":3.5,
       "alpha1":.015,"alpha4":.015,"min_particles":1000,"max_particles":3000,
       "update_min_d":.05,"transform_tolerance":1.,"robot_model_type":"nav2_amcl::DifferentialMotionModel"}
    config={"amcl":{"ros__parameters":p},"controller_server":{"ros__parameters":{"untouched":True}}}
    before=deepcopy(config)
    receipt=tune_sensor_model(config)
    assert p==before["amcl"]["ros__parameters"]|{"laser_model_type":"likelihood_field_prob","sigma_hit":.08}
    assert config["controller_server"]==before["controller_server"]
    assert receipt["policy"]=="E_SURFACE_LIKELIHOOD_FIELD_PROB_008_V1"
    assert receipt["expected"]["do_beamskip"] is False
    assert receipt["baseline"]["sigma_hit"]==.045
    with pytest.raises(RuntimeError,match="BASELINE_DRIFT"):tune_sensor_model(config)
