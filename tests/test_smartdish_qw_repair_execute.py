import sys,unittest,json,subprocess,os,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_repair_execute import *
from smartdish_qw_copilot_scope import WORKFLOW
class RepairExecution(unittest.TestCase):
    def setUp(self):
        self.source="a"*40;self.controller="b"*40;self.product="c"*40
        self.plan=dict(repository=REPO,branch=BRANCH,activation=False,owner_cost_attestation=dict(
            status="OWNER_CONFIRMED_NO_CHARGE_AND_REMAINING_QUOTA",paid_fallback=False,source="OWNER_CHAT"))
        self.event=dict(repo=REPO,branch=BRANCH,workflow_path=WORKFLOW,event_kind="CI",source_sha=self.source,
            ledger_head=self.source,stage_id=STAGE,scope_id=SCOPE,claim_id="fixture",run_id="123",run_attempt=1,job_id="456",
            status="FAIL",exit_code=1,first_fault="KeyError: 'goal_uuid'",started_at="2026-12-03T00:00:00Z",
            finished_at="2026-12-03T00:00:01Z",artifact_sha256="d"*64,receipt_sha256="e"*64,reviewer_sha=self.source,
            evidence_summary={},product_acceptance=False)
        self.contract=dict(contract_id="fixture",base_sha=self.source,first_fault=self.event["first_fault"],
            target_function="transfer_identity",before='ack["goal_uuid"]',after='req["goal_uuid"]',product_acceptance=False)
        self.eid=event_id(self.event);self.a=dict(event=self.event,contract=self.contract,product_head=self.product,
            event_digest=sha(canonical(self.event)),approved_by="INDEPENDENT_PRODUCT_REVIEW",slot=1)
        self.policy=dict(schema=1,activation=True,approved_contracts=[self.a])
        self.plan["approved_repair_digest"]=sha(canonical(self.a))
        self.ctx=dict(status="READY_APPROVED_CI_REPAIR",event_id=self.eid,controller_sha=self.controller,
            product_sha=self.product,source_sha=self.source,producer_run=123,approval_digest=sha(canonical(self.a)),
            contract=self.contract,scope=dict(status="STATIC_SCOPE_ONLY",source_sha=self.source,paths=[PATH],
            trusted_tests=[TEST],publication_authorized=False,product_acceptance=False))
    def approve(self):return approval(self.plan,self.policy,self.eid,self.controller,self.product)
    def test_empty_inactive(self):
        self.policy.update(activation=False,approved_contracts=[]);self.assertIsNone(self.approve())
    def test_exact_fixture(self):self.assertEqual(self.approve(),self.a)
    def test_wrong_digest(self):
        self.a["event_digest"]="f"*64
        with self.assertRaisesRegex(ValueError,"ACTUAL_NEW_CI_FAULT"):self.approve()
    def test_cost(self):
        self.plan["owner_cost_attestation"]["paid_fallback"]=True
        with self.assertRaisesRegex(ValueError,"COST"):self.approve()
    def test_second_slot(self):
        self.a["slot"]=2
        with self.assertRaisesRegex(ValueError,"APPROVAL"):self.approve()
    def test_product_drift(self):
        self.a["product_head"]="d"*40
        with self.assertRaisesRegex(ValueError,"APPROVAL"):self.approve()
    def test_same_claim_only_once(self):
        created=set()
        def get(path,body=None):
            if path.startswith("git/ref/heads/"):return canonical({"object":{"sha":self.controller}})
            if path=="git/refs":
                if body["ref"] in created:raise subprocess.CalledProcessError(1,["fixture"])
                created.add(body["ref"]);return canonical({"ref":body["ref"],"object":{"sha":body["sha"]}})
            raise AssertionError(path)
        self.assertEqual(reserve(self.ctx,get)["status"],"FIRST_SLOT_RESERVED")
        with self.assertRaises(subprocess.CalledProcessError):reserve(self.ctx,get)
        self.assertEqual(len(created),1)
    def test_unapproved_invoke(self):
        with self.assertRaisesRegex(ValueError,"RESERVATION"):invoke(self.ctx,{},Path("."))
    def test_prompt_only_approved_scope(self):
        p=prompt(self.ctx);self.assertIn(PATH,p);self.assertIn(TEST,p);self.assertIn(self.contract["before"],p)
        self.assertNotIn("GITHUB_TOKEN",p)
    def test_actual_process_adapter_fixture(self):
        # Fake CLI runner, real git fixture; never calls the provider.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);subprocess.run(["git","init",str(root)],check=True,capture_output=True)
            subprocess.run(["git","-C",str(root),"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","fixture"],check=True,capture_output=True)
            self.ctx["source_sha"]=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
            res=dict(status="FIRST_SLOT_RESERVED",ref=reservation_ref(self.ctx),controller_sha=self.controller,
                event_id=self.eid,approval_digest=self.ctx["approval_digest"],product_acceptance=False)
            response=dict(status="HOLD",first_fault=self.contract["first_fault"],hypothesis="fixture",
                evidence="fixture",impact="fixture",verification="fixture",patch="")
            calls=[]
            def fake(cmd,**kw):
                calls.append(cmd);self.assertNotIn("OPENAI_API_KEY",kw["env"]);self.assertNotIn("GH_TOKEN",kw["env"])
                return subprocess.CompletedProcess(cmd,0,canonical(response),b"")
            from unittest.mock import patch
            with patch.dict(os.environ,{"GITHUB_TOKEN":"fixture-only","OPENAI_API_KEY":"fixture-only"}):
                result,value=invoke(self.ctx,res,root,fake)
            self.assertEqual(result["status"],"MODEL_RESPONSE_RECEIVED");self.assertEqual(value,response)
            self.assertEqual(len(calls),1);self.assertIn("--max-ai-credits=30",calls[0])
    def test_no_unapproved_publication(self):
        self.ctx["status"]="HOLD"
        with self.assertRaisesRegex(ValueError,"STALE_HEAD"):publish_isolated(self.ctx,{},{},"","")

    def test_independent_approval_required(self):
        del self.plan["approved_repair_digest"]
        with self.assertRaisesRegex(ValueError,"INDEPENDENT_APPROVAL_DIGEST"):self.approve()
    def test_exact_candidate(self):
        base='def transfer_identity(req,ack,nav,leg,source,run,receipt):\n    return ack["goal_uuid"] == nav["goal_uuid"]\n'
        self.assertEqual(exact_candidate(base,self.contract),base.replace('ack["goal_uuid"]','req["goal_uuid"]'))
    def test_writer_exact_candidate_and_remote_verification(self):
        import base64
        base='def transfer_identity(req,ack,nav,leg,source,run,receipt):\n    return ack["goal_uuid"] == nav["goal_uuid"]\n'
        candidate=exact_candidate(base,self.contract);test_bytes=b"trusted test"
        patch=f'diff --git a/{PATH} b/{PATH}\n--- a/{PATH}\n+++ b/{PATH}\n@@ -1,2 +1,2 @@\n def transfer_identity(req,ack,nav,leg,source,run,receipt):\n-    return ack["goal_uuid"] == nav["goal_uuid"]\n+    return req["goal_uuid"] == nav["goal_uuid"]\n'
        response=dict(status="PATCH",first_fault=self.contract["first_fault"],hypothesis="fixture",evidence="fixture",
            impact="fixture",verification="fixture",patch=patch)
        proof=dict(status="CANDIDATE_TRUSTED_TESTS_PASS",source_sha=self.source,
            candidate_sha256=sha(candidate.encode()),exit_code=0,test_count=1,tests=[TEST],event_id=self.eid,
            approval_digest=self.ctx["approval_digest"],response_sha256=sha(canonical(response)),
            patch_sha256=sha(patch.encode()),trusted_test_sha256=sha(test_bytes),test_log_sha256="e"*64)
        commit="f"*40;tree="d"*40;calls=[];refs={}
        def get(path,body=None):
            if body is not None:calls.append((path,body))
            if path=="git/ref/heads/"+BRANCH:return canonical({"object":{"sha":self.controller}})
            if path=="git/ref/heads/"+PRODUCT_BRANCH:return canonical({"object":{"sha":self.product}})
            if path.startswith("contents/"):
                name,ref=path[len("contents/"):].split("?ref=")
                raw=test_bytes if name==TEST else (candidate if ref==commit else base).encode()
                return canonical(dict(encoding="base64",size=len(raw),content=base64.b64encode(raw).decode()))
            if path=="git/commits/"+self.source:return canonical(dict(tree=dict(sha=tree)))
            if path=="git/trees":
                self.assertEqual(body["tree"],[dict(path=PATH,mode="100644",type="blob",content=candidate)])
                return canonical(dict(sha=tree))
            if path=="git/commits":
                self.assertEqual(body["parents"],[self.source]);return canonical(dict(sha=commit))
            if path=="commits/"+commit:return canonical(dict(sha=commit,parents=[dict(sha=self.source)],
                files=[dict(filename=PATH,status="modified")]))
            if path=="git/refs":
                self.assertEqual(body["ref"],"refs/heads/ci/qw-copilot-123-1")
                refs[body["ref"]]=body["sha"];return canonical(dict(ref=body["ref"],object=dict(sha=body["sha"])))
            if path.startswith("git/ref/heads/ci/"):return canonical(dict(object=dict(sha=refs["refs/"+path[8:]])))
            raise AssertionError(path)
        r=publish_isolated(self.ctx,response,proof,base,candidate,get)
        self.assertEqual(r["status"],"ISOLATED_CANDIDATE_PUBLISHED");self.assertTrue(r["qualification_pending"])
        self.assertEqual([p for p,b in calls],["git/trees","git/commits","git/refs"])
        proof["candidate_sha256"]="0"*64;calls.clear()
        with self.assertRaisesRegex(ValueError,"INDEPENDENT_TEST_PROOF"):publish_isolated(self.ctx,response,proof,base,candidate,get)
        self.assertEqual(calls,[])

    def test_approval_relay_inactive_no_post(self):
        import base64
        calls=[]
        raw=canonical(dict(schema=1,activation=False,approved_contracts=[]))
        def get(path,body=None):
            calls.append((path,body))
            if path=="git/ref/heads/"+BRANCH:return canonical(dict(object=dict(sha=self.controller)))
            if path.startswith("contents/"):return canonical(dict(encoding="base64",size=len(raw),content=base64.b64encode(raw).decode()))
            raise AssertionError(path)
        r=dispatch_approved(self.controller,get)
        self.assertFalse(r["dispatch"]);self.assertEqual(r["ai_calls"],0)
        self.assertTrue(all(b is None for _,b in calls))
    def test_approval_relay_create_only_dispatch(self):
        import base64
        posts=[];claimed=set();raw=canonical(self.policy)
        def get(path,body=None):
            if path=="git/ref/heads/"+BRANCH:return canonical(dict(object=dict(sha=self.controller)))
            if path=="git/ref/heads/"+PRODUCT_BRANCH:return canonical(dict(object=dict(sha=self.product)))
            if path.startswith("contents/"):return canonical(dict(encoding="base64",size=len(raw),content=base64.b64encode(raw).decode()))
            if path=="git/refs":
                if body["ref"] in claimed:raise subprocess.CalledProcessError(1,["fixture"])
                claimed.add(body["ref"]);return canonical(dict(ref=body["ref"],object=dict(sha=body["sha"])))
            if path.startswith("actions/workflows/"):
                posts.append(body);return b""
            raise AssertionError(path)
        prepare_fixture=lambda eid,controller,get:self.ctx
        first=dispatch_approved(self.controller,get,prepare_fixture)
        second=dispatch_approved(self.controller,get,prepare_fixture)
        self.assertTrue(first["dispatch"]);self.assertFalse(second["dispatch"])
        self.assertEqual(posts,[dict(ref=BRANCH,inputs=dict(producer_kind="repair_run",repair_event_id=self.eid))])

    def test_frozen_product_blocks_approved_repair_before_ci_read(self):
        import base64
        calls=[]
        ledger=dict(next=dict(status="HOLD_P3_FORMAL_BAAB_GOAL_FOCUSED_HANDOFF"))
        def get(path,body=None):
            self.assertIsNone(body);calls.append(path)
            if path=="git/ref/heads/"+BRANCH:return canonical(dict(object=dict(sha=self.controller)))
            if path=="git/ref/heads/"+PRODUCT_BRANCH:return canonical(dict(object=dict(sha=self.product)))
            if path.startswith("contents/"):
                name=path[len("contents/"):].split("?ref=")[0]
                raw=canonical({PLAN:self.plan,POLICY:self.policy,PRODUCT_PLAN:ledger}[name])
                return canonical(dict(encoding="base64",size=len(raw),content=base64.b64encode(raw).decode()))
            raise AssertionError(path)
        r=prepare(self.eid,self.controller,get)
        self.assertEqual(r["status"],HANDOFF_HOLD);self.assertEqual(r["ai_calls"],0)
        self.assertTrue(all(not x.startswith("actions/") for x in calls))
