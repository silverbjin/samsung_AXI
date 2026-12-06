import tempfile,unittest,sys,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_terminal import *
from smartdish_qw_local_spool import Spool
class SpoolTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.spool=Spool(self.root/"spool")
        self.archive=self.root/"raw.tar";self.archive.write_bytes(b"raw")
        self.receipt=self.root/"receipt.json";self.receipt.write_bytes(b"receipt")
        self.e=dict(repo=REPO,branch=BRANCH,workflow_path=WORKFLOW,event_kind="LOCAL",
            source_sha="a"*40,ledger_head="b"*40,stage_id=STAGE,scope_id=SCOPE,
            claim_id="c1",run_id="r1",run_attempt=1,job_id="j1",status="PASS",exit_code=0,
            first_fault="",started_at="2026-12-03T01:00:00Z",
            finished_at="2026-12-03T01:01:00Z",artifact_sha256=sha(b"raw"),
            receipt_sha256=sha(b"receipt"),reviewer_sha="d"*40,
            evidence_summary={},product_acceptance=False)
    def put(self): return self.spool.enqueue(self.e,self.archive,self.receipt)
    def ack(self,rejected=False):
        return self.spool.acknowledge(event_id(self.e),sha(canonical(self.e)),"e"*64,rejected)
    def test_pending_restart(self):
        self.assertEqual(self.put(),"PENDING")
        self.assertEqual(len(Spool(self.spool.root).pending()),1)
    def test_duplicate(self):
        self.put();self.assertEqual(self.put(),"DUPLICATE_NOOP")
        self.assertEqual(len(self.spool.pending()),1)
    def test_conflict(self):
        self.put();self.e["evidence_summary"]={"drift":1}
        self.assertEqual(self.put(),"HOLD_CONFLICT")
    def test_raw_mismatch(self):
        self.archive.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"RAW_HASH"):self.put()
    def test_ack_and_restart(self):
        self.put();self.assertEqual(self.ack(),"ACKED")
        self.assertEqual(Spool(self.spool.root).pending(),[])
        self.assertEqual(self.ack(),"DUPLICATE_NOOP")
        self.assertEqual(self.put(),"DUPLICATE_NOOP")
    def test_reject(self):
        self.put();self.assertEqual(self.ack(True),"REJECTED")
        with self.assertRaisesRegex(ValueError,"ACK_CONFLICT"):self.ack(False)
    def test_wrong_ack(self):
        self.put()
        with self.assertRaisesRegex(ValueError,"ACK_EVENT_DIGEST"):
            self.spool.acknowledge(event_id(self.e),"f"*64,"e"*64)
    def test_corruption(self):
        self.put();p=self.spool.root/(event_id(self.e)+".json")
        r=json.loads(p.read_text());r["event"]["evidence_summary"]={"x":1}
        p.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,"RECORD_DIGEST"):self.spool.pending()
    def test_partial_temp_ignored(self):
        (self.spool.root/".pending-crash").write_bytes(b"{")
        self.assertEqual(self.spool.pending(),[])
    def test_failure_receipt(self):
        self.e.update(status="FAIL",exit_code=124,first_fault="TIMEOUT")
        self.assertEqual(self.put(),"PENDING")
    def test_permission(self):
        os.chmod(self.spool.root,0o755)
        with self.assertRaisesRegex(ValueError,"SPOOL_PERMISSIONS"):Spool(self.spool.root)
    def test_raw_not_modified(self):
        self.put();self.ack()
        self.assertEqual(self.archive.read_bytes(),b"raw")
        self.assertEqual(self.receipt.read_bytes(),b"receipt")
