import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_rtf80_gate import measure,window
PIN="a"*40;RUN="test"
def fixture(rate=.8):
    rows=[dict(steady_ns=i*100_000_000,real_ns=i*100_000_000,sim_ns=int(i*100_000_000*rate),iterations=i,paused=False,native_rtf=rate) for i in range(81)]
    return dict(scope="PERF_DIAGNOSTIC_ONLY",motion_authorization="NONE",acceptance=False,source_sha=PIN,run_id=RUN,world="restaurant",partition="smartdish_a04_owner_"+RUN,status="MEASURED_REVIEW_REQUIRED",native_stats_truncated=False,callback_errors=0,native_stats_received=len(rows),native_stats=rows)
SPANS={"TO_TABLE":(0,2_000_000_000),"TO_RETURN":(3_000_000_000,5_000_000_000),"TO_HOME":(6_000_000_000,8_000_000_000)}
class Tests(unittest.TestCase):
    def test_target(self):self.assertEqual(measure(fixture(),SPANS,PIN,RUN)["result"],"RTF80_METRIC_PASS")
    def test_below(self):self.assertEqual(measure(fixture(.79),SPANS,PIN,RUN)["result"],"RTF80_TARGET_NOT_MET")
    def test_loaded_segment_hidden(self):
        p=fixture(1)
        for i,r in enumerate(p["native_stats"]):
            if 30<=i<=50:r["sim_ns"]=3_000_000_000+(i-30)*50_000_000
            elif i>50:r["sim_ns"]-=1_000_000_000
        self.assertEqual(measure(p,SPANS,PIN,RUN)["result"],"RTF80_TARGET_NOT_MET")
    def test_paused(self):
        p=fixture();p["native_stats"][40]["paused"]=True
        with self.assertRaisesRegex(ValueError,"PAUSED"):measure(p,SPANS,PIN,RUN)
    def test_truncated(self):
        p=fixture();p["native_stats_truncated"]=True
        with self.assertRaisesRegex(ValueError,"PROBE_HOLD"):measure(p,SPANS,PIN,RUN)
    def test_missing(self):
        p=fixture();p["native_stats"]=p["native_stats"][8:];p["native_stats_received"]=len(p["native_stats"])
        with self.assertRaisesRegex(ValueError,"COVERAGE"):measure(p,SPANS,PIN,RUN)
    def test_gap(self):
        p=fixture();p["native_stats"]=p["native_stats"][:34]+p["native_stats"][46:];p["native_stats_received"]=len(p["native_stats"])
        with self.assertRaisesRegex(ValueError,"GAP"):measure(p,SPANS,PIN,RUN)
    def test_reset(self):
        p=fixture();p["native_stats"][50]["sim_ns"]=0
        with self.assertRaisesRegex(ValueError,"RESET"):measure(p,SPANS,PIN,RUN)
    def test_wrong_clock(self):
        p=fixture()
        for r in p["native_stats"]:r["real_ns"]//=2
        with self.assertRaisesRegex(ValueError,"CLOCK_DISAGREEMENT"):measure(p,SPANS,PIN,RUN)
    def test_wrong_identity(self):
        with self.assertRaisesRegex(ValueError,"RTF_ID"):measure(fixture(),SPANS,PIN,"wrong")
if __name__=="__main__":unittest.main()
