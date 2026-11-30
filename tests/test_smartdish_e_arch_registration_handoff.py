import unittest
from copy import deepcopy
from test_smartdish_e_arch_registration_shadow import ID,snapshot,RegistrationWindow
class T(unittest.TestCase):
    def fixture(self):
        p=snapshot();p["now_steady_s"]=10.1
        k={x:v for x,v in ID.items() if x!="goal_uuid"}
        r=dict(request=k,loaded_ids=[],steady_ns=10_100_000_000,valid_until_ns=10_300_000_000,health_seq=7,
            faults=[],instant_faults=[],first_fault=None,motion_authorization="NONE",existing_live_guard="UNCHANGED")
        origin=dict(identity=None,source_sha=ID["source_sha"],run_id=ID["run_id"],health_seq=7,steady_s=10.1,pose_tf=p,preaccept_receipt=r)
        ev=ID|dict(kind="accepted",steady_ns=10_150_000_000,loaded_ids=[])
        return ev,r,origin
    def test_original_handoff_and_current_recovery(self):
        e,r,o=self.fixture();w=RegistrationWindow(ID);self.assertTrue(w.seed_prepared(e,r,o,10_160_000_000))
        v=w.observe(ID,snapshot(1_100_000_000,10.17,False),10.2)
        self.assertEqual(v["status"],"RECENT_ORIGINAL_TF_PENDING");self.assertEqual(v["pair_received_s"],10.)
        self.assertEqual(w.observe(ID,snapshot(1_100_000_000,10.17),10.25)["status"],"EXACT_CURRENT")
    def test_expiry_and_cross_request_rejected(self):
        e,r,o=self.fixture()
        self.assertFalse(RegistrationWindow(ID).seed_prepared(e,r,o,10_300_000_001))
        self.assertFalse(RegistrationWindow(ID).seed_prepared(e|{"request_id":"other"},r,o,10_160_000_000))
        self.assertFalse(RegistrationWindow(ID).seed_prepared(e,r,o|{"health_seq":8},10_160_000_000))
    def test_bad_pair_and_future_rejected(self):
        e,r,o=self.fixture();bad=deepcopy(o);bad["pose_tf"]["current"]["complete"]=False
        self.assertFalse(RegistrationWindow(ID).seed_prepared(e,r,bad,10_160_000_000))
        self.assertFalse(RegistrationWindow(ID).seed_prepared(e|{"steady_ns":10_000_000_000},r,o,10_160_000_000))
    def test_seed_cannot_override_current_risk_or_renew(self):
        e,r,o=self.fixture();w=RegistrationWindow(ID);self.assertTrue(w.seed_prepared(e,r,o,10_160_000_000))
        self.assertFalse(w.seed_prepared(e,r,o,10_160_000_000))
        self.assertEqual(w.observe(ID,snapshot(1_100_000_000,10.17,x=.11),10.2)["status"],"FAIL")
        w=RegistrationWindow(ID);w.seed_prepared(e,r,o,10_160_000_000)
        self.assertEqual(w.observe(ID,snapshot(1_100_000_000,10.5,False),10.501)["status"],"MISSING")
if __name__=="__main__":unittest.main()
