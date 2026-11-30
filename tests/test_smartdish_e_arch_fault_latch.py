import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_fault_latch import FaultLatch,heartbeat_due
from smartdish_e_arch_identity_channel import pair,send
ID=dict(source_sha="a"*40,run_id="fixture",request_id="r",leg="TO_RETURN",goal_uuid="b"*32)
def row(t,n,c,ident=ID):return dict(steady_s=t,health_seq=n,candidate_faults=c,identity=ident)
class T(unittest.TestCase):
    def test_transient_fault_forces_real_socket_beat_and_stays_latched(self):
        latch=FaultLatch();a,b=pair()
        try:
            last=10.;last_id=ID
            self.assertFalse(latch.observe(row(10.,1,[])))
            fault=row(10.05,2,["ODOM_FRESHNESS","ACTUAL_VELOCITY_LIMIT"])
            new=latch.observe(fault)
            self.assertTrue(heartbeat_due(10.05,last,ID,last_id,new))
            send(a,dict(candidate_faults=latch.heartbeat_faults(fault["candidate_faults"]),**latch.fields()))
            got=json.loads(b.recv(8192));self.assertEqual(got["candidate_faults"],fault["candidate_faults"])
            self.assertEqual(got["first_safety_fault"]["health_seq"],2)
            self.assertFalse(latch.observe(row(10.1,3,[])))
            send(a,dict(candidate_faults=latch.heartbeat_faults([]),**latch.fields()))
            self.assertEqual(json.loads(b.recv(8192))["candidate_faults"],fault["candidate_faults"])
        finally:a.close();b.close()
    def test_inactive_missing_not_latched_and_session_fault_not_reset(self):
        x=FaultLatch();self.assertFalse(x.observe(row(1.,1,["ARCH_SAFETY_IDENTITY"],None)))
        self.assertEqual(x.fields()["latched_safety_faults"],[])
        self.assertTrue(x.observe(row(1.1,2,["ODOM_FRESHNESS"])))
        self.assertFalse(x.observe(row(1.2,3,[],None)))
        self.assertFalse(x.observe(row(1.3,4,[],ID|{"goal_uuid":"c"*32})))
        self.assertEqual(x.heartbeat_faults([]),["ODOM_FRESHNESS"])
    def test_new_fault_and_no_duplicate_code(self):
        x=FaultLatch();self.assertTrue(x.observe(row(1.,1,["X","X"])))
        self.assertFalse(x.observe(row(1.01,2,["X"])))
        self.assertTrue(x.observe(row(1.02,3,["X","Y"])))
        self.assertEqual(x.fields()["latched_safety_faults"],["X","Y"])
if __name__=="__main__":unittest.main()
