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
    def test_completed_task_no_repeat(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"docs/reports/smartdish/e/performance/PERF_AUTO_STATE.json";p.parent.mkdir(parents=True)
            f=root/"scripts/smartdish_e_perf_profile.py";f.parent.mkdir();f.write_text("candidate")
            state=dict(schema_version=1,source="silverbjin/samsung_AXI",branch=BRANCH,motion_authorization="NONE",
                completed={"PERF05_PROFILE_CONTRACT":{"result":"PASS_L0_CONTRACT_ONLY","blob_sha256":hashlib.sha256(f.read_bytes()).hexdigest()}},next_task="PERF05_RUNTIME_MANIFEST")
            p.write_text(json.dumps(state))
            self.assertEqual(next_route(root,{"route":"PROFILE"})["route"],"NEXT_TASK_HOLD")
            self.assertEqual(next_route(root,{"route":"DIAGNOSE"})["route"],"DIAGNOSE")
            f.write_text("drift")
            with self.assertRaisesRegex(ValueError,"AUTO_COMPLETED_BLOB_DRIFT"):next_route(root,{"route":"PROFILE"})
if __name__=="__main__":unittest.main()
