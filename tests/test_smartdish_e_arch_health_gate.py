import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_health_gate import HealthGate
from smartdish_e_arch_identity_channel import pair,send
ID=dict(source_sha="a"*40,run_id="fixture",request_id="req",leg="TO_TABLE",goal_uuid="b"*32)
T0=1_000_000_000
def ev(kind,t,**kw):return ID|dict(kind=kind,steady_ns=t,**kw)
def hb(t,seq=1,**kw):
    return dict(source_sha=ID["source_sha"],run_id=ID["run_id"],identity=ID,steady_ns=t,health_seq=seq,
        candidate_faults=[],writer_dropped=0,writer_error=None,registration_status="EXACT_CURRENT",motion_authorization="NONE")|kw
class T(unittest.TestCase):
    def bind(self):
        g=HealthGate(ID["source_sha"],ID["run_id"]);self.assertTrue(g.bind(ev("accepted",T0),T0));return g
    def test_actual_ipc_fresh_then_expiry(self):
        g=self.bind();a,b=pair()
        try:
            send(a,hb(T0+100_000_000));self.assertTrue(g.observe(json.loads(b.recv(8192)),T0+110_000_000))
            self.assertEqual(g.decision(T0+200_000_000)["status"],"FRESH_SHADOW_ONLY")
            self.assertEqual(g.decision(T0+400_000_001)["fault"]["reason"],"ARCH_HEALTH_HEARTBEAT_EXPIRED")
            self.assertFalse(g.observe(hb(T0+410_000_000,2),T0+420_000_000))
        finally:a.close();b.close()
    def test_missing_first_is_not_ready(self):
        g=self.bind();self.assertEqual(g.decision(T0+200_000_000)["status"],"PENDING_FIRST_HEARTBEAT")
        r=g.decision(T0+300_000_001);self.assertEqual(r["fault"]["reason"],"ARCH_HEALTH_FIRST_HEARTBEAT_MISSING");self.assertEqual(r["motion_authorization"],"NONE")
    def test_wrong_identity_sequence_time(self):
        for h,reason in ((hb(T0+1,identity=ID|{"goal_uuid":"c"*32}),"ARCH_HEALTH_ID_MISMATCH"),
            (hb(T0+1,seq=0),"ARCH_HEALTH_SEQUENCE_INVALID"),(hb(T0+5),"ARCH_HEALTH_TIME_INVALID")):
            g=self.bind();self.assertFalse(g.observe(h,T0+2));self.assertEqual(g.decision(T0+2)["fault"]["reason"],reason)
    def test_candidate_fault_and_recorder_distinct(self):
        g=self.bind();self.assertFalse(g.observe(hb(T0+1,candidate_faults=["ODOM_FRESHNESS"]),T0+2))
        self.assertEqual(g.decision(T0+3)["fault"]["reason"],"ARCH_HEALTH_CANDIDATE_FAULT:ODOM_FRESHNESS")
        g=self.bind();self.assertTrue(g.observe(hb(T0+1,writer_dropped=1),T0+2))
        r=g.decision(T0+3);self.assertEqual(r["status"],"EVIDENCE_FAULT_PENDING_ISOLATION");self.assertIsNone(r["fault"])
        self.assertEqual(r["motion_authorization"],"NONE")
    def test_terminal_stop_exact_and_sticky(self):
        g=self.bind();g.observe(hb(T0+1,candidate_faults=["RAW_ROBOT_POSE_STALE_OR_INVALID"]),T0+2)
        self.assertTrue(g.event(ev("terminal",T0+3,terminal_status="CANCELED"),T0+3))
        self.assertTrue(g.event(ev("stop_verified",T0+4,terminal_status="CANCELED"),T0+4))
        self.assertFalse(g.bind(ev("accepted",T0+5)|{"goal_uuid":"d"*32},T0+5))
        self.assertIsNotNone(g.decision(T0+6)["fault"])
        g=self.bind();self.assertFalse(g.event(ev("stop_verified",T0+2,terminal_status="SUCCEEDED"),T0+2))
    def test_bad_registration_no_pass(self):
        g=self.bind();self.assertFalse(g.observe(hb(T0+1,registration_status="MISSING"),T0+2))
        self.assertEqual(g.decision(T0+3)["fault"]["reason"],"ARCH_HEALTH_REGISTRATION_UNPROVEN")
if __name__=="__main__":unittest.main()
