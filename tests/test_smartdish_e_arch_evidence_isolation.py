"""G02-06 focused real writer/thread/socket tests. No Gazebo or live authority."""
import errno,json,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_observation import RawRecorder
from smartdish_e_arch_safety_writer import SafetyWriter
from smartdish_e_arch_identity_channel import pair,send
from smartdish_e_arch_health_gate import HealthGate
from smartdish_e_arch_fault_policy import classify,FaultClass
ID=dict(source_sha="a"*40,run_id="fixture",request_id="r",leg="TO_TABLE",goal_uuid="b"*32)
T=1_000_000_000

class EvidenceIsolation(unittest.TestCase):
    def test_real_bounded_writer_overflow_and_sticky_health(self):
        original=Path.open; entered=threading.Event(); resume=threading.Event()
        def blocked_open(path,*args,**kwargs):
            if path.name=="history.jsonl.gz":
                entered.set()
                if not resume.wait(5):raise RuntimeError("fixture writer release missing")
            return original(path,*args,**kwargs)
        with tempfile.TemporaryDirectory() as tmp, patch.object(Path,"open",blocked_open):
            p=Path(tmp);w=SafetyWriter(p/"tf",p/"safety",capacity=1)
            a,b=pair()
            try:
                self.assertTrue(entered.wait(3))
                row=dict(steady_s=1.,pose_tf={"original":True})
                self.assertTrue(w.offer(row));self.assertFalse(w.offer(row))
                self.assertEqual((w.received,w.dropped),(2,1))
                g=HealthGate(ID["source_sha"],ID["run_id"])
                self.assertTrue(g.bind(ID|dict(kind="accepted",steady_ns=T),T))
                def beat(seq,dropped=0,error=None,faults=None):
                    ts=T+seq*10_000_000
                    msg=dict(source_sha=ID["source_sha"],run_id=ID["run_id"],identity=ID,
                        steady_ns=ts,health_seq=seq,candidate_faults=faults or [],
                        writer_dropped=dropped,writer_error=error,registration_status="EXACT_CURRENT",motion_authorization="NONE")
                    send(a,msg)
                    return g.observe(json.loads(b.recv(8192)),ts+1)
                self.assertTrue(beat(1,dropped=w.dropped))
                d=g.decision(T+10_000_002)
                self.assertEqual(d["status"],"EVIDENCE_FAULT_PENDING_ISOLATION")
                self.assertIsNone(d["fault"]);self.assertEqual(d["motion_authorization"],"NONE")
                self.assertTrue(beat(2))
                self.assertEqual(g.decision(T+20_000_002)["evidence_fault"],d["evidence_fault"])
                self.assertFalse(beat(3,faults=["CONTACT_OBSERVATION"]))
                f=g.decision(T+30_000_002)
                self.assertEqual(f["fault"]["reason"],"ARCH_HEALTH_CANDIDATE_FAULT:CONTACT_OBSERVATION")
                self.assertEqual(f["evidence_fault"],d["evidence_fault"])
                self.assertFalse(beat(4))
                self.assertEqual(g.decision(T+40_000_002)["fault"],f["fault"])
            finally:
                resume.set();a.close();b.close();r=w.close()
            self.assertEqual((r["received"],r["written"],r["dropped"]),(2,1,1))
            self.assertFalse(r["complete"]);self.assertEqual(r["motion_authorization"],"NONE")
    def test_raw_writer_disk_error_is_not_complete(self):
        original=Path.open
        def fail_open(path,*args,**kwargs):
            if path.name=="raw_dds.jsonl":raise OSError(errno.ENOSPC,"injected targeted writer failure")
            return original(path,*args,**kwargs)
        with tempfile.TemporaryDirectory() as tmp, patch.object(Path,"open",fail_open):
            rec=RawRecorder(Path(tmp)/"raw","a"*40,"fixture",4)
            rec.offer("/tf","tf2_msgs/msg/TFMessage",b"original",1)
            r=rec.close()
            self.assertEqual(r["recorder_integrity"],"INCOMPLETE")
            self.assertIn("OSError",r["writer_error"])
            self.assertEqual(r["written"],0)
            self.assertEqual(r["release_status"],"HOLD_INDEPENDENT_QA_REQUIRED")
    def test_legacy_historical_join_not_waived(self):
        self.assertEqual(classify("E_PENDING_ROBOT_POSE_STALE"),FaultClass.MIXED)
        self.assertEqual(classify("E_POSE_QUEUE_OVERFLOW:robot"),FaultClass.MIXED)
        self.assertEqual(classify("ARCH_RAW_WRITE_ERROR"),FaultClass.RECORDER)
if __name__=="__main__":unittest.main()
