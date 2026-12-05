import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_copilot_reconcile import *
from smartdish_qw_terminal import TRANSPORT_STAGE,WORKFLOW,SCOPE,STAGE
class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.parent="b"*40
        self.plan=dict(repository=REPO,branch=BRANCH,activation=False,
             units=[{"status":"READY","report":None,"evidence":[]} for _ in range(10)])
        self.e=dict(repo=REPO,branch=BRANCH,workflow_path=WORKFLOW,event_kind="LOCAL",
            source_sha="a"*40,ledger_head=self.parent,stage_id=TRANSPORT_STAGE,scope_id=TRANSPORT_SCOPE,
            claim_id="fixture",run_id="r1",run_attempt=1,job_id="j1",status="HOLD",
            exit_code=0,first_fault="INERT",started_at="2026-12-03T02:00:00Z",
            finished_at="2026-12-03T02:00:01Z",artifact_sha256="c"*64,receipt_sha256="d"*64,
            reviewer_sha="a"*40,evidence_summary={"transport_only":True},product_acceptance=False)
        self.proof()
    def proof(self):
        self.p=dict(status="TRANSPORT_ACK_ONLY",event_id=event_id(self.e),digest=sha(canonical(self.e)),
            source_sha=self.e["source_sha"],artifact_sha256=self.e["artifact_sha256"],
            receipt_sha256=self.e["receipt_sha256"],ack_artifact_sha256="e"*64,
            raw_qa=False,product_acceptance=False)
    def decide(self):return decide(self.plan,self.e,self.p,self.parent)
    def test_transport_report_only(self):
        self.assertEqual(self.decide()["route"],"REPORT_TRANSPORT_ONLY")
        self.assertFalse(self.decide()["dispatch_authorized"])
    def test_atomic_payload(self):
        p,report,body=prepare_report(self.plan,self.e,self.p,self.parent)
        self.assertNotIn(JOURNAL,self.plan);self.assertIn(event_id(self.e),p[JOURNAL]["processed"])
        self.assertTrue(report.endswith("_EDU_KO.md"));self.assertIn("REPORT_TRANSPORT_ONLY",body)
        self.assertFalse(p["activation"])
    def test_duplicate(self):
        self.plan,_,_=prepare_report(self.plan,self.e,self.p,self.parent)
        self.assertEqual(self.decide()["route"],"DUPLICATE_NOOP")
    def test_conflict(self):
        self.plan,_,_=prepare_report(self.plan,self.e,self.p,self.parent)
        self.e["evidence_summary"]["x"]=1;self.proof()
        self.assertEqual(self.decide()["route"],"HOLD_CONFLICT")
    def test_pending_resume(self):
        self.plan[JOURNAL]=dict(schema=1,processed={},pending_report=dict(event_id=event_id(self.e),digest=sha(canonical(self.e)),parent_head=self.parent))
        self.assertEqual(self.decide()["route"],"REPORT_TRANSPORT_ONLY")
    def test_pending_other(self):
        self.plan[JOURNAL]=dict(schema=1,processed={},pending_report=dict(event_id="f"*64,digest="e"*64,parent_head=self.parent))
        self.assertEqual(self.decide()["route"],"HOLD_PENDING_REPORT")
    def test_pending_stale(self):
        self.plan[JOURNAL]=dict(schema=1,processed={},pending_report=dict(event_id=event_id(self.e),digest=sha(canonical(self.e)),parent_head="f"*40))
        self.assertEqual(self.decide()["route"],"HOLD_STALE_REPORT")
    def test_no_qa(self):
        self.p["raw_qa"]=True
        with self.assertRaisesRegex(ValueError,"TRANSPORT_ACK"):self.decide()
    def test_bad_proof(self):
        self.p["artifact_sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"INDEPENDENT_PROOF"):self.decide()
    def test_active_rejected(self):
        self.plan["activation"]=True
        with self.assertRaisesRegex(ValueError,"INACTIVE_PLAN_ONLY"):self.decide()
    def regular(self,status,kind):
        self.e.update(scope_id=SCOPE,stage_id=STAGE,event_kind=kind,status=status,
                      first_fault="" if status=="PASS" else "FIXTURE_FAULT",
                      exit_code=1 if status=="FAIL" else 0,evidence_summary={})
        self.proof();self.p["status"]="VERIFIED_CI" if kind=="CI" else "VERIFIED_LOCAL_RAW"
    def test_fail_hold(self):
        self.regular("FAIL","CI")
        self.assertEqual(self.decide()["route"],"HOLD_REPAIR_SCOPE_AND_BUDGET")
    def test_pass_ci_hold(self):
        self.regular("PASS","CI")
        self.assertEqual(self.decide()["route"],"HOLD_LOCAL_ACTIVATION")
    def test_local_unverified(self):
        self.regular("PASS","LOCAL")
        self.assertEqual(self.decide()["route"],"HOLD_UNVERIFIED")
    def test_local_report(self):
        self.regular("PASS","LOCAL");self.p["raw_qa"]=True
        self.assertEqual(self.decide()["route"],"REPORT_LOCAL_INACTIVE")
    def test_stale_regular(self):
        self.regular("PASS","CI");self.parent="f"*40
        self.assertEqual(self.decide()["route"],"HOLD_STALE_HEAD")

    def test_late_ack_preserves_goal_first_hold(self):
        self.plan["product_batch_handoff"]=dict(additional_retry="FROZEN_GOAL_FIRST")
        p,_,body=prepare_report(self.plan,self.e,self.p,self.parent)
        self.assertEqual(p["next"],dict(unit="U04",status=HANDOFF_HOLD))
        self.assertIn(HANDOFF_HOLD,body);self.assertFalse(p["activation"])

    def test_late_ack_preserves_p4_owner_wait(self):
        self.plan["product_batch_handoff"]=dict(additional_retry="FROZEN_GOAL_FIRST")
        self.plan["product_p4_handoff"]=dict(owner_authorization="OWNER_APPROVED_P3_FREEZE_P4_TRANSITION_20261203")
        self.plan["next"]=dict(unit="U04",status="WAIT_P4_EXISTING_PRODUCT_CLAIM_TERMINAL_JOIN")
        p,_,body=prepare_report(self.plan,self.e,self.p,self.parent)
        self.assertEqual(p["next"],self.plan["next"])
        self.assertFalse(p["activation"])
