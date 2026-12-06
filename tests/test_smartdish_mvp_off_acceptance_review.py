import pathlib,sys,copy,pytest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_off_acceptance_review import zero_frame_trace
def fixture():
    rows=[dict(kind="heartbeat",seq=i+1,steady_ns=i*1000000000,sim_ns=(i+1)*1000000000,image_publishers=1,clock_publishers=1,lost=0) for i in range(6)]
    r=dict(scope="INDEPENDENT_DDS_RECEIVE_ONLY",profile="MVP_LIGHT",joined=True,error=None,reported_lost=0,frames=0,trigger_count=0,rows=6)
    nav=[dict(kind="accepted",steady_ns=1500000000)]+[{} for _ in range(7)]+[dict(kind="stop_verified",steady_ns=4500000000)]
    return rows,r,nav
def test_quiet_camera():
    assert zero_frame_trace(*fixture())["frames"]==0
@pytest.mark.parametrize("change",["frame","lost","gap","graph","trigger","sequence","coverage"])
def test_reject_unproved_quiet(change):
    rows,r,n=fixture()
    if change=="frame":rows[2]["kind"]="frame"
    if change=="lost":rows[2]["lost"]=1
    if change=="gap":rows[3]["steady_ns"]=9000000000
    if change=="graph":rows[2]["image_publishers"]=0
    if change=="trigger":r["trigger_count"]=1
    if change=="sequence":rows[2]["seq"]=1
    if change=="coverage":n[-1]["steady_ns"]=7000000000
    with pytest.raises(ValueError):zero_frame_trace(rows,r,n)
