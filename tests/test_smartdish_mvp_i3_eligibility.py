import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_eligibility import SOURCE,COUNTS,CLAIMS,RETURN_SHA,combine
class Tests(unittest.TestCase):
    def fixture(self):
        return {leg:(RETURN_SHA if leg=="TO_RETURN" else str(i+1)*64,dict(scope="I3_ISOLATED_DDS_INDEPENDENT_REVIEW_ONLY",source_sha=SOURCE,claim_id=CLAIMS[leg],leg=leg,zero_loss=True,records=n,settle_elapsed_s=.25,product_acceptance=False,motion_authorization="NONE",live_safety="NOT_RUN",terminal_sha256="a"*64,trace_sha256="b"*64)) for i,(leg,n) in enumerate(COUNTS.items())}
    def test_exact(self):self.assertEqual(combine(self.fixture())["records"],419105)
    def test_missing(self):
        x=self.fixture();del x["TO_HOME"]
        with self.assertRaisesRegex(ValueError,"LEGS"):combine(x)
    def test_no_promotion(self):
        x=self.fixture();x["TO_RETURN"][1]["product_acceptance"]=True
        with self.assertRaisesRegex(ValueError,"AUTHORITY"):combine(x)
    def test_loss(self):
        x=self.fixture();x["TO_HOME"][1]["zero_loss"]=False
        with self.assertRaisesRegex(ValueError,"RESULT"):combine(x)
    def test_return_reuse(self):
        x=self.fixture();x["TO_RETURN"]=("c"*64,x["TO_RETURN"][1])
        with self.assertRaisesRegex(ValueError,"RETURN_REUSE"):combine(x)
if __name__=="__main__":unittest.main()
