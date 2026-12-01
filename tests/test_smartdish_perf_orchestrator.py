import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_perf_orchestrator import classify,WORKFLOWS,REPO,BRANCH
class Orchestrator(unittest.TestCase):
    def setUp(self):
        self.source="a"*40;self.run=101;self.path="smartdish-perf06-startup-retry.yml"
        self.r=dict(id=self.run,head_sha=self.source,head_branch=BRANCH,run_attempt=1,event="push",head_repository={"full_name":REPO},repository={"full_name":REPO},path=".github/workflows/"+self.path,status="completed",conclusion="success")
        self.jobs=[dict(name=n,status="completed",conclusion="success") for n in WORKFLOWS[self.path][1]]
        self.receipt=dict(source_sha=self.source,run_id=str(self.run),owner_acceptance="HOLD",motion_authorization="NONE",result="REVIEW_PERF06_CHANGED_PAIR_EVIDENCE",stages=dict(L0="success",DDS="success",PAIR="success"))
    def go(self):return classify(self.r,self.jobs,self.receipt,self.run,self.source)
    def test_green(self):self.assertEqual(self.go()["route"],"VERIFY_PAIR_THEN_PERF07")
    def test_red(self):
        self.r["conclusion"]="failure";self.jobs[3]["conclusion"]="failure";self.jobs[4]["conclusion"]="failure";self.jobs[5]["conclusion"]="skipped";self.receipt["result"]="HOLD_OR_FAIL"
        self.assertEqual(self.go()["first_failed_job"],"pair / actual-off");self.assertEqual(self.go()["route"],"DIAGNOSE_READ_ONLY")
    def test_hold(self):
        self.r["conclusion"]="cancelled";self.assertEqual(self.go()["route"],"HOLD")
    def test_bad_event(self):
        for k,v in (("run_attempt",2),("head_branch","main"),("head_sha","b"*40),("event","pull_request"),("status","in_progress"),("path",".github/workflows/unknown.yml"),("head_repository",{"full_name":"fork/repo"})):
            old=self.r[k];self.r[k]=v
            with self.assertRaises(ValueError):self.go()
            self.r[k]=old
    def test_receipt_identity(self):
        for k,v in (("source_sha","b"*40),("run_id","102"),("owner_acceptance","PASS"),("motion_authorization","YES"),("result","HOLD_OR_FAIL")):
            old=self.receipt[k];self.receipt[k]=v
            with self.assertRaises(ValueError):self.go()
            self.receipt[k]=old
    def test_missing_duplicate_job(self):
        old=self.jobs[:];self.jobs.pop()
        with self.assertRaises(ValueError):self.go()
        self.jobs=old+[old[0]]
        with self.assertRaises(ValueError):self.go()
    def test_no_green_on_partial(self):
        self.jobs[4]["conclusion"]="skipped"
        self.assertEqual(self.go()["route"],"HOLD")
if __name__=="__main__":unittest.main()
