import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_terminal import *

class Tests(unittest.TestCase):
    def fixture(self):
        plan=dict(repository=REPO,branch=BRANCH,activation=False)
        product=dict(branch=PRODUCT,product_acceptance=False,owner_acceptance="HOLD",goal_pass=False,
            automation_activation=False,policy=dict(qa_full="PRESERVE",dynamic_dishes=3,gui=True,
            sentinelx_job_timeout_s=1200,paid_fallback=False),next=dict(status="READY_G01",claim=None,job=None))
        return plan,product
    def test_snapshot(self):
        p,q=self.fixture(); args=dict(product_head="a"*40,current_head="a"*40,active_ci=0,running_jobs=0,lock_proven_free=False)
        reg=expected_registry()
        self.assertEqual(snapshot(reg,p,q,**args)["status"],"HOLD_HOST_LOCK_UNVERIFIED")
        self.assertEqual(snapshot(reg,p,q,**(args|dict(lock_proven_free=True)))["status"],"READONLY_NEXT_ELIGIBLE")
        q["next"]["claim"]={"id":"one"}
        self.assertEqual(snapshot(reg,p,q,**args)["status"],"WAIT_EXISTING_CLAIM_TERMINAL")
        with self.assertRaisesRegex(ValueError,"STALE_HEAD"):
            snapshot(reg,p,q,**(args|dict(current_head="b"*40)))
        with self.assertRaisesRegex(ValueError,"REGISTRY_DRIFT"):
            snapshot(reg|dict(activation=True),p,q,**args)
    def event(self):
        e=dict(repo=REPO,branch=PRODUCT,workflow_path=WORKFLOW,scope_id=SCOPE,stage_id="G01",
            source_sha="a"*40,ledger_head="b"*40,reviewer_sha="c"*40,claim_id="claim",
            event_kind="CI",run_id="123",run_attempt=1,job_id="456",status="PASS",exit_code=0,
            first_fault="",started_at="2026-12-04T00:00:00Z",finished_at="2026-12-04T00:00:01Z",
            artifact_sha256=sha(b"zip"),receipt_sha256=sha(b"receipt"),evidence_summary={},product_acceptance=False)
        return e,{k:e[k] for k in IDENTITY}
    def test_claim_and_duplicate(self):
        e,c=self.event(); reg=expected_registry(); args=dict(current_head=e["ledger_head"])
        result=classify_delivery(reg,e,c,**args)
        self.assertEqual(result["status"],"PENDING_INDEPENDENT_JOIN")
        self.assertFalse(result["dispatch_authorized"])
        self.assertEqual(classify_delivery(reg,e,c,**args,previous_digest=result["digest"])["status"],"DUPLICATE_NOOP")
        self.assertEqual(classify_delivery(reg,e,c,**args,previous_digest="x")["status"],"HOLD_CONFLICT")
        with self.assertRaisesRegex(ValueError,"CLAIM_REQUIRED"):
            classify_delivery(reg,e,None,**args)
        for changed in (dict(branch=BRANCH),dict(stage_id="G02"),dict(run_attempt=2),dict(claim_id="other")):
            with self.assertRaises(ValueError): classify_delivery(reg,e|changed,c,**args)
    def test_raw_join(self):
        e,c=self.event(); reg=expected_registry()
        for kind in ("CI","LOCAL"):
            e["event_kind"]=c["event_kind"]=kind
            t=e|dict(terminal=True,raw_integrity_verified=True)
            args=dict(current_head=e["ledger_head"],trusted=t,artifact_bytes=b"zip",receipt_bytes=b"receipt")
            self.assertEqual(compare_raw_join(reg,e,c,**args)["status"],"MVP_STATIC_JOIN_MATCH")
            for bad in (dict(artifact_bytes=b"bad"),dict(receipt_bytes=b"bad"),dict(trusted=t|dict(raw_integrity_verified=False))):
                with self.assertRaises(ValueError): compare_raw_join(reg,e,c,**(args|bad))
    def test_unregistered_stage_and_stale_head(self):
        e,c=self.event();reg=expected_registry()
        with self.assertRaisesRegex(ValueError,"STALE_HEAD"): validate_terminal(reg,e,c,current_head="c"*40)
        e["stage_id"]=c["stage_id"]="G02"
        with self.assertRaisesRegex(ValueError,"STAGE_UNREGISTERED"): validate_terminal(reg,e,c,current_head=e["ledger_head"])

if __name__=="__main__": unittest.main()
