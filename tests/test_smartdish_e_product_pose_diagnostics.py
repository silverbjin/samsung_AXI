import json,sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_service")]
from smartdish_e_product_pose_diagnostics import PoseDiagnostics,first_fault
from smartdish_service.product_recovery_transport import validate_ui_threshold_receipt
def test_first_fault_no_overwrite(tmp_path):
    assert first_fault(tmp_path,"ROBOT_POSE_GAP",{"sim_gap_ns":300_000_000})
    assert not first_fault(tmp_path,"CLEANUP",{})
    assert json.loads((tmp_path/"first-fault.json").read_text())["context"]["sim_gap_ns"]==300_000_000
def test_receive_preserves_order_duplicates_and_actual_gap(tmp_path):
    d=PoseDiagnostics(tmp_path,{"run_id":"r"})
    for ns in (100_000_000,150_000_000,150_000_000,100_000_000,450_000_000):
        d.receive(dict(name="waffle_pi",sim_ns=ns,steady_s=1.),"TO_TABLE",True)
    d.fault("ROBOT_POSE_GAP",dict(sim_gap_ns=300_000_000));d.close()
    rows=[json.loads(x) for x in (tmp_path/"pose_dds_received.jsonl").read_text().splitlines()]
    assert [x["disposition"] for x in rows]==["FIRST","NEW","DUPLICATE","REORDER","NEW"]
    assert rows[-1]["source_delta_ns"]==300_000_000
@pytest.mark.parametrize("ui,actual,ok",[
    ({"transaction_id":"t","values":[0.,0.]},[0.,0.],True),
    ({"transaction_id":"t","values":[0.,0.]},[.3,.3],False),
    ({"transaction_id":"t","values":[.3,.3]},[.3,.3],False),
    (None,[0.,0.],False),({"transaction_id":"","values":[0.,0.]},[0.,0.],False)])
def test_synthetic_threshold_admission(ui,actual,ok):
    assert validate_ui_threshold_receipt(ui,actual)==ok
