import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_safety_live_review import candidate_faults,heartbeat_window
def h(s,r):return dict(row=dict(steady_ns=s),received_ns=r)
class TestReview(unittest.TestCase):
    def test_heartbeat_positive_and_stale(self):
        rows=[h(100_000_000,110_000_000),h(200_000_000,210_000_000),h(300_000_000,310_000_000)]
        self.assertTrue(heartbeat_window(rows,0,400_000_000)["pass_"])
        self.assertFalse(heartbeat_window(rows,0,700_000_000)["pass_"])
        self.assertFalse(heartbeat_window([],0,400_000_000)["pass_"])
    def test_heartbeat_gap_and_receipt_age(self):
        self.assertFalse(heartbeat_window([h(100_000_000,110_000_000),h(500_000_000,510_000_000)],0,600_000_000)["pass_"])
        self.assertFalse(heartbeat_window([h(100_000_000,410_000_000)],0,450_000_000)["pass_"])
    def test_pending_does_not_hide_other_fault(self):
        row=dict(verdict=dict(faults_or_missing=["ACTUAL_MOVING_REGISTRATION","SCAN_FRESHNESS"],checks={"ACTUAL_MOVING_REGISTRATION":{"status":"MISSING"}}),registration_candidate=dict(status="RECENT_ORIGINAL_TF_PENDING",pair_age_s=.2,pair_sim_lag_ns=100_000_000))
        self.assertEqual(candidate_faults(row),["SCAN_FRESHNESS"])
        row["registration_candidate"]["pair_age_s"]=.6
        with self.assertRaisesRegex(ValueError,"RECENT_PAIR_BOUNDS"):candidate_faults(row)
    def test_bad_pair_never_passes(self):
        row=dict(verdict=dict(faults_or_missing=[],checks={"ACTUAL_MOVING_REGISTRATION":{"status":"PASS"}}),registration_candidate=dict(status="FAIL"))
        self.assertEqual(candidate_faults(row),["ARCH_REGISTRATION_CANDIDATE_UNPROVEN"])
if __name__=="__main__":unittest.main()
