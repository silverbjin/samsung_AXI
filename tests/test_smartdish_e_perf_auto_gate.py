import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_auto_gate import *
class Gate(unittest.TestCase):
    def setUp(self):
        self.r=dict(head_branch=BRANCH,head_sha=PRIOR_SHA,id=int(PRIOR_RUN),event="push",path=list(WORKFLOWS)[0],status="completed",conclusion="success")
        self.j=[dict(name=k,status="completed",conclusion="success") for k in ("apt-policy","actual-off","independent-qa")]
    def call(self):
        return classify(self.r,self.j,event_run=PRIOR_RUN,event_sha=PRIOR_SHA,current_run="2",current_sha="b"*40)
    def test_green(self):self.assertEqual(self.call()["route"],"PROFILE")
    def test_red(self):
        self.j[1]["conclusion"]="failure";self.assertEqual(self.call()["route"],"DIAGNOSE")
    def test_cancel(self):
        self.j[1]["conclusion"]="cancelled";self.assertEqual(self.call()["route"],"HOLD")
    def test_wrong_ref(self):
        self.r["head_branch"]="main"
        with self.assertRaises(ValueError):self.call()
    def test_unfinished(self):
        self.j[1]["status"]="in_progress"
        with self.assertRaises(ValueError):self.call()
if __name__=="__main__":unittest.main()
