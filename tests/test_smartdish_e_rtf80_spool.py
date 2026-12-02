import io,sys,tempfile,unittest,hashlib,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_rtf80_spool import *
from smartdish_e_arch_observation import CanonicalRowEncoder
R=[(1,"/a","pkg/msg/A",b"\x00\x01\x00\x00abc",100),(2,"/b","pkg/msg/B",b"\x00\x01\x00\x00def",101)]
def blob(rows=R):return MAGIC+b"".join(encode(*x) for x in rows)
class Tests(unittest.TestCase):
    def test_roundtrip(self):self.assertEqual(list(records(io.BytesIO(blob()),2)),R)
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"TRUNCATED"):list(records(io.BytesIO(blob()[:-1]),2))
        with self.assertRaisesRegex(ValueError,"TRUNCATED"):list(records(io.BytesIO(blob(R[:1])),2))
    def test_extra(self):
        with self.assertRaisesRegex(ValueError,"TRAILING"):list(records(io.BytesIO(blob()+b"x"),2))
    def test_corrupt(self):
        b=bytearray(blob());b[-1]^=1
        with self.assertRaisesRegex(ValueError,"CDR_HASH"):list(records(io.BytesIO(b),2))
    def test_sequence(self):
        with self.assertRaisesRegex(ValueError,"SEQUENCE"):list(records(io.BytesIO(blob([R[0],R[0]])),2))
    def test_time(self):
        with self.assertRaisesRegex(ValueError,"SEQUENCE"):list(records(io.BytesIO(blob([R[0],R[1][:-1]+(99,)])),2))
    def test_length(self):
        b=bytearray(blob());b[32:36]=b"\xff"*4
        with self.assertRaisesRegex(ValueError,"LENGTH"):list(records(io.BytesIO(b),2))
    def test_materialize(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"src";q=Path(d)/"raw.gz";p.write_bytes(blob());h=sha(p)
            old=b"".join(CanonicalRowEncoder().encode(*r) for r in R)
            z=materialize(p,q,2,h,hashlib.sha256(old).hexdigest())
            self.assertEqual(gzip.decompress(q.read_bytes()),old);self.assertEqual(sha(p),h);self.assertEqual(z["count"],2)
            with self.assertRaises(ValueError):materialize(p,q,2,h)
    def test_reject_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"src";q=Path(d)/"raw.gz";p.write_bytes(blob())
            with self.assertRaisesRegex(ValueError,"FILE_HASH"):materialize(p,q,2,"0"*64)
            self.assertFalse(q.exists())
    def test_wrong_logical(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"src";q=Path(d)/"raw.gz";p.write_bytes(blob())
            with self.assertRaisesRegex(ValueError,"LOGICAL_HASH"):materialize(p,q,2,sha(p),"0"*64)
            self.assertFalse(q.exists())
if __name__=="__main__":unittest.main()
