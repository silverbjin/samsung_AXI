"""Focused actual local IPC, lifecycle identity and derived writer tests."""
import gzip,hashlib,json,os,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_identity_channel import pair,send,IdentityInbox,HeartbeatReceiver,heartbeat_state
from smartdish_e_arch_safety_writer import SafetyWriter
ID=dict(source_sha="a"*40,run_id="fixture",request_id="req",leg="TO_TABLE",goal_uuid="b"*32)
def ev(seq,kind,**kw):return ID|dict(seq=seq,kind=kind,steady_ns=seq,**kw)
class TestChannel(unittest.TestCase):
    def test_actual_socket_and_exact_lifecycle(self):
        a,b=pair();calls=[];box=IdentityInbox(ID["source_sha"],ID["run_id"],lambda i,x:calls.append((i,x)) or True,lambda i:calls.append(i) or True)
        try:
            for row in (ev(1,"accepted",loaded_ids=[]),ev(2,"terminal",terminal_status="SUCCEEDED"),ev(3,"stop_verified",terminal_status="SUCCEEDED")):
                send(a,row);self.assertTrue(box.receive(json.loads(b.recv(8192)),100))
            self.assertEqual(box.receipt()["event_count"],3);self.assertIsNone(box.active);self.assertEqual(len(calls),2)
        finally:a.close();b.close()
    def test_wrong_stop_id_and_sticky(self):
        box=IdentityInbox(ID["source_sha"],ID["run_id"],lambda *_:True,lambda *_:True)
        self.assertTrue(box.receive(ev(1,"accepted",loaded_ids=[]),100))
        self.assertFalse(box.receive(ev(2,"stop_verified",terminal_status="SUCCEEDED"),100))
        self.assertEqual(box.fault,"ARCH_CHANNEL_STOP_ID")
        self.assertFalse(box.receive(ev(2,"terminal",terminal_status="SUCCEEDED"),100))
    def test_wrong_source_sequence_and_goal(self):
        for row,reason in ((ev(2,"accepted",loaded_ids=[]),"ARCH_CHANNEL_EVENT_SEQUENCE"),(ev(1,"accepted",loaded_ids=[])|{"source_sha":"c"*40},"ARCH_CHANNEL_SOURCE_RUN"),(ev(1,"accepted",loaded_ids=[])|{"goal_uuid":"0"*32},"ARCH_CHANNEL_ID")):
            box=IdentityInbox(ID["source_sha"],ID["run_id"],lambda *_:True,lambda *_:True)
            self.assertFalse(box.receive(row,100));self.assertEqual(box.fault,reason)
    def test_heartbeat_states(self):
        h=dict(source_sha=ID["source_sha"],run_id=ID["run_id"],identity=ID,health_seq=2,steady_ns=1_000_000_000,motion_authorization="NONE")
        self.assertEqual(heartbeat_state(h,ID["source_sha"],ID["run_id"],ID,1_100_000_000,1),"FRESH_SHADOW")
        self.assertEqual(heartbeat_state(h,ID["source_sha"],ID["run_id"],ID,1_300_000_001,1),"STALE")
        self.assertEqual(heartbeat_state(h,ID["source_sha"],ID["run_id"],ID,1_100_000_000,2),"SEQUENCE_INVALID")
        self.assertEqual(heartbeat_state(h,ID["source_sha"],ID["run_id"],ID|{"goal_uuid":"c"*32},1_100_000_000),"ID_MISMATCH")
        self.assertEqual(heartbeat_state(None,ID["source_sha"],ID["run_id"],ID,1_100_000_000),"MISSING")
    def test_real_receiver_thread(self):
        a,b=pair()
        try:
            with tempfile.TemporaryDirectory() as d:
                rec=HeartbeatReceiver(a,d,ID["source_sha"],ID["run_id"])
                for i in range(1,4):
                    send(b,dict(source_sha=ID["source_sha"],run_id=ID["run_id"],identity=ID,health_seq=i,steady_ns=time.monotonic_ns(),motion_authorization="NONE"))
                r=rec.close();self.assertTrue(r["stopped"]);self.assertIsNone(r["error"]);self.assertEqual(r["count"],3)
                rows=list(map(json.loads,(Path(d)/"health_received.jsonl").read_text().splitlines()))
                self.assertTrue(all(x["status"]=="FRESH_SHADOW" for x in rows))
        finally:a.close();b.close()
    def test_nonblocking_overflow_explicit(self):
        a,b=pair()
        try:
            a.setsockopt(__import__("socket").SOL_SOCKET,__import__("socket").SO_SNDBUF,4096)
            failed=False
            for _ in range(1000):
                try:send(a,{"payload":"x"*2048})
                except BlockingIOError:failed=True;break
            self.assertTrue(failed)
        finally:a.close();b.close()
    def test_derived_writer_original_history(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);w=SafetyWriter(p/"tf",p/"safety")
            for i in range(1,5):self.assertTrue(w.offer(dict(health_seq=i,steady_s=float(i),pose_tf={"sample":i})))
            r=w.close();self.assertTrue(r["complete"])
            raw=gzip.decompress((p/"safety/history.jsonl.gz").read_bytes())
            self.assertEqual(hashlib.sha256(raw).hexdigest(),r["logical_sha256"])
            self.assertEqual([json.loads(x)["health_seq"] for x in raw.splitlines()],[1,2,3,4])
            self.assertEqual(len((p/"tf/history.jsonl").read_text().splitlines()),4)
if __name__=="__main__":unittest.main()
