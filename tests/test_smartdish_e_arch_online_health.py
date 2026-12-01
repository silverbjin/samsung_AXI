import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_online_health import OnlineHealth
ID=dict(source_sha="a"*40,run_id="1",request_id="r",leg="TO_TABLE",goal_uuid="b"*32)
class T(unittest.TestCase):
    def setup_online(self,cap=64):
        t=[1_000_000_000];o=OnlineHealth(ID["source_sha"],ID["run_id"],capacity=cap,clock=lambda:t[0])
        self.assertTrue(o.event(ID|dict(kind="accepted",steady_ns=t[0])));return o,t
    def hb(self,at,seq=1,**kw):
        return dict(received_ns=at+1_000_000,status="FRESH_SHADOW",row=dict(source_sha=ID["source_sha"],run_id=ID["run_id"],identity=ID,health_seq=seq,steady_ns=at,
            candidate_faults=[],writer_dropped=0,writer_error=None,registration_status="EXACT_CURRENT",motion_authorization="NONE")|kw)
    def test_actual_receipt_before_previous_poll_not_false_reverse(self):
        o,t=self.setup_online();t[0]+=50_000_000;o.poll()
        o.offer(self.hb(1_020_000_000));t[0]+=10_000_000
        self.assertEqual(o.poll()["status"],"FRESH_SHADOW_ONLY")
        self.assertEqual(o.gate.last["received_ns"],1_021_000_000)
    def test_expired_queue_not_refreshed(self):
        o,t=self.setup_online();o.offer(self.hb(1_010_000_000));t[0]+=400_000_000
        self.assertEqual(o.poll()["fault"]["reason"],"ARCH_HEALTH_RECEIPT_EXPIRED_IN_QUEUE")
    def test_sticky_overflow(self):
        o,t=self.setup_online(1);o.offer(self.hb(1_010_000_000));o.offer(self.hb(1_020_000_000,2));t[0]+=50_000_000
        self.assertEqual(o.poll()["fault"]["reason"],"ARCH_HEALTH_RECEIPT_QUEUE_OVERFLOW")
    def test_expiry_from_source_not_poll(self):
        o,t=self.setup_online();o.offer(self.hb(1_010_000_000));t[0]+=50_000_000;self.assertEqual(o.poll()["status"],"FRESH_SHADOW_ONLY")
        t[0]=1_310_000_001;self.assertEqual(o.poll()["fault"]["reason"],"ARCH_HEALTH_HEARTBEAT_EXPIRED")
    def test_writer_fault_not_motion_permission(self):
        o,t=self.setup_online();o.offer(self.hb(1_010_000_000,writer_dropped=1));t[0]+=50_000_000
        d=o.poll();self.assertIsNone(d["fault"]);self.assertEqual(d["status"],"EVIDENCE_FAULT_PENDING_ISOLATION");self.assertEqual(d["motion_authorization"],"NONE")
if __name__=="__main__":unittest.main()
