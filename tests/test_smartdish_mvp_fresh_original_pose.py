"""I1 first-fault original-stamp fixture; no runtime acceptance."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_pose_window import PoseWindow,MAX_AGE_S,MAX_GAP_NS

NOW=452.652899839
def row(n,t,at):return dict(name=n,sim_ns=t,steady_s=at)
def fixture(*,bracket=True,successor_at=452.489040489,successor_stamp=119981000000):
    w=PoseWindow("r",("d",),bracket=bracket)
    robot=row("r",119950000000,452.26580208)
    old=row("d",119931000000,452.083766791)
    new=row("d",successor_stamp,successor_at)
    w.push(robot);w.push(old);w.push(new)
    return w,robot,old,new
class FreshOriginalPose(unittest.TestCase):
    def test_real_fault_preserves_original_fresh_successor(self):
        w,r,old,new=fixture()
        self.assertIs(w.choose()[1][0],old)
        self.assertGreater(NOW-old["steady_s"],MAX_AGE_S)
        self.assertLess(NOW-new["steady_s"],MAX_AGE_S)
        picked=w.choose(fresh_at=NOW)
        self.assertIs(picked[0],r);self.assertIs(picked[1][0],new)
        self.assertLessEqual(abs(new["sim_ns"]-r["sim_ns"]),50_000_000)
        w.consume(*picked)
        self.assertIsNone(w.choose(fresh_at=NOW))
    def test_legacy_no_change(self):
        w,r,old,new=fixture(bracket=False)
        self.assertIs(w.choose(fresh_at=NOW)[1][0],old)
    def test_nearest_fresh_unchanged(self):
        w,r,old,new=fixture()
        self.assertIs(w.choose(fresh_at=452.55)[1][0],old)
    def test_stale_successor_cannot_replace(self):
        w,r,old,new=fixture(successor_at=452.1)
        self.assertIs(w.choose(fresh_at=NOW)[1][0],old)
    def test_future_receive_cannot_replace(self):
        w,r,old,new=fixture(successor_at=NOW+.01)
        self.assertIs(w.choose(fresh_at=NOW)[1][0],old)
    def test_excess_skew_cannot_replace(self):
        w,r,old,new=fixture(successor_stamp=120000000001)
        self.assertIs(w.choose(fresh_at=NOW)[1][0],old)
    def test_gap_guard_cannot_be_bypassed(self):
        w,r,old,new=fixture()
        w.last_accepted["d"]=new["sim_ns"]-MAX_GAP_NS-1
        self.assertIs(w.choose(fresh_at=NOW)[1][0],old)
    def test_robot_age_guard_unchanged(self):
        w,r,old,new=fixture()
        with self.assertRaisesRegex(RuntimeError,"E_PENDING_ROBOT_POSE_STALE"):
            w.guard_age(r["steady_s"]+MAX_AGE_S+.001)
    def test_wait_for_bracket_unchanged(self):
        w=PoseWindow("r",("d",),bracket=True)
        w.push(row("r",119950000000,452.26580208))
        w.push(row("d",119931000000,452.083766791))
        self.assertIsNone(w.choose(fresh_at=NOW))
if __name__=="__main__":unittest.main()
