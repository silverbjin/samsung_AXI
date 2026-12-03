import io,json,sys,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_ci_collect import *
class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.source="a"*40;self.run=123;self.attempt=1
        self.meta=dict(id=123,run_attempt=1,head_sha=self.source,head_branch=PRODUCT_BRANCH,
            repository={"full_name":REPO},head_repository={"full_name":REPO},path=WORKFLOW,
            event="push",status="completed")
        self.jobs={"total_count":3,"jobs":[dict(id=i,name=n,status="completed",conclusion="success")
                   for i,n in enumerate(("contract","dds-tk","terminal"),1)]}
        self.payload=dict(source_sha=self.source,run_id="123",jobs={"CONTRACT":"success","DDS_TK":"success"},
             component_pass=True,scope="REGRESSION_NOT_PRODUCT_ACCEPTANCE",
             product_acceptance=False,goal_pass=False,next_task="JOIN_REGRESSION_EVIDENCE")
        self.archive()
    def archive(self,name="result.json"):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr(name,json.dumps(self.payload))
        self.raw=b.getvalue()
        self.artifacts={"total_count":1,"artifacts":[dict(id=99,name="qw-common-terminal-123",expired=False,
             size_in_bytes=len(self.raw),digest="sha256:"+sha(self.raw))]}
    def get(self,path):
        if path=="actions/runs/123":x=self.meta
        elif path.endswith("/jobs"):x=self.jobs
        elif path.endswith("/artifacts"):x=self.artifacts
        elif path=="actions/artifacts/99/zip":return self.raw
        else:raise AssertionError(path)
        return json.dumps(x).encode()
    def collect(self):
        return collect(self.run,self.attempt,self.source,PRODUCT_BRANCH,self.get)
    def test_positive(self):
        r=self.collect();self.assertEqual(r["status"],"HISTORICAL_READ_ONLY")
        self.assertFalse(r["dispatch_authorized"])
    def test_source(self):
        self.meta["head_sha"]="b"*40
        with self.assertRaisesRegex(ValueError,"RUN_IDENTITY"):self.collect()
    def test_wrong_branch(self):
        self.meta["head_branch"]="main"
        with self.assertRaisesRegex(ValueError,"RUN_IDENTITY"):self.collect()
    def test_wrong_attempt(self):
        self.attempt=2;self.meta["run_attempt"]=2
        with self.assertRaisesRegex(ValueError,"ATTEMPT_ARTIFACT_UNPROVEN"):self.collect()
    def test_expired(self):
        self.artifacts["artifacts"][0]["expired"]=True
        with self.assertRaisesRegex(ValueError,"ARTIFACT_METADATA"):self.collect()
    def test_hash(self):
        self.artifacts["artifacts"][0]["digest"]="sha256:"+"b"*64
        with self.assertRaisesRegex(ValueError,"ARTIFACT_HASH"):self.collect()
    def test_zip_path(self):
        self.archive("../result.json")
        with self.assertRaisesRegex(ValueError,"ZIP_MEMBERS"):self.collect()
    def test_terminal_payload(self):
        self.payload["component_pass"]=False;self.archive()
        with self.assertRaisesRegex(ValueError,"TERMINAL_PAYLOAD"):self.collect()
    def test_duplicate_artifact(self):
        self.artifacts["artifacts"]*=2;self.artifacts["total_count"]=2
        with self.assertRaisesRegex(ValueError,"ARTIFACT_UNIQUE"):self.collect()
    def test_terminal_pending(self):
        self.jobs["jobs"][2]["status"]="in_progress"
        with self.assertRaisesRegex(ValueError,"JOB_NOT_TERMINAL"):self.collect()
    def test_product_acceptance(self):
        self.payload["product_acceptance"]=True;self.archive()
        with self.assertRaisesRegex(ValueError,"TERMINAL_PAYLOAD"):self.collect()
    def test_failed_contract(self):
        self.jobs["jobs"][0]["conclusion"]="failure"
        self.payload.update(jobs={"CONTRACT":"failure","DDS_TK":"success"},
                            component_pass=False,next_task="ANALYZE_FIRST_RED")
        self.archive()
        self.assertFalse(self.collect()["component_pass"])

    def test_pre_finalizer(self):
        self.meta.update(head_branch=BRANCH,event="workflow_dispatch",status="in_progress")
        self.jobs["jobs"].append(dict(id=4,name="continuation-finalizer",status="in_progress",conclusion=None))
        self.jobs["total_count"]=4
        self.assertEqual(collect(123,1,self.source,BRANCH,self.get,pre_finalizer=True)["status"],"READ_ONLY_COLLECTED")
    def test_completed_finalizer(self):
        self.meta.update(head_branch=BRANCH,event="workflow_dispatch")
        self.jobs["jobs"].append(dict(id=4,name="continuation-finalizer",status="completed",conclusion="success"))
        self.jobs["total_count"]=4
        self.assertTrue(collect(123,1,self.source,BRANCH,self.get)["component_pass"])
    def test_failed_finalizer(self):
        self.meta.update(head_branch=BRANCH,event="workflow_dispatch")
        self.jobs["jobs"].append(dict(id=4,name="continuation-finalizer",status="completed",conclusion="failure"))
        self.jobs["total_count"]=4
        with self.assertRaisesRegex(ValueError,"FINALIZER_RESULT"):collect(123,1,self.source,BRANCH,self.get)
    def test_product_finalizer_skipped(self):
        self.jobs["jobs"].append(dict(id=4,name="continuation-finalizer",status="completed",conclusion="skipped"))
        self.jobs["total_count"]=4
        self.assertEqual(self.collect()["status"],"HISTORICAL_READ_ONLY")
    def test_product_pre_finalizer_denied(self):
        with self.assertRaisesRegex(ValueError,"FINALIZER_SCOPE"):collect(123,1,self.source,PRODUCT_BRANCH,self.get,pre_finalizer=True)
