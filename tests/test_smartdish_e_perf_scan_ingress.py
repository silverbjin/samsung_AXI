import sys,unittest,math
from pathlib import Path
from types import SimpleNamespace as N
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_scan_ingress import ScanInbox
def msg(s,values=None,frame="base_scan"):
    return N(header=N(stamp=N(sec=s//1000000000,nanosec=s%1000000000),frame_id=frame),ranges=[1.]*20 if values is None else values)
class Contract(unittest.TestCase):
    def test_original(self):
        b=ScanInbox();m=msg(1000000000);b.observe(m,2.);self.assertEqual((b.read().seq,b.read().receive_s),(1,2.))
        b.observe(m,2.5);self.assertEqual((b.read().seq,b.read().receive_s),(1,2.));self.assertEqual(b.summary()["duplicates"],1)
        b.observe(msg(1100000000),2.7);self.assertEqual((b.read().seq,b.read().receive_s),(2,2.7))
    def test_invalid(self):
        b=ScanInbox();b.observe(msg(1000000000),2.)
        for m in (msg(1100000000,[float("inf")]*20),msg(1200000000,[]),msg(1300000000,frame=""),msg(0)):
            b.observe(m,3.);self.assertEqual(b.read().receive_s,2.)
        self.assertEqual(b.summary()["invalid"],4)
    def test_conflict_and_reversal(self):
        for bad,at in ((msg(1000000000,[2.]*20),3.),(msg(900000000),3.),(msg(1100000000),1.)):
            b=ScanInbox();b.observe(msg(1000000000),2.);b.observe(bad,at)
            with self.assertRaises(RuntimeError):b.read()
            b.observe(msg(2000000000),4.)
            with self.assertRaises(RuntimeError):b.read()
    def test_silence(self):
        b=ScanInbox();b.observe(msg(1000000000),2.);r=b.read()
        self.assertTrue(2.801-r.receive_s>.8)
        self.assertEqual(b.read().receive_s,2.)
if __name__=="__main__":unittest.main()
