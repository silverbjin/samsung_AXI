import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_manager_gate import retry_manager,ready

GOOD=dict(status="RESPONSE",success=True,manage_service_ready=True)
TIMEOUT=dict(status="TIMEOUT",manage_service_ready=True)

@pytest.mark.parametrize("rows,n,ok",[
    ([GOOD],1,True),([TIMEOUT,GOOD],2,True),
    ([TIMEOUT]*3,3,False),([dict(status="SERVICE_NOT_READY"),GOOD],2,True),
    ([dict(GOOD,success=False),GOOD],2,True),
    ([dict(GOOD,manage_service_ready=False)]*3,3,False),
    ([dict(status="EXCEPTION"),GOOD],1,False)])
def test_read_only_manager_retries(rows,n,ok):
    t=[0.];seen=[]
    def probe(budget):
        assert 0<budget<=8.
        row=rows[len(seen)];seen.append(budget)
        t[0]+=8. if row["status"]=="TIMEOUT" else .005
        return row
    out=retry_manager(probe,lambda:None,now=lambda:t[0])
    assert out["attempt_count"]==n and ready(out)==ok
    assert len(out["attempts"])==n and out["total_elapsed_s"]<=24.

def test_motion_guard_aborts_even_after_response():
    calls=[]
    def guard():
        calls.append(1)
        if len(calls)==2:raise RuntimeError("NO_GOAL_MOTION_DETECTED")
    with pytest.raises(RuntimeError,match="NO_GOAL_MOTION"):retry_manager(lambda _:GOOD,guard)
