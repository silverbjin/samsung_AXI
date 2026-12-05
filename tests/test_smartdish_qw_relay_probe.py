import json,sys,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_relay_probe import *
class RelayTests(unittest.TestCase):
    def setUp(self):
        self.source="a"*40;self.posts=[];self.claim=None
        self.meta=dict(id=123,run_attempt=1,head_sha=self.source,head_branch=BRANCH,
             head_repository={"full_name":REPO},repository={"full_name":REPO},
             path=WORKFLOW,event="push",status="completed",conclusion="success")
        self.head=self.source
        self.jobs=[dict(name=n,conclusion="success") for n in ("verify-probe","dispatch-probe")]
    def api(self,path,body=None):
        if body is not None:
            self.posts.append(path)
            if path=="git/refs":
                if self.claim:raise subprocess.CalledProcessError(1,"gh")
                self.claim=self.source;return json.dumps(dict(ref=marker(123),object={"sha":self.claim})).encode()
            return b""
        if path=="actions/runs/123":x=self.meta
        elif path=="actions/runs/124":x=dict(self.meta,id=124,event="workflow_dispatch")
        elif path.endswith("/jobs"):x={"jobs":self.jobs}
        elif path=="git/ref/heads/"+BRANCH:x={"object":{"sha":self.head}}
        elif path=="git/ref/"+marker(123).removeprefix("refs/"):x={"object":{"sha":self.claim}}
        else:raise AssertionError(path)
        return json.dumps(x).encode()
    def dispatch(self):return claim_and_dispatch(123,self.source,self.api)
    def test_dispatch(self):
        self.assertEqual(self.dispatch()["status"],"INERT_DISPATCH_ACCEPTED")
        self.assertEqual(len(self.posts),2)
    def test_duplicate(self):
        self.dispatch();self.assertEqual(self.dispatch()["status"],"DUPLICATE_OR_UNCERTAIN_HOLD")
        self.assertEqual(sum(p.endswith("/dispatches") for p in self.posts),1)
    def test_conflict(self):
        self.claim="b"*40
        with self.assertRaisesRegex(ValueError,"CLAIM_CONFLICT"):self.dispatch()
    def test_wrong_ref(self):
        self.meta["head_branch"]="main"
        with self.assertRaisesRegex(ValueError,"RUN_IDENTITY"):self.dispatch()
        self.assertEqual(self.posts,[])
    def test_wrong_attempt(self):
        self.meta["run_attempt"]=2
        with self.assertRaisesRegex(ValueError,"RUN_IDENTITY"):self.dispatch()
    def test_stale(self):
        self.head="b"*40
        with self.assertRaisesRegex(ValueError,"STALE_HEAD"):self.dispatch()
    def test_no_verify(self):
        self.jobs[0]["conclusion"]="failure"
        with self.assertRaisesRegex(ValueError,"PROBE_NOT_VERIFIED"):self.dispatch()
    def test_receive(self):
        self.dispatch();self.assertEqual(receive(123,self.source,124,self.source,self.api)["status"],"INERT_RECEIVER_VERIFIED")
    def test_receive_pin(self):
        with self.assertRaisesRegex(ValueError,"RECEIVER_PIN_DRIFT"):receive(123,self.source,124,"b"*40,self.api)
    def test_receive_not_green(self):
        self.meta["conclusion"]="failure"
        with self.assertRaisesRegex(ValueError,"PRODUCER_NOT_GREEN"):receive(123,self.source,124,self.source,self.api)
    def test_receive_no_claim(self):
        with self.assertRaisesRegex(ValueError,"CLAIM_MISMATCH"):receive(123,self.source,124,self.source,self.api)
    def test_bad_id(self):
        for v in ("", "١٢", "0", "../123"):
            with self.assertRaises(ValueError):number(v)

    def test_qualification_dispatch_kind(self):
        self.assertEqual(claim_and_post(123,self.source,self.api,"qualification")["status"],"INERT_DISPATCH_ACCEPTED")
        self.assertEqual(len(self.posts),2)
    def test_invalid_dispatch_kind(self):
        with self.assertRaisesRegex(ValueError,"KIND"):claim_and_post(123,self.source,self.api,"product")
        self.assertEqual(self.posts,[])
    def test_qualification_wrong_workflow(self):
        with self.assertRaisesRegex(ValueError,"RUN_IDENTITY"):qualification_dispatch(123,self.source,self.api)
        self.assertEqual(self.posts,[])
