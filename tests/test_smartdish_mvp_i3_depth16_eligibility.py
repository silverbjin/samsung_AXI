import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_depth16_eligibility import combine,SOURCE,BINARY,COUNTS
class Test(unittest.TestCase):
    def fixture(self):
        claims={k:"depth16-"+k for k in COUNTS}
        claims["TO_TABLE"]="MVP_I3_DEPTH16_TABLE_3883423_306023"
        rows={k:(str(i+1)*64,dict(scope="I3_ISOLATED_DDS_INDEPENDENT_REVIEW_ONLY",leg=k,claim_id=claims[k],source_sha=SOURCE,binary_sha256=BINARY,diagnostic_depth=16,zero_loss=True,records=n,settle_elapsed_s=.25,product_acceptance=False,motion_authorization="NONE",live_safety="NOT_RUN",terminal_sha256="a"*64,trace_sha256="b"*64)) for i,(k,n) in enumerate(COUNTS.items())}
        return rows,claims
    def test_exact(self):
        a,c=self.fixture();self.assertEqual(combine(a,c)["records"],419105)
    def test_mixed_depth(self):
        a,c=self.fixture();a["TO_RETURN"][1]["diagnostic_depth"]=5
        with self.assertRaisesRegex(ValueError,"CONFIGURATION"):combine(a,c)
    def test_mixed_binary(self):
        a,c=self.fixture();a["TO_HOME"][1]["binary_sha256"]="c"*64
        with self.assertRaisesRegex(ValueError,"CONFIGURATION"):combine(a,c)
    def test_missing_leg(self):
        a,c=self.fixture();del a["TO_HOME"]
        with self.assertRaisesRegex(ValueError,"LEGS"):combine(a,c)
    def test_live_not_granted(self):
        a,c=self.fixture();a["TO_RETURN"][1]["motion_authorization"]="LIVE"
        with self.assertRaisesRegex(ValueError,"AUTHORITY"):combine(a,c)
if __name__=="__main__":unittest.main()
