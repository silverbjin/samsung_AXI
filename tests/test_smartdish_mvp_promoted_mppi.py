import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_promoted_mppi import approval,I2_SOURCE,I2_ARCHIVE
def ledger():
    return dict(goal_pass=False,owner_acceptance="HOLD",integrated_profile=dict(mppi1500="OWNER_MANUAL_PROMOTION_APPROVED_DEVELOPMENT_PROFILE_ONLY",i2_runtime_admission=dict(manual_promotion=dict(decision="OWNER_APPROVED_MPPI1500",source_sha=I2_SOURCE,archive_sha256=I2_ARCHIVE,historical_physical="FAIL_TRAY_SUPPORT_STEP_UNPROVEN",waived_gate="I2_PROMOTION_ONLY_EVERY_1MS_POSITIVE_TRAY_SUPPORT",runtime_safety_unchanged=True,full_product_qa_unchanged=True,owner_acceptance="HOLD",new_motion_authorized=False))))
class Test(unittest.TestCase):
    def test_approved(self):self.assertEqual(approval(ledger())["decision"],"OWNER_APPROVED_MPPI1500")
    def test_no_motion(self):
        l=ledger();l["integrated_profile"]["i2_runtime_admission"]["manual_promotion"]["new_motion_authorized"]=True
        with self.assertRaisesRegex(ValueError,"SCOPE"):approval(l)
    def test_historical_red(self):
        l=ledger();l["integrated_profile"]["i2_runtime_admission"]["manual_promotion"]["historical_physical"]="PASS"
        with self.assertRaisesRegex(ValueError,"SCOPE"):approval(l)
    def test_source_binding(self):
        l=ledger();l["integrated_profile"]["i2_runtime_admission"]["manual_promotion"]["source_sha"]="a"*40
        with self.assertRaisesRegex(ValueError,"APPROVAL"):approval(l)
    def test_no_acceptance(self):
        l=ledger();l["goal_pass"]=True
        with self.assertRaisesRegex(ValueError,"LEDGER"):approval(l)
if __name__=="__main__":unittest.main()
