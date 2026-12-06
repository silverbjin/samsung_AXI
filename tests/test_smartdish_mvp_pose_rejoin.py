import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_pose_window import PoseWindow
def row(n,t,at=1.):return dict(name=n,sim_ns=t*1000000,steady_s=at)
class Rejoin(unittest.TestCase):
    def fixture(self):
        w=PoseWindow("r",("d0","d1","d2"),bracket=True)
        w.last_accepted={"r":100150000000,"d0":100142000000,"d1":100152000000,"d2":100168000000}
        for n,stamps in {"r":[100200,100250,100350],"d0":[100242,100292],"d1":[100252,100302],"d2":[100218,100268]}.items():
            for t in stamps:w.push(row(n,t))
        return w
    def test_run501_rejoin(self):
        w=self.fixture();self.assertIsNone(w.choose());p=w.rejoin(1.2);self.assertIsNotNone(p)
        self.assertEqual(p["discarded"][0]["robot"]["sim_ns"],100200000000)
        r,d=w.choose(fresh_at=1.2);self.assertEqual(r["sim_ns"],100250000000)
        self.assertEqual([x["sim_ns"] for x in d],[100242000000,100252000000,100268000000])
        w.consume(r,d);self.assertEqual(w.receipt()["rejoined_robot"],1)
    def test_no_anchor(self):
        w=self.fixture();w.last_accepted={};self.assertIsNone(w.rejoin(1.2))
    def test_no_complete_next(self):
        w=self.fixture();w.queues["d1"].clear();self.assertIsNone(w.rejoin(1.2))
    def test_guard_stale(self):
        w=self.fixture()
        with self.assertRaisesRegex(RuntimeError,"STALE"):w.rejoin(1.51)
    def test_guard_gap(self):
        w=self.fixture();w.push(row("r",100450))
        with self.assertRaisesRegex(RuntimeError,"PENDING_GAP"):w.rejoin(1.2)
    def test_never_skip_matchable(self):
        w=self.fixture();w.queues["d1"].appendleft(row("d1",100202));self.assertIsNotNone(w.choose());self.assertIsNone(w.rejoin(1.2))
if __name__=="__main__":unittest.main()
