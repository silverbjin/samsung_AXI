import sys,unittest,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_settle_review import verify_trace
D=hashlib.sha256(b"payload").hexdigest()
TOPICS={"/clock":{"count":1,"ordered_payload_digest":hashlib.sha256(bytes.fromhex(D)).hexdigest()}}
S=f"S\t/clock\t0\t1\t2\t3\t{D}\n"
R=f"R\t/clock\t4\t{D}\n"
class Tests(unittest.TestCase):
    def test_exact(self):self.assertEqual(verify_trace([S,R],TOPICS),1)
    def test_loss(self):
        with self.assertRaisesRegex(ValueError,"TRACE_PARITY"):verify_trace([S],TOPICS)
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"TRACE_SEND"):verify_trace([S,S,R],TOPICS)
    def test_wrong_hash(self):
        with self.assertRaisesRegex(ValueError,"TRACE_PARITY"):verify_trace([S,R.replace(D,"0"*64)],TOPICS)
    def test_bad_ordinal(self):
        with self.assertRaisesRegex(ValueError,"ORDINALS"):verify_trace([S.replace("\t0\t","\t1\t"),R],TOPICS)
if __name__=="__main__":unittest.main()
