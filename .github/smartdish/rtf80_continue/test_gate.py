import copy,unittest
from gate import route,RUN,SOURCE,BRANCH,REPO,WORK
class GateTest(unittest.TestCase):
 def setUp(self):
    self.run=dict(id=RUN,head_sha=SOURCE,head_branch=BRANCH,head_repository=dict(full_name=REPO),path=WORK,run_attempt=1,status="completed",conclusion="success")
    self.jobs=[dict(name=n,status="completed",conclusion="success") for n in ("protocol","actual-off","independent-qa","terminal")]
    self.t=dict(source_sha=SOURCE,run_id=str(RUN),attempt="1",jobs=dict(PROTOCOL="success",OFF="success",QA="success"),owner_acceptance="HOLD",goal_pass=False,motion_authorization="NONE",rtf04_ci_pass=True,next_task="RTF05_OFFLINE_TF_EVIDENCE_PREPARE")
 def test_green(self):self.assertEqual(route(self.run,self.jobs,self.t),"GREEN_RTF05")
 def test_wait(self):self.run["status"]="in_progress";self.assertEqual(route(self.run,[],{}),"WAIT_TERMINAL")
 def test_red(self):
    self.run["conclusion"]="failure";self.jobs[1]["conclusion"]="failure";self.t.update(jobs=dict(PROTOCOL="success",OFF="failure",QA="success"),rtf04_ci_pass=False,next_task="RTF04_ANALYZE_FIRST_RED_ORIGINAL_EVIDENCE")
    self.assertEqual(route(self.run,self.jobs,self.t),"RED_DIAGNOSE")
 def test_fake_green(self):
    self.jobs[1]["conclusion"]="failure"
    with self.assertRaises(ValueError):route(self.run,self.jobs,self.t)
 def test_drift(self):
    self.run["head_sha"]="0"*40
    with self.assertRaises(ValueError):route(self.run,self.jobs,self.t)
 def test_missing(self):
    with self.assertRaises(ValueError):route(self.run,self.jobs[:-1],self.t)
 def test_owner_promotion(self):
    self.t["goal_pass"]=True
    with self.assertRaises(ValueError):route(self.run,self.jobs,self.t)
if __name__=="__main__":unittest.main()
