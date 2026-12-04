import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_mvp_i3_live_admission import qualify,prepare,read,LEDGER,TRANSPORT,PARITY
class Tests(unittest.TestCase):
    def fixture(self):
        return tuple(read(ROOT,p)[0] for p in (LEDGER,TRANSPORT,PARITY))
    def test_real_repo_receipts(self):
        r=prepare(ROOT);self.assertEqual(r["records"],419105);self.assertEqual(r["target_mppi_batch"],1500);self.assertFalse(r["live_receiver_activation"])
    def test_wrong_depth(self):
        l,t,p=self.fixture();t["diagnostic_depth"]=5;l["integrated_profile"]["i3_preparation"]["diagnostic_depth16"]["all_legs"]=t
        with self.assertRaisesRegex(ValueError,"TRANSPORT_IDENTITY"):qualify(l,t,p)
    def test_receipt_not_bound(self):
        l,t,p=self.fixture();t["missing"]=1
        with self.assertRaisesRegex(ValueError,"LEDGER_RECEIPT_BINDING"):qualify(l,t,p)
    def test_loss(self):
        l,t,p=self.fixture();t["missing"]=1;l["integrated_profile"]["i3_preparation"]["diagnostic_depth16"]["all_legs"]=t
        with self.assertRaisesRegex(ValueError,"TRANSPORT_RESULT"):qualify(l,t,p)
    def test_parity_not_live(self):
        l,t,p=self.fixture();p["live_safety"]="PASS";l["integrated_profile"]["i3_preparation"]["offline_state_parity"]=p
        with self.assertRaisesRegex(ValueError,"AUTHORITY"):qualify(l,t,p)
    def test_odom_drift(self):
        l,t,p=self.fixture();l["integrated_profile"]["odom_boundary"]="OTHER"
        with self.assertRaisesRegex(ValueError,"PROFILE"):qualify(l,t,p)
if __name__=="__main__":unittest.main()
