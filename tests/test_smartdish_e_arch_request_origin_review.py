import json,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_request_origin_review import decode_string
class T(unittest.TestCase):
    def test_cdr_string(self):
        b=json.dumps({"request_id":"fixture"}).encode()+b"\0"
        for pre,fmt in ((b"\x00\x01\0\0","<I"),(b"\x00\x00\0\0",">I")):
            p=pre+struct.pack(fmt,len(b))+b
            self.assertEqual(decode_string(p),{"request_id":"fixture"})
            with self.assertRaises(ValueError):decode_string(p[:-1])
            with self.assertRaises(ValueError):decode_string(p+b"bad")
if __name__=="__main__":unittest.main()
