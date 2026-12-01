import sys,unittest,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_recorder_bench import encoder,original,bench
class T(unittest.TestCase):
    def test_exact_json(self):
        e=encoder()
        for i in range(300):
            r=(i+1,'/t"\\'+str(i),'pkg/형식',bytes(range(256)),12345+i,None)
            self.assertEqual(e(r),original(r))
    def test_binary_and_gzip_roundtrip(self):
        rows=[]
        for i in range(7):
            r=(i+1,"/contact","ros_gz_interfaces/msg/Contacts",bytes([i])*1000,i*123,None)
            rows.append(r[:5]+(original(r),))
        x=bench(rows,1);self.assertEqual(x["rows"],7)
        self.assertEqual(x["variants"]["binary_framing_experiment"]["roundtrip_rows"],7)
        self.assertEqual(x["variants"]["original_json"]["sha256"],x["logical_sha256"])
    def test_wrong_bytes(self):
        with self.assertRaisesRegex(ValueError,"LOGICAL_BYTES"):bench([(1,"/t","x/y",b"x",1,b"bad\n")],1)
if __name__=="__main__":unittest.main()
