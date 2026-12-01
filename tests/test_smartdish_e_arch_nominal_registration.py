import sys,unittest
from pathlib import Path
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_smartdish_e_arch_registration_shadow import ID,snapshot,RegistrationWindow
from smartdish_e_arch_nominal_registration import seed_idle_transition,EXPECTED_IDLE
class T(unittest.TestCase):
    def fixture(self):
        ident=ID|dict(leg="TO_HOME");accepted=ident|dict(seq=7,kind="accepted",steady_ns=10_150_000_000,loaded_ids=[])
        prev=ident|dict(leg="TO_RETURN",goal_uuid="c"*32,seq=6,kind="stop_verified",steady_ns=9_500_000_000,terminal_status="SUCCEEDED")
        stop=dict(event=prev,received_ns=9_510_000_000,status="ACK",reason=None)
        s=snapshot();s["now_steady_s"]=10.1
        checks={k:dict(status="MISSING") for k in EXPECTED_IDLE}|{"ACTUAL_MOVING_REGISTRATION":dict(status="PASS")}
        origin=dict(source_sha=ident["source_sha"],run_id=ident["run_id"],health_seq=99,steady_s=10.1,identity=None,registration_candidate=None,
            pose_tf=s,inputs=dict(odom_twist=dict(linear=[0.,0.,0.],angular=[0.,0.,0.]),odom_at=10.09,input_faults={},loaded_ids=None),
            candidate_faults=sorted(EXPECTED_IDLE),verdict=dict(checks=checks,faults_or_missing=sorted(EXPECTED_IDLE)),
            identity_channel_fault=None,latched_safety_faults=[],first_safety_fault=None,motion_authorization="NONE",existing_live_guard="UNCHANGED")
        return ident,accepted,stop,origin
    def test_red_green_recovery(self):
        i,e,s,o=self.fixture();w=RegistrationWindow(i);q=snapshot(1_050_000_000,10.16,False)
        self.assertEqual(RegistrationWindow(i).observe(i,q,10.2)["reason"],"ARCH_REGISTRATION_NO_ORIGINAL_PAIR")
        r=seed_idle_transition(w,e,10_151_000_000,s,o);self.assertEqual(r["origin_health_seq"],99)
        self.assertEqual(w.observe(i,q,10.2)["status"],"RECENT_ORIGINAL_TF_PENDING")
        self.assertEqual(w.observe(i,snapshot(1_050_000_000,10.16),10.25)["status"],"EXACT_CURRENT")
    def test_wrong_request_or_stop(self):
        i,e,s,o=self.fixture()
        for patch in (dict(request_id="other"),dict(terminal_status="CANCELED"),dict(seq=5),dict(leg="TO_TABLE"),dict(goal_uuid=e["goal_uuid"])):
            bad=deepcopy(s);bad["event"].update(patch)
            self.assertIsNone(seed_idle_transition(RegistrationWindow(i),e,10_151_000_000,bad,o))
    def test_inactive_faults_and_nonzero(self):
        i,e,s,o=self.fixture()
        for key,value in (("latched_safety_faults",["CONTACT"]),("identity_channel_fault","FAULT"),("identity",i),("first_safety_fault",{})):
            self.assertIsNone(seed_idle_transition(RegistrationWindow(i),e,10_151_000_000,s,o|{key:value}))
        bad=deepcopy(o);bad["inputs"]["odom_twist"]["linear"][0]=.02
        self.assertIsNone(seed_idle_transition(RegistrationWindow(i),e,10_151_000_000,s,bad))
    def test_stale_future_bad_pair_and_no_stop(self):
        i,e,s,o=self.fixture()
        self.assertIsNone(seed_idle_transition(RegistrationWindow(i),e,10_151_000_000,None,o))
        self.assertIsNone(seed_idle_transition(RegistrationWindow(i),e,10_501_000_000,s,o))
        self.assertIsNone(seed_idle_transition(RegistrationWindow(i),e|{"steady_ns":10_050_000_000},10_151_000_000,s,o))
        bad=deepcopy(o);bad["pose_tf"]["current"]["complete"]=False
        self.assertIsNone(seed_idle_transition(RegistrationWindow(i),e,10_151_000_000,s,bad))
    def test_no_threshold_or_sticky_waiver(self):
        i,e,s,o=self.fixture();w=RegistrationWindow(i)
        self.assertIsNotNone(seed_idle_transition(w,e,10_151_000_000,s,o))
        self.assertIsNone(seed_idle_transition(w,e,10_151_000_000,s,o))
        self.assertEqual(w.observe(i,snapshot(1_050_000_000,10.16,x=.11),10.2)["status"],"FAIL")
        self.assertEqual(w.observe(i,snapshot(1_100_000_000,10.17),10.21)["status"],"FAIL")
        w=RegistrationWindow(i);seed_idle_transition(w,e,10_151_000_000,s,o)
        self.assertEqual(w.observe(i,snapshot(1_250_000_001,10.17,False),10.21)["status"],"MISSING")
if __name__=="__main__":unittest.main()
