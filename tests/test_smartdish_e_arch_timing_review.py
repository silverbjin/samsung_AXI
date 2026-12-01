import sys,struct,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_timing_review import timing,stamp,kv
class T(unittest.TestCase):
    def test_original_stamp(self):
        for prefix,fmt in [(b"\x00\x01\x00\x00","<iI"),(b"\x00\x00\x00\x00",">iI")]:
            self.assertEqual(stamp(prefix+struct.pack(fmt,138,920000000)),138920000000)
        with self.assertRaises(ValueError):stamp(b"bad")
    def test_timing(self):
        r=timing([(0,0),(100_000_000,20_000_000),(401_000_000,40_000_000)])
        self.assertEqual(r["max_gap_ms"],301.);self.assertEqual(r["max_gap_sim_delta_ns"],20_000_000)
        self.assertEqual(r["over_300ms"],1)
    def test_counter(self):
        self.assertEqual(kv({"available":False}),{})
        self.assertEqual(kv({"available":True,"text":"usage_usec 123\nnr_throttled 2\n"}),{"usage_usec":123,"nr_throttled":2})
if __name__=="__main__":unittest.main()
