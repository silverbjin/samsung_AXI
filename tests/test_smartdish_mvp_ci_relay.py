import io,sys,tarfile,unittest,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_mvp_ci_relay as r
class TestRelay(unittest.TestCase):
    def tar(self,contents,index):
        b=io.BytesIO()
        with tarfile.open(fileobj=b,mode="w:gz") as t:
            for n,v in {**contents,"a04_live/SHA256SUMS":index}.items():
                i=tarfile.TarInfo(n);i.size=len(v);t.addfile(i,io.BytesIO(v))
        return b.getvalue()
    def test_archive(self):
        raw=b"evidence"
        t=self.tar({"a04_live/x":raw},(r.sha(raw)+"  ./x\n").encode())
        self.assertEqual(r.verify_tar(t),{"a04_live/x":raw})
    def test_changed(self):
        with self.assertRaises(ValueError):r.verify_tar(self.tar({"a04_live/x":b"bad"},(r.sha(b"ok")+"  ./x\n").encode()))
    def test_unindexed(self):
        with self.assertRaises(ValueError):r.verify_tar(self.tar({"a04_live/x":b"bad"},b""))
    def test_traversal(self):
        with self.assertRaises(ValueError):r.verify_tar(self.tar({"a04_live/../x":b"bad"},b""))
    def test_ids(self):
        for x in ("0","-1","1.0","١"):
            with self.assertRaises(ValueError):r.number(x)
        self.assertEqual(r.number("123"),123)
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):r.decode(b'{"a":1,"a":2}')
if __name__=="__main__":unittest.main()
