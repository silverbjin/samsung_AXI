import base64,gzip,hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_observation import CanonicalRowEncoder,RawRecorder
def old(seq,topic,typ,payload,received):
    return (json.dumps(dict(seq=seq,topic=topic,ros_type=typ,receive_steady_ns=received,
        cdr_base64=base64.b64encode(payload).decode("ascii"),cdr_sha256=hashlib.sha256(payload).hexdigest()),sort_keys=True,allow_nan=False)+"\n").encode()
class T(unittest.TestCase):
    def test_escaping_and_bounded_cache(self):
        e=CanonicalRowEncoder()
        for i in range(300):
            args=(i,'/a"\\'+str(i),'x/형식',bytes(range(256)),10**18+i)
            self.assertEqual(e.encode(*args),old(*args))
        self.assertEqual(len(e.tokens),256)
    def test_noncanonical_fallback(self):
        e=CanonicalRowEncoder()
        args=(1,"/a","x/y",b"x",2.5)
        self.assertEqual(e.encode(*args),old(*args))
        with self.assertRaises(ValueError):e.encode(1,"/a","x/y",b"x",float("nan"))
    def test_gzip_plain_exact(self):
        for compressed in (False,True):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"r";r=RawRecorder(p,"a"*40,"test",capacity=128,compressed=compressed)
                expected=b""
                for i in range(16):
                    payload=(bytes([i])*100000 if i==3 else bytes(range(i)))
                    self.assertTrue(r.offer("/a","x/y",payload,i));expected+=old(i+1,"/a","x/y",payload,i)
                q=r.close();actual=(p/q["raw_file"]).read_bytes()
                if compressed:actual=gzip.decompress(actual)
                self.assertEqual(actual,expected);self.assertEqual(q["raw_sha256"],hashlib.sha256(expected).hexdigest())
                self.assertEqual(q["recorder_integrity"],"COMPLETE");self.assertEqual(q["written"],16)
if __name__=="__main__":unittest.main()
