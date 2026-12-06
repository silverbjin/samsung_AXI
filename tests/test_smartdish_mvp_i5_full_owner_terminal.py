import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_full_owner_terminal import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.e=dict(event_id="x",job="j",claim_id="c",run_id="r",source_sha="s",review_sha256="h",product_commit="p",next_preparation=dict(next_detail="NEXT"))
        self.p=dict(repository=REPO,branch=CONTROLLER,activation=False,mvp_runtime_lightweight=dict(next=WAIT,active_local_diagnostic=None,activation=False,dispatch_authorized=False,repair_authorized=False,i5_full_owner_direct_job=dict(status="WAIT_TERMINAL_JOIN",job_id="j",claim_id="c",run_id="r",source_sha="s")))
    def test_terminal(self):
        p,s=transition(self.p,self.e);self.assertEqual(s,"I5_FULL_OWNER_TERMINAL_CLOSED_NEXT_PREPARED");self.assertEqual(p["mvp_runtime_lightweight"]["next"],NEXT)
        q,s=transition(copy.deepcopy(p),self.e);self.assertEqual(s,"DUPLICATE_NOOP");self.assertEqual(q,p)
    def test_legacy_running_requires_sealed_exact_receipt(self):
        a=self.p["mvp_runtime_lightweight"]["i5_full_owner_direct_job"]
        a.update(status="RUNNING",closed=False,dispatch_authorized=False,product_acceptance=False)
        with self.assertRaisesRegex(ValueError,"I5_FULL_LEGACY_RECEIPT"):transition(self.p,self.e)
        e=dict(self.e,kind="i5_full_owner_terminal",dispatch_authorized=False,product_acceptance=False,review_sha256="a"*64,evidence_sha256="b"*64,product_commit="c"*40)
        p,state=transition(self.p,e);self.assertEqual(state,"I5_FULL_OWNER_TERMINAL_CLOSED_NEXT_PREPARED")
        self.assertTrue(p["mvp_runtime_lightweight"]["i5_full_owner_direct_job"]["closed"])
        self.assertEqual(transition(p,e),(p,"DUPLICATE_NOOP"))
        with self.assertRaisesRegex(ValueError,"I5_FULL_ACTIVE"):transition(self.p,dict(e,job="wrong"))
        a["dispatch_authorized"]=True
        with self.assertRaisesRegex(ValueError,"I5_FULL_LEGACY_RECEIPT"):transition(self.p,e)
    def test_wrong_job(self):
        with self.assertRaisesRegex(ValueError,"I5_FULL_ACTIVE"):transition(self.p,self.e|{"job":"wrong"})
    def test_conflict(self):
        p,_=transition(self.p,self.e)
        with self.assertRaisesRegex(ValueError,"I5_FULL_CONFLICT"):transition(p,self.e|{"review_sha256":"different"})
    def step2ms_rows(self,success):
        source="a"*40;run="20261206T000000Z-500";job="job_"+"a"*12
        c=dict(purpose=SCOPE,id="step2",run_id=run,diagnostic_scope="P00_BULLET_NATIVE_PRODUCT_QA",p01_contact_native=True,p02_solver_affinity=[12,13],physics_step_ns=2000000,probe_scope=dict(collision_detector="bullet"))
        r=dict(source_sha=source,run_id=run,product_acceptance=False,physical="HOLD",terminal_sha256="b"*64,archive_sha256="c"*64,review="HOLD_TERMINAL_REVIEW_INCOMPLETE",first_error="ARCH_STARTUP_DATA_CHILD")
        detail="I5_STEP2MS_TERMINAL_RED_REVIEW"
        if success:
            detail="I5_STEP2MS_RTF80_OFF_REVIEW"
            r.update(review="PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN",scope="STEP2MS_P02_PHYSICS_DIAGNOSTIC",phases={k:{} for k in ("TO_TABLE","TO_RETURN","TO_HOME")},detector=dict(detector="bullet"),terminal=dict(exit_code=0),first_error=None,metric=dict(result="RTF80_METRIC_PASS"),dds_cross=dict(checks=dict(no_loss=True)),strict_physics=dict(strict_result={"pass":True}),contact_projection=dict(rows=10,receipt=dict(complete=True,projection_kind=2,failed=0,decoded=10,attempted=10)),effective_qos_verified=False,native_active_aggregate=.82,solver_affinity=dict(topology=dict(pair=[12,13]),rows=10,observed_cpus=[12],active_window_samples=dict(TO_TABLE=1,TO_RETURN=1,TO_HOME=1)),step2ms_evidence=dict(expected_step_ns=2000000,source_sha=source,run_id=run,product_acceptance=False,native_samples={k:100 for k in ("TO_TABLE","TO_RETURN","TO_HOME","ALL_ACTIVE")}))
        e=dict(closed_claim=c,closed_job=dict(id=job,release_sha=source),job_id=job,scope=SCOPE,run_id=run,source_sha=source,review=r,product_acceptance=False,physical="HOLD",goal_pass=False,owner_acceptance="HOLD",review_sha256="d"*64,next_detail=detail)
        l=dict(next=dict(status=NEXT,claim=None,job=None),owner_acceptance="HOLD",goal_pass=False,product_acceptance=False,integrated_profile=dict(i5=dict(full_owner_terminal=dict(review_sha256=e["review_sha256"],job_id=job,next_detail=detail))))
        return e,l,job
    def test_step2ms_terminal_distinct(self):
        for ok in (True,False):
            e,l,j=self.step2ms_rows(ok)
            v=verify(json.dumps(e).encode(),l,"e"*40,j)
            self.assertEqual(v["next_preparation"]["next_detail"],e["next_detail"])
        e,l,j=self.step2ms_rows(True);e["review"]["step2ms_evidence"]["native_samples"]["TO_RETURN"]=79
        with self.assertRaisesRegex(ValueError,"STEP2MS_EVIDENCE"):verify(json.dumps(e).encode(),l,"e"*40,j)
    def test_step2ms_reject_legacy_label(self):
        e,l,j=self.step2ms_rows(False);e["next_detail"]="I5_P02_TERMINAL_RED_REVIEW";l["integrated_profile"]["i5"]["full_owner_terminal"]["next_detail"]=e["next_detail"]
        with self.assertRaisesRegex(ValueError,"P00_RED_NEXT"):verify(json.dumps(e).encode(),l,"e"*40,j)
    def test_bridge_split_terminal_proof(self):
        e,l,j=self.step2ms_rows(True)
        c=e["closed_claim"];r=e["review"];c["bridge_partition"]="CONTACT_ONLY_SEPARATE_BRIDGE_V1"
        r["step2ms_evidence"]["bridge_partition"]=dict(scope=c["bridge_partition"],source_sha=r["source_sha"],run_id=r["run_id"],checked_topics=46,core_topics=18,contact_topics=28,product_acceptance=False,process_ids=[100,101],manifest_sha256="a"*64,graph_sha256="b"*64)
        v=verify(json.dumps(e).encode(),l,"e"*40,j)
        self.assertEqual(v["next_preparation"]["bridge_partition"],c["bridge_partition"])
        r["step2ms_evidence"]["bridge_partition"]["checked_topics"]=45
        with self.assertRaisesRegex(ValueError,"BRIDGE_SPLIT_EVIDENCE"):verify(json.dumps(e).encode(),l,"e"*40,j)
if __name__=="__main__":unittest.main()
