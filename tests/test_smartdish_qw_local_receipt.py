import tempfile,unittest,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_local_receipt import *
from smartdish_qw_local_spool import Spool
from smartdish_qw_terminal import *
class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.state=self.root/"state";self.state.mkdir()
        self.pin="a"*40;self.run="20261203T020000Z-123"
    def begin(self):return start(self.state,self.pin,self.run)
    def end(self,rc=0,consent=True):return finish(self.state,self.pin,self.run,rc,consent)
    def test_legacy_schema(self):
        self.begin();r=self.end()
        self.assertEqual(set(r),{"source_sha","run_id","exit_code","consent_entered","owner_acceptance"})
        self.assertEqual(json.loads((self.state/TERMINAL).read_text()),r)
    def test_unresolved_crash(self):
        self.begin();r=inspect(self.state,self.pin,self.run)
        self.assertEqual(r["status"],"HOLD_RUNTIME_UNRESOLVED")
        self.assertFalse((self.state/TERMINAL).exists())
    def test_missing_terminal_idle(self):
        self.begin();r=inspect(self.state,self.pin,self.run,True)
        self.assertEqual(r["status"],"HOLD_MISSING_TERMINAL")
        self.assertFalse(r["dispatch_authorized"])
    def test_terminal_pending_qa(self):
        self.begin();self.end();r=inspect(self.state,self.pin,self.run)
        self.assertEqual(r["status"],"TERMINAL_PRESENT_PENDING_RAW_JOIN")
        self.assertFalse(r["product_acceptance"])
    def test_failure(self):
        self.begin();self.end(125,False)
        self.assertEqual(inspect(self.state,self.pin,self.run)["exit_code"],125)
    def test_duplicate_start(self):
        self.begin()
        with self.assertRaisesRegex(ValueError,"START_ALREADY_EXISTS"):self.begin()
    def test_duplicate_finish(self):
        self.begin();a=self.end();before=(self.state/TERMINAL).read_bytes()
        self.assertEqual(self.end(),a);self.assertEqual((self.state/TERMINAL).read_bytes(),before)
    def test_conflicting_finish(self):
        self.begin();self.end()
        with self.assertRaisesRegex(ValueError,"TERMINAL_CONFLICT"):self.end(1)
    def test_wrong_pin(self):
        self.begin()
        with self.assertRaisesRegex(ValueError,"RECEIPT_IDENTITY"):inspect(self.state,"b"*40,self.run)
    def test_spool_binding(self):
        self.begin();self.end(125,False);archive=self.root/"archive";archive.write_bytes(b"fixture")
        r=inspect(self.state,self.pin,self.run);spool=Spool(self.root/"spool")
        e=dict(repo=REPO,branch=BRANCH,workflow_path=WORKFLOW,event_kind="LOCAL",source_sha=self.pin,
          ledger_head="b"*40,stage_id=STAGE,scope_id=SCOPE,claim_id="c1",run_id=self.run,
          run_attempt=1,job_id="j1",status="FAIL",exit_code=125,first_fault="FIXTURE",
          started_at="2026-12-03T02:00:00Z",finished_at="2026-12-03T02:01:00Z",
          artifact_sha256=sha(b"fixture"),receipt_sha256=r["receipt_sha256"],
          reviewer_sha="d"*40,evidence_summary={},product_acceptance=False)
        self.assertEqual(enqueue_terminal(spool,self.state,e,archive),"PENDING")
        self.assertEqual(enqueue_terminal(spool,self.state,e,archive),"DUPLICATE_NOOP")
        e["exit_code"]=1
        with self.assertRaisesRegex(ValueError,"ENVELOPE_RECEIPT_MISMATCH"):enqueue_terminal(spool,self.state,e,archive)
