import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_trace import Trace,digest
class TraceTest(unittest.TestCase):
    def test_unique_missing(self):
        t=Trace([("/clock",b"one",1),("/clock",b"two",2000001)])
        t.publish(0,10,12);t.publish(1,20,22);t.receive("/clock",digest(b"one"),30)
        x=t.summarize()["/clock"]
        self.assertEqual((x["missing"],x["first_unique_missing"][0][0],x["compressed_gap_count"]),(1,1,1))
    def test_duplicate_ambiguity(self):
        t=Trace([("/clock",b"same",1),("/clock",b"same",2)])
        t.receive("/clock",digest(b"same"),5)
        x=t.summarize()["/clock"];self.assertEqual(x["ambiguous_missing"],1);self.assertEqual(x["first_unique_missing"],[])
    def test_extra(self):
        t=Trace([("/clock",b"one",1)])
        t.receive("/clock",digest(b"other"),5)
        x=t.summarize()["/clock"];self.assertEqual((x["missing"],x["extra"]),(1,1))
if __name__=="__main__":unittest.main()
