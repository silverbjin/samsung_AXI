import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw02_event_ui_rtf_join import review_metrics,POLICY
class Tests(unittest.TestCase):
    def fixture(self):
        events=[dict(event="request",steady_s=1.,body=dict(ai_enabled=False,request_id="r"))]+[dict(event="status",steady_s=float(i+2),body=dict(request_id="r",state=s)) for i,s in enumerate(("TO_TABLE","TO_RETURN","TO_HOME","COMPLETED"))]
        m=dict(policy=POLICY,status_posted=8,status_delivered=7,status_pending=1,file_wakeups=5,rendered=4,duplicate_render_skips=3,events=len(events),cpu_s=1.,wall_s=10.)
        r=dict(completed=True,started=True,ai_enabled=False)
        return m,events,r
    def test_nominal(self):
        m,e,r=self.fixture();v=review_metrics(m,e,r)
        self.assertEqual(v["cpu_core_fraction"],.1);self.assertEqual(v["duplicate_skips"],3);self.assertFalse(v["product_acceptance"])
    def test_reject_metric_fault(self):
        for k,v in (("policy","POLLING"),("status_pending",0),("rendered",8),("file_wakeups",0),("events",4),("wall_s",0)):
            m,e,r=self.fixture();m[k]=v
            with self.assertRaises(ValueError):review_metrics(m,e,r)
    def test_reject_incomplete(self):
        m,e,r=self.fixture();r["completed"]=False
        with self.assertRaises(ValueError):review_metrics(m,e,r)
        m,e,r=self.fixture();e[-2]["body"]["state"]="ABORTED"
        with self.assertRaises(ValueError):review_metrics(m,e,r)
if __name__=="__main__":unittest.main()
