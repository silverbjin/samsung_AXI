"""Focused L0; no Gazebo claims from these fixtures."""
import sys,unittest
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_registration_shadow import RegistrationWindow,EDGES
from smartdish_a04_clearance import NOMINAL
from smartdish_robot.product_physics import ROBOT

ID=dict(source_sha="a"*40,run_id="fixture",request_id="request",leg="TO_TABLE",goal_uuid="b"*32)
def snapshot(s=1_000_000_000,at=10.,complete=True,x=0.):
    robot=dict(name=ROBOT,sim_ns=s,steady_s=at,xyz=[NOMINAL[0],NOMINAL[1],0.],q=[0.,0.,0.,1.])
    e={n:dict(parent=p,child=c,stamp_ns=s,xyz=[x if n=="map_to_base" else 0.,0.,0.],q=[0.,0.,0.,1.]) for n,p,c in EDGES}
    return dict(latest={ROBOT:robot},fault_counts={},current=dict(complete=complete,query_sim_ns=s,edges={n:dict(available=complete,transform=v if complete else None) for n,v in e.items()},tf_exact=dict(query_sim_ns=s,**e) if complete else None))
class TestRegistration(unittest.TestCase):
    def test_current_and_bounded_pending(self):
        w=RegistrationWindow(ID)
        self.assertEqual(w.observe(ID,snapshot(),10.1)["status"],"EXACT_CURRENT")
        r=w.observe(ID,snapshot(1_100_000_000,10.15,False),10.2)
        self.assertEqual(r["status"],"RECENT_ORIGINAL_TF_PENDING")
        self.assertEqual(r["pair_stamp_ns"],1_000_000_000)
        self.assertEqual(r["pair_received_s"],10.)
        self.assertEqual(r["motion_authorization"],"NONE")
    def test_expired_age(self):
        w=RegistrationWindow(ID);w.observe(ID,snapshot(),10.1)
        self.assertEqual(w.observe(ID,snapshot(1_200_000_000,10.5,False),10.51)["status"],"MISSING")
    def test_expired_sim_lag(self):
        w=RegistrationWindow(ID);w.observe(ID,snapshot(),10.1)
        self.assertEqual(w.observe(ID,snapshot(1_250_000_001,10.2,False),10.3)["reason"],"ARCH_REGISTRATION_ORIGINAL_PAIR_EXPIRED")
    def test_no_original_pair(self):
        w=RegistrationWindow(ID)
        self.assertEqual(w.observe(ID,snapshot(complete=False),10.1)["status"],"MISSING")
    def test_bad_current_never_falls_back(self):
        w=RegistrationWindow(ID);w.observe(ID,snapshot(),10.1)
        self.assertEqual(w.observe(ID,snapshot(1_100_000_000,10.15,x=.11),10.2)["reason"],"ACTUAL_MOVING_REGISTRATION")
        self.assertEqual(w.observe(ID,snapshot(1_200_000_000,10.25),10.3)["status"],"FAIL")
    def test_wrong_header_and_goal(self):
        w=RegistrationWindow(ID);w.observe(ID,snapshot(),10.1)
        d=snapshot(1_100_000_000,10.15);d["current"]["tf_exact"]["odom_to_base"]["stamp_ns"]-=1
        self.assertEqual(w.observe(ID,d,10.2)["status"],"FAIL")
        w=RegistrationWindow(ID);self.assertEqual(w.observe(ID|{"goal_uuid":"c"*32},snapshot(),10.1)["reason"],"ARCH_REGISTRATION_ID_MISMATCH")
    def test_stale_pose_no_fallback_and_changed_duplicate(self):
        w=RegistrationWindow(ID);w.observe(ID,snapshot(),10.1)
        self.assertEqual(w.observe(ID,snapshot(),10.6)["status"],"MISSING")
        w=RegistrationWindow(ID);w.observe(ID,snapshot(),10.1)
        self.assertEqual(w.observe(ID,snapshot(at=10.2),10.3)["reason"],"ARCH_REGISTRATION_DUPLICATE_CHANGED")
    def test_raw_reversal_is_sticky(self):
        w=RegistrationWindow(ID);w.observe(ID,snapshot(),10.1)
        d=snapshot(1_100_000_000,10.2);d["fault_counts"]={"POSE_EPOCH_REVERSED:waffle_pi":1}
        self.assertEqual(w.observe(ID,d,10.3)["status"],"FAIL")
        self.assertEqual(w.observe(ID,snapshot(1_200_000_000,10.3),10.4)["status"],"FAIL")
if __name__=="__main__":unittest.main()
