import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_product_pose_window import PoseWindow
def row(n,t,at=1.):return dict(name=n,sim_ns=t,steady_s=at)
def test_fifo_preserves_originals():
    q=PoseWindow("r");first=row("r",50_000_000);second=row("r",100_000_000)
    q.push(first);q.push(second);assert q.choose()[0] is first
    q.consume(*q.choose());assert q.choose()[0] is second
    q.consume(*q.choose());assert q.choose() is None and q.receipt()["consumed_robot"]==2
@pytest.mark.parametrize("delta,ok",[(250_000_000,True),(250_000_001,False)])
def test_gap_boundary(delta,ok):
    q=PoseWindow("r");q.push(row("r",50_000_000))
    if ok:q.push(row("r",50_000_000+delta))
    else:
        with pytest.raises(RuntimeError,match="ROBOT_POSE_GAP"):q.push(row("r",50_000_000+delta))
def test_pending_gap_wall_age():
    q=PoseWindow("r")
    for t in range(50_000_000,350_000_001,50_000_000):q.push(row("r",t))
    with pytest.raises(RuntimeError,match="E_POSE_PENDING_GAP"):q.guard_wait()
    q.guard_age(1.5)
    with pytest.raises(RuntimeError,match="STALE"):q.guard_age(1.50001)
def test_overflow_duplicate_reorder():
    q=PoseWindow("r",capacity=2);q.push(row("r",50));q.push(row("r",50));q.push(row("r",100))
    with pytest.raises(RuntimeError,match="OVERFLOW"):q.push(row("r",150))
    with pytest.raises(RuntimeError,match="REVERSED"):q.push(row("r",25))
    assert q.receipt()["pending"]=={"r":2}
def test_dish_exact_preferred():
    q=PoseWindow("r",("d",));q.push(row("r",200_000_000))
    assert q.choose() is None
    q.push(row("d",150_000_000));exact=row("d",200_000_000);q.push(exact)
    assert q.choose()[1][0] is exact
    q.consume(*q.choose());assert q.receipt()["skipped_older_dish"]==1
def test_dish_skew():
    q=PoseWindow("r",("d",));q.push(row("r",200_000_001));q.push(row("d",50_000_000))
    assert q.choose() is None
def test_shell_pid_format():
    import re,subprocess
    for name in ("smartdish_e_product_owner_bootstrap.sh","smartdish_e_product_owner_once.sh","smartdish_e_product_diagnostic_once.sh"):
        line=next(x for x in (ROOT/"scripts"/name).read_text().splitlines() if x.startswith('RUN="$(date'))
        out=subprocess.check_output(["bash","-c",line+'; printf "%s" "$RUN"'],text=True)
        assert re.fullmatch(r"\d{8}T\d{6}Z-\d+",out)

def test_exact_join_rejects_modified_header_and_coordinates(tmp_path):
    import json
    from smartdish_e_product_pose_diagnostics import review_pose_path
    pose=row("waffle_pi",50_000_000)|{"xyz":[0.,0.,0.],"q":[0.,0.,0.,1.]}
    header="topic_model\tpose_name\tpose_stamp_ns\tvector_stamp_ns\treceive_steady_ns\tx\ty\tz\tqx\tqy\tqz\tqw\n"
    (tmp_path/"ecm_pose_transport.tsv").write_text(header+"waffle_pi\twaffle_pi\t50000000\t50000000\t1\t0\t0\t0\t0\t0\t0\t1\n")
    (tmp_path/"pose_dds_received.jsonl").write_text(json.dumps(dict(pose=pose,phase="p",active=True))+"\n")
    m=tmp_path/"motion_pose.jsonl"
    def write(p):m.write_text(json.dumps(dict(phase="p",robot_world=p,dish_world=[]))+"\n")
    write(pose);assert review_pose_path(tmp_path)["phases"]["p"]["waffle_pi"]["exact_adopted_join"]==1
    write(pose|{"sim_ns":50_000_001})
    with pytest.raises(ValueError,match="ORIGIN_MISMATCH"):review_pose_path(tmp_path)
    write(pose|{"xyz":[.001,0,0]})
    with pytest.raises(ValueError,match="ORIGIN_MISMATCH"):review_pose_path(tmp_path)
