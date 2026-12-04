import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_qw_to_return_p1_review as r
class TestReview(unittest.TestCase):
    def test_up(self):
        self.assertEqual(r.up(0,0,0,1),(0,0,1))
    def test_scope(self):
        with self.assertRaises(ValueError):r.review(Path("/"),{"source_sha":"invalid"})
    def test_digest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x";p.write_bytes(b"abc")
            self.assertEqual(r.digest(p),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
if __name__=="__main__":unittest.main()
