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

def test_manager_gate_orders_real_manager_before_node_snapshot():
    from smartdish_e_product_manager_gate import manager_then_nodes
    events=[];managers={}
    def probe_managers():
        events.append("manager");managers.update(nav=GOOD,loc=GOOD,clearance=GOOD)
    def node(name):
        events.append(name);return "active"
    assert manager_then_nodes(managers,probe_managers,node,("cm","controller"),lambda:None)=={"cm":"active","controller":"active"}
    assert events==["manager","cm","controller"]
def test_inactive_manager_never_queries_individual_nodes():
    from smartdish_e_product_manager_gate import manager_then_nodes
    m={}
    with pytest.raises(RuntimeError,match="MANAGER_STARTUP_RESPONSE_NOT_READY"):
        manager_then_nodes(m,lambda:m.update(nav=dict(GOOD,success=False)),lambda _:pytest.fail("unexpected node query"),("cm",),lambda:None)
def test_retry_spacing_consumes_existing_budget():
    from smartdish_e_product_manager_gate import retry_manager
    t=[0.];calls=[]
    def probe(budget):calls.append(budget);t[0]+=.005;return dict(GOOD,success=False)
    def between(seconds):t[0]+=seconds
    out=retry_manager(probe,lambda:None,now=lambda:t[0],between=between)
    assert out["attempt_count"]==3 and 2<=out["total_elapsed_s"]<24


# Real pure StopMonitor contract, not a hand-written replacement.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src/smartdish_robot"))
from smartdish_robot.product_contract import StopMonitor
from smartdish_e_product_manager_gate import wait_postcheck_stop

@pytest.mark.parametrize("mode,expected",[
    ("fresh",True),("gap_then_fresh",True),("stale",False),
    ("moving",False),("repeated_gaps",False)])
def test_postcheck_requires_new_continuous_actual_stop(mode,expected):
    t=[10.];n=[0];s=StopMonitor();raw=[]
    for i in range(12):s.observe(i+1,8.8+i*.1,0.,0.)
    def guard():
        n[0]+=1;t[0]=10.+n[0]*.1
        if mode=="stale":return
        if mode=="gap_then_fresh" and n[0]<=5:return
        if mode=="repeated_gaps" and n[0]%5:return
        s.observe(12+n[0],t[0],.02 if mode=="moving" else 0.,0.)
        raw.append(dict(received_at=t[0],duplicate=False))
    receipt={}
    assert wait_postcheck_stop(s,guard,receipt,raw,now=lambda:t[0]) is expected
    assert receipt["outcome"]==("VERIFIED" if expected else "TIMEOUT")
    assert receipt["elapsed_s"]<=3.1
    if expected:assert receipt["postcheck_dwell_s"]>=1.-1e-9
    assert s.max_gap==.3 and s.dwell==1.

def test_postcheck_guard_fault_never_authorizes():
    receipt={};s=StopMonitor()
    def guard():raise RuntimeError("NO_GOAL_MOTION_DETECTED")
    with pytest.raises(RuntimeError,match="NO_GOAL_MOTION"):
        wait_postcheck_stop(s,guard,receipt,[],now=lambda:10.)
    assert receipt["outcome"]=="GUARD_FAILED"


from smartdish_a04_launch_overlay import patch_navigation_autostart,NAV_MANAGED_NODES
from smartdish_e_product_manager_gate import explicit_navigation_start

def test_navigation_overlay_only_disables_navigation_manager():
    src="lifecycle_nodes="+repr(NAV_MANAGED_NODES)+"\n"+(
        "a=Node(name='lifecycle_manager_navigation',parameters=[{'autostart': autostart},{'node_names': lifecycle_nodes}])\n"
        "b=ComposableNode(name='lifecycle_manager_navigation',parameters=[{'autostart': autostart,'node_names': lifecycle_nodes}])\n"
        "c=Node(name='lifecycle_manager_localization',parameters=[{'autostart': autostart}])\n")
    out=patch_navigation_autostart(src)
    assert out.count("'autostart': False")==2
    assert "name='lifecycle_manager_localization',parameters=[{'autostart': autostart}]" in out
    with pytest.raises(RuntimeError,match="NODE_LIST_DRIFT"):
        patch_navigation_autostart(src.replace("'controller_server'","'other'"))
    with pytest.raises(RuntimeError,match="AUTOSTART_DRIFT"):
        patch_navigation_autostart(src.replace("'autostart': autostart","'autostart': True"))

@pytest.mark.parametrize("mode,expected_calls",[
    ("green",1),("missing_graph",0),("inactive_unproven",0),("startup_timeout",1),("guard_fault",0)])
