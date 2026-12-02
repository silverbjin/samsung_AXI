"""Actual observed phase-offset regression; no geometry or safety limit change."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_pose_window import PoseWindow
def row(n,ms,at=1.):return dict(name=n,sim_ns=ms*1000000,steady_s=at)
class Bracket(unittest.TestCase):
    def test_actual_phase_seed_and_continuity(self):
        # Original RED robot125400, dish01 selected125477 despite actual125427
        # and125377 available in the preceding callback stream.
        q=PoseWindow("r",("d0","d1","d2"),bracket=True)
        raw={"r":row("r",125400),"d0":row("d0",125422),"d1":row("d1",125477),"d2":row("d2",125391)}
        hist={"d0":[row("d0",125372),raw["d0"]],"d1":[row("d1",125377),row("d1",125427),raw["d1"]],"d2":[row("d2",125341),raw["d2"]]}
        q.seed(raw,hist);self.assertIsNone(q.choose())
        q.push(row("d2",125441));r,d=q.choose();self.assertEqual([p["sim_ns"]-r["sim_ns"] for p in d],[22000000,-23000000,-9000000]);q.consume(r,d)
        q.push(row("r",125450));q.push(row("d0",125472));q.push(row("d2",125491))
        r,d=q.choose();self.assertEqual([p["sim_ns"]-r["sim_ns"] for p in d],[22000000,-23000000,-9000000]);q.consume(r,d)
        self.assertEqual(q.receipt()["consumed_robot"],2);self.assertTrue(q.receipt()["bracket"])
    def test_wait_bracket_no_reuse(self):
        q=PoseWindow("r",("d",),bracket=True);q.push(row("r",100));q.push(row("d",77));self.assertIsNone(q.choose())
        q.push(row("d",127));r,d=q.choose();self.assertEqual(d[0]["sim_ns"],77000000);q.consume(r,d)
        q.push(row("r",150));self.assertIsNone(q.choose());q.push(row("d",177));r,d=q.choose();self.assertEqual(d[0]["sim_ns"],127000000)
    def test_unmatchable_future_stays_fail_closed(self):
        q=PoseWindow("r",("d",),bracket=True);q.push(row("r",100));q.push(row("d",177));self.assertIsNone(q.choose())
        with self.assertRaisesRegex(RuntimeError,"STALE"):q.guard_age(1.5001)
        self.assertEqual(q.receipt()["consumed_robot"],0)
    def test_legacy_unchanged(self):
        q=PoseWindow("r",("d",));q.push(row("r",100));q.push(row("d",177));self.assertEqual(q.choose()[1][0]["sim_ns"],177000000)
if __name__=="__main__":unittest.main()
