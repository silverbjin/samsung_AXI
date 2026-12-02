import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_cm_lease import CmLease
def test_cm_expiry_and_first_send_margin():
    t=[10.];rows=[];c=CmLease(rows.append,now=lambda:t[0])
    assert not c.snapshot()["cm_active"] and not c.send_ready()
    seq=c.request();t[0]=10.1;c.response(seq,3)
    assert c.send_ready()
    t[0]=11.1;assert c.snapshot()["cm_active"] and not c.send_ready()
    t[0]=12.101;assert not c.snapshot()["cm_active"]
    seq=c.request();t[0]=12.2;c.response(seq,3)
    assert c.send_ready() and len(rows)==4
@pytest.mark.parametrize("state,error,delay",[(2,None,.1),(3,"error",.1),(3,None,2.01)])
def test_cm_negative_response_is_not_lease(state,error,delay):
    t=[0.];c=CmLease(lambda x:None,now=lambda:t[0])
    n=c.request();t[0]=delay;c.response(n,state,error)
    assert not c.snapshot()["cm_active"] and not c.send_ready()
def test_pending_is_not_a_response():
    t=[0.];c=CmLease(lambda x:None,now=lambda:t[0])
    n=c.request()
    with pytest.raises(RuntimeError):c.request()
    with pytest.raises(RuntimeError):c.response(n+1,3)
    assert not c.snapshot()["cm_active"]
    c.response(n,3);t[0]=.1;c.request();t[0]=2.11
    assert not c.snapshot()["cm_active"]
