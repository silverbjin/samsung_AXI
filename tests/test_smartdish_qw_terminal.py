import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_terminal import *
class TerminalTests(unittest.TestCase):
    def setUp(self):
        self.e=dict(repo=REPO,branch=BRANCH,workflow_path=WORKFLOW,event_kind="CI",
            source_sha="a"*40,ledger_head="b"*40,stage_id=STAGE,scope_id=SCOPE,
            claim_id="c1",run_id="123",run_attempt=1,job_id="456",status="PASS",
            exit_code=0,first_fault="",started_at="2026-12-03T01:00:00Z",
            finished_at="2026-12-03T01:01:00Z",artifact_sha256=sha(b"zip"),
            receipt_sha256=sha(b"receipt"),reviewer_sha="d"*40,
            evidence_summary={},product_acceptance=False)
        self.t=dict(self.e,terminal=True,expired=False,zip_crc_verified=True)
    def test_positive(self):
        self.assertEqual(join_ci(self.e,self.t,b"zip",b"receipt")["status"],"STATIC_JOIN_MATCH")
    def test_duplicate(self):
        d=compare_delivery(self.e)
        self.assertEqual(compare_delivery(self.e,d["digest"])["status"],"DUPLICATE_NOOP")
    def test_conflict(self):
        d=compare_delivery(self.e);self.e["evidence_summary"]={"x":1}
        self.assertEqual(compare_delivery(self.e,d["digest"])["status"],"HOLD_CONFLICT")
    def test_wrong_identity(self):
        for k,v in [("branch","main"),("repo","x/y"),("workflow_path","wrong"),
                    ("source_sha","c"*40),("run_attempt",2),("job_id","789"),("claim_id","c2")]:
            with self.subTest(k=k):
                e=dict(self.e,**{k:v})
                with self.assertRaises(ValueError):join_ci(e,self.t,b"zip",b"receipt")
    def test_hash(self):
        for a,r in [(b"bad",b"receipt"),(b"zip",b"bad")]:
            with self.assertRaises(ValueError):join_ci(self.e,self.t,a,r)
    def test_expired(self):
        self.t["expired"]=True
        with self.assertRaises(ValueError):join_ci(self.e,self.t,b"zip",b"receipt")
    def test_crc(self):
        self.t["zip_crc_verified"]=False
        with self.assertRaises(ValueError):join_ci(self.e,self.t,b"zip",b"receipt")
    def test_pending(self):
        self.t["terminal"]=False
        with self.assertRaises(ValueError):join_ci(self.e,self.t,b"zip",b"receipt")
    def test_pass_conflict(self):
        self.e["exit_code"]=1
        with self.assertRaises(ValueError):validate(self.e)
    def test_product_acceptance(self):
        self.e["product_acceptance"]=True
        with self.assertRaises(ValueError):validate(self.e)
    def test_missing_field(self):
        del self.e["receipt_sha256"]
        with self.assertRaises(ValueError):validate(self.e)
    def test_attempt_bool(self):
        self.e["run_attempt"]=True
        with self.assertRaises(ValueError):validate(self.e)
    def test_time(self):
        self.e["finished_at"]="2026-12-03T00:00:00Z"
        with self.assertRaises(ValueError):validate(self.e)
    def test_no_dispatch(self):
        self.assertFalse(compare_delivery(self.e)["dispatch_authorized"])
        self.assertFalse(join_ci(self.e,self.t,b"zip",b"receipt")["dispatch_authorized"])
