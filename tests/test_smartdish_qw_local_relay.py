import sys,unittest,copy,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_local_dispatch import *
from smartdish_qw_local_relay import refname
from smartdish_qw_copilot_scope import admit,SCOPE,STAGE
class LocalTests(unittest.TestCase):
    def setUp(self):
        self.m=dict(schema=1,repo=REPO,branch=BRANCH,source_sha="a"*40,ledger_head="b"*40,
           qualification_run=123,receiver_run=124,receiver_artifact_sha256="c"*64,
           ci_artifact_sha256="d"*64,ci_receipt_sha256="e"*64,host=HOST,
           claim_id="transport-123-124",run_id="20261203T020000Z-124",
           mode="INERT_LOCAL_TRANSPORT",product_acceptance=False)
        self.e=envelope(self.m,"2026-12-03T02:00:00Z","2026-12-03T02:00:01Z","f"*64,"1"*64)
    def test_admit(self):
        self.assertFalse(admit_mailbox(self.m,self.m,"b"*40,HOST)["motion_authorized"])
    def test_wrong_host(self):
        with self.assertRaisesRegex(ValueError,"HOST"):admit_mailbox(self.m,self.m,"b"*40,"other")
    def test_stale(self):
        with self.assertRaisesRegex(ValueError,"STALE_HEAD"):admit_mailbox(self.m,self.m,"c"*40,HOST)
    def test_mailbox_conflict(self):
        m=dict(self.m,claim_id="wrong")
        with self.assertRaisesRegex(ValueError,"MAILBOX_MISMATCH"):admit_mailbox(m,self.m,"b"*40,HOST)
    def test_no_product_mode(self):
        m=dict(self.m,mode="PRODUCT")
        with self.assertRaisesRegex(ValueError,"MODE"):admit_mailbox(m,m,"b"*40,HOST)
    def test_bound_event(self):
        eid,digest=check_envelope(self.m,self.e)
        self.assertEqual(len(eid),64);self.assertEqual(len(digest),64)
        self.assertEqual(refname(eid),"refs/heads/ci/qw-copilot-local-"+eid)
    def test_no_pass(self):
        e=dict(self.e,status="PASS",first_fault="")
        with self.assertRaisesRegex(ValueError,"STAGE_SCOPE"):validate(e)
    def test_no_qa(self):
        e=copy.deepcopy(self.e);e["evidence_summary"]["raw_qa"]=True
        with self.assertRaisesRegex(ValueError,"ENVELOPE_MAILBOX_MISMATCH"):check_envelope(self.m,e)
    def test_no_product_scope(self):
        e=dict(self.e,stage_id=STAGE,scope_id=SCOPE)
        with self.assertRaisesRegex(ValueError,"ENVELOPE_MAILBOX_MISMATCH"):check_envelope(self.m,e)
    def test_no_extra_payload(self):
        e=copy.deepcopy(self.e);e["evidence_summary"]["raw"]="forbidden"
        with self.assertRaisesRegex(ValueError,"ENVELOPE_MAILBOX_MISMATCH"):check_envelope(self.m,e)
    def test_invalid_ref(self):
        with self.assertRaisesRegex(ValueError,"EVENT_ID"):refname("../main")
