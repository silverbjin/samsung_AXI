import sys,unittest,tempfile,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_local_recover import *
from smartdish_qw_local_dispatch import envelope
from smartdish_qw_terminal import sha,canonical,event_id

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"20261203T020000Z-123";self.root.mkdir()
        self.m=dict(schema=1,repo=REPO,branch=BRANCH,source_sha="a"*40,ledger_head="b"*40,
            qualification_run=122,receiver_run=123,receiver_artifact_sha256="c"*64,
            ci_artifact_sha256="d"*64,ci_receipt_sha256="e"*64,host=HOST,
            claim_id="transport-122-123",run_id=self.root.name,mode="INERT_LOCAL_TRANSPORT",product_acceptance=False)
        self.arc=self.root/"transport.tar";self.arc.write_bytes(b"raw")
        self.receipt=self.root/"terminal_receipt.json";self.receipt.write_bytes(b"receipt")
        self.e=envelope(self.m,"2026-12-03T02:00:00Z","2026-12-03T02:00:01Z",sha(b"raw"),sha(b"receipt"))
        self.eid=event_id(self.e);self.digest=sha(canonical(self.e))
        self.rec=dict(schema=1,mailbox=self.m,event=self.e,event_id=self.eid,digest=self.digest)
        self.sp=Spool(self.root/"spool");self.sp.enqueue(self.e,self.arc,self.receipt)
        self.row=dict(id=42,run_attempt=1,head_sha="b"*40,head_branch=BRANCH,event="workflow_dispatch",
            repository={"full_name":REPO},head_repository={"full_name":REPO},path=ACK_WORKFLOW,
            display_title=TITLE+self.eid,status="completed",conclusion="success")
        self.rows=[self.row];self.total=None;self.calls=[]
        self.plan=dict(repository=REPO,branch=BRANCH,activation=False,
            units=[{"evidence":[]} for _ in range(10)])
        self.commit="f"*40
    def get(self,p):
        self.calls.append(p)
        if p.startswith("actions/workflows/"):v={"total_count":len(self.rows) if self.total is None else self.total,"workflow_runs":self.rows}
        elif p=="git/ref/heads/"+BRANCH:v={"object":{"sha":"b"*40}}
        elif p.startswith("git/ref/heads/ci/"):v={"object":{"sha":self.commit}}
        elif p=="commits/"+self.commit:v={"sha":self.commit,"parents":[{"sha":"b"*40}],"files":[{"filename":".github/smartdish/qw_copilot/local_transport_receipt.json","status":"added"}]}
        elif p.startswith("contents/"):
            import base64
            raw=canonical(self.plan if p.startswith("contents/"+PLAN) else self.rec)
            v={"encoding":"base64","size":len(raw),"content":base64.b64encode(raw).decode()}
        else:raise AssertionError(p)
        return canonical(v)
    def discover(self):return discover_ack(self.rec,self.get)["route"]
    def join(self,sp,eid,commit,run,get):
        self.calls.append("JOIN")
        return {"status":sp.acknowledge(eid,self.digest,"a"*64)}
    def seal(self,parent,eid,commit,run,run_id,get):
        self.calls.append("SEAL")
        return {"status":"ATOMIC_REPORT_COMMIT_VERIFIED"}
    def recover(self):return recover_one(self.root,self.eid,self.get,self.join,self.seal)["route"]
    def test_ack_discovery(self):self.assertEqual(self.discover(),"ACK_READY")
    def test_no_match(self):
        self.rows=[];self.assertEqual(self.discover(),"HOLD_ACK_NOT_DISCOVERED")
    def test_duplicate(self):
        self.rows.append(dict(self.row,id=43));self.assertEqual(self.discover(),"HOLD_ACK_DUPLICATE")
    def test_wrong_sha(self):
        self.row["head_sha"]="c"*40;self.assertEqual(self.discover(),"HOLD_ACK_IDENTITY")
    def test_attempt(self):
        self.row["run_attempt"]=2;self.assertEqual(self.discover(),"HOLD_ACK_IDENTITY")
    def test_queued(self):
        self.row["status"]="queued";self.assertEqual(self.discover(),"WAIT_ACK")
    def test_red(self):
        self.row["conclusion"]="failure";self.assertEqual(self.discover(),"HOLD_ACK_RED")
    def test_truncated(self):
        self.total=101;self.assertEqual(self.discover(),"HOLD_ACK_LIST_TRUNCATED")
    def test_pending_recovery(self):
        self.assertEqual(self.recover(),"RECOVERED_EXISTING_EVENT")
        self.assertEqual(self.sp.pending(),[]);self.assertIn("JOIN",self.calls);self.assertIn("SEAL",self.calls)
    def test_ack_before_seal(self):
        self.sp.acknowledge(self.eid,self.digest,"a"*64)
        self.assertEqual(self.recover(),"RECOVERED_EXISTING_EVENT")
    def test_sealed_noop(self):
        self.sp.acknowledge(self.eid,self.digest,"a"*64)
        self.plan["reconcile_journal"]=dict(schema=1,processed={self.eid:dict(digest=self.digest,
            report="docs/reports/smartdish/e/automation/QW_COPILOT_U06_"+self.eid+"_EDU_KO.md",route="REPORT_TRANSPORT_ONLY")},pending_report=None)
        self.assertEqual(self.recover(),"ALREADY_SEALED_NOOP")
        self.assertNotIn("JOIN",self.calls);self.assertNotIn("SEAL",self.calls)
    def test_no_receipt_no_dispatch(self):
        self.rows=[]
        self.assertEqual(self.recover(),"HOLD_ACK_NOT_DISCOVERED")
        self.assertNotIn("JOIN",self.calls);self.assertNotIn("SEAL",self.calls)
    def test_raw_tamper(self):
        self.arc.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"RAW_HASH"):self.recover()
    def test_legacy_ack(self):
        self.rows=[];self.plan["units"][4]["evidence"]=[dict(event_id=self.eid,receipt_commit=self.commit,ack_run=42)]
        self.assertEqual(self.recover(),"RECOVERED_EXISTING_EVENT")
    def test_lock(self):
        with (self.sp.root/".recovery-lock").open("wb") as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.recover(),"WAIT_RECOVERY_LOCK")