def test_explicit_start_is_ordered_bounded_and_never_retried(mode,expected_calls):
    t=[0.];calls=[];receipt={}
    def guard():
        t[0]+=.25
        if mode=="guard_fault":raise RuntimeError("NO_GOAL_MOTION_DETECTED")
    def discovery():
        return {"base":True,"graph":mode!="missing_graph" and t[0]>=1.}
    def inactive(budget):
        assert 0<budget<=8.;calls.append("inactive")
        return dict(status="RESPONSE",success=mode=="inactive_unproven")
    def start(budget):
        assert 0<budget<=90.;calls.append("start")
        assert receipt["discovery_dwell_s"]>=1. and calls[0]=="inactive"
        return dict(status="TIMEOUT") if mode=="startup_timeout" else dict(status="RESPONSE",success=True)
    if mode=="green":
        assert explicit_navigation_start(discovery,inactive,start,guard,receipt,deadline=4.,now=lambda:t[0])
        assert receipt["outcome"]=="STARTUP_ACK"
    else:
        with pytest.raises(RuntimeError):
            explicit_navigation_start(discovery,inactive,start,guard,receipt,deadline=4.,now=lambda:t[0])
    assert calls.count("start")==expected_calls and receipt["startup_calls"]==expected_calls


from smartdish_e_product_nav_recovery import remove_backup,tune
from xml.etree import ElementTree as ET
BT_FIXTURE='<root><BehaviorTree><RoundRobin name="RecoveryActions"><Sequence/><Spin spin_dist="1.57"/><Wait wait_duration="5.0"/><BackUp backup_dist="0.30" backup_speed="0.15"/></RoundRobin></BehaviorTree></root>'
def test_recovery_overlay_only_removes_backward_action():
    original=ET.fromstring(BT_FIXTURE);p=original.find(".//RoundRobin")
    p.remove(p.find("BackUp"))
    assert ET.tostring(original)==ET.tostring(ET.fromstring(remove_backup(BT_FIXTURE)))
    for text in (BT_FIXTURE.replace('backup_dist="0.30"','backup_dist="0.40"'),BT_FIXTURE.replace('BackUp','Other')):
        with pytest.raises(RuntimeError):remove_backup(text)

def test_baseline_mppi_handoff_and_unchanged_goal_safety():
    c={"plugin":"nav2_mppi_controller::MPPIController","time_steps":56,"model_dt":.05,"vx_max":.2,"vx_min":-.08,
       "CostCritic":{"consider_footprint":True,"collision_cost":1e6}}
    for k,v in {"GoalCritic":1.4,"PathFollowCritic":1.4,"GoalAngleCritic":.5,"PathAngleCritic":.5,"PreferForwardCritic":.5}.items():
        c[k]={"threshold_to_consider":v}
    cp={"FollowPath":c,"general_goal_checker":{"xy_goal_tolerance":.25,"yaw_goal_tolerance":.25},
        "progress_checker":{"required_movement_radius":.5,"movement_time_allowance":10.}}
    config={"controller_server":{"ros__parameters":cp}}
    original={k:dict(c[k]) for k in ("GoalCritic","PathFollowCritic","GoalAngleCritic","PathAngleCritic","PreferForwardCritic")}
    out=tune(config)
    assert out["FollowPath.GoalCritic.threshold_to_consider"]==out["FollowPath.PathFollowCritic.threshold_to_consider"]==1.4
    assert all(out["FollowPath."+k+".threshold_to_consider"]==.5 for k in ("GoalAngleCritic","PathAngleCritic","PreferForwardCritic"))
    assert all(c[k]==v for k,v in original.items())
    assert cp["progress_checker"]=={"required_movement_radius":.2,"movement_time_allowance":10.}
    assert cp["general_goal_checker"]=={"xy_goal_tolerance":.25,"yaw_goal_tolerance":.25}
    assert c["vx_max"]==.2 and c["vx_min"]==-.08 and c["CostCritic"]=={"consider_footprint":True,"collision_cost":1e6}
    with pytest.raises(RuntimeError,match="ORIGINAL_PARAM_DRIFT"):tune(config)


def test_postcheck_first_actual_sample_not_virtual_gate_boundary():
    # Reproduce DBG32's missing pre-gate trace: existing StopMonitor zero tail,
    # first new real callback later than gate, and a duplicate before it.
    t=[10.];s=StopMonitor();raw=[]
    for i in range(12):s.observe(i+1,8.8+i*.1,0.,0.)
    ts=[10.02,10.12,10.22,10.32,10.42,10.52,10.62,10.72,10.82,10.92,11.01,11.03]
    def guard():
        t[0]=ts.pop(0)
        s.observe(s.last_stamp+1,t[0],0.,0.)
        raw.append(dict(received_at=t[0],duplicate=False))
    raw.append(dict(received_at=10.001,duplicate=True))
    receipt={}
    assert wait_postcheck_stop(s,guard,receipt,raw,now=lambda:t[0])
    assert receipt["postcheck_first_sample_s"]==10.02
    assert receipt["last"]["last_at"]==11.03
    assert receipt["postcheck_dwell_s"]==pytest.approx(1.01)
    assert not ts
