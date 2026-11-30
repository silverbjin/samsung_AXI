from copy import deepcopy
import pytest
from smartdish_e_product_shutdown_recovery import verified_pause,review_blocked_gate

def test_pause_retry_requires_real_ack():
    rows=iter([{"paused":False,"clock_quiescent":True,"stderr":"Service call timed out"},
               {"paused":True,"clock_quiescent":True,"stdout":"data: true"}])
    r=verified_pause(lambda:next(rows),lambda:True)
    assert r["paused"] and len(r["attempts"])==2 and not r["attempts"][0]["paused"]

def test_no_pause_ack_never_passes():
    r=verified_pause(lambda:{"paused":False,"clock_quiescent":True},lambda:True)
    assert not r["paused"] and len(r["attempts"])==2

def test_no_retry_after_process_exit():
    calls=iter([True,False])
    r=verified_pause(lambda:{"paused":False,"clock_quiescent":True},lambda:next(calls))
    assert not r["paused"] and len(r["attempts"])==1

def blocked():
    begin=10.;end=13.15
    rec={"receipt":{"gate_started_s":begin,"deadline_s":13.,"outcome":"TIMEOUT","postcheck_dwell_s":0.,
        "initial":{"last_at":9.8},"final":{"steady_s":end,"last_at":11.0,"age_s":end-11.,"verified":False}},
        "callbacks":[{"duplicate":False,"received_at":11.,"sim_ns":20}]}
    sensor=[{"topic":"odom","steady_ns":int((10.+i*.1)*1e9),"sim_ns":10+i} for i in range(32)]
    delays=[{"requested_s":.45,"start_s":10.+i*.451,"end_s":10.+i*.451+.450001} for i in range(7)]
    return rec,sensor,delays

def test_single_callback_starvation_is_observed():
    r,s,d=blocked()
    assert review_blocked_gate(r,s,d)["product_unique"]==1

@pytest.mark.parametrize("kind",["missing_source","no_delay","false_verified","no_stamp_match","fake_final_age"])
def test_blocked_qa_rejects_missing_evidence(kind):
    r,s,d=blocked()
    if kind=="missing_source":s=[]
    if kind=="no_delay":d=[]
    if kind=="false_verified":r["receipt"]["final"]["verified"]=True
    if kind=="no_stamp_match":r["callbacks"][0]["sim_ns"]=999
    if kind=="fake_final_age":r["receipt"]["final"]["age_s"]=0
    with pytest.raises(RuntimeError,match="E_STRESS_BLOCK_NOT_OBSERVED"):review_blocked_gate(r,s,d)
