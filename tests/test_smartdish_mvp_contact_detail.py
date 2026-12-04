import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_contact_detail import ContactDetail,NORMAL

class TestContactDetail(unittest.TestCase):
    def test_full_retains_all(self):
        d=ContactDetail()
        for c in (*NORMAL,"UNEXPECTED","UNIDENTIFIED","NEW"):
            self.assertTrue(d.retain("p","t",c,0))
            self.assertTrue(d.retain("p","t",c,1))
        self.assertEqual(d.summary()["omitted_normal_rows"],0)
    def test_normal_exact_counts(self):
        d=ContactDetail(False)
        for c in NORMAL:
            for _ in range(3):
                self.assertFalse(d.retain("p","t",c,10))
        self.assertFalse(d.retain("q","t","TRAY_DISH",10))
        self.assertEqual(d.summary()["omitted_normal_rows"],16)
        self.assertEqual(len(d.summary()["counts"]),6)
        self.assertFalse(d.summary()["contact_absence_proven"])
        self.assertFalse(d.summary()["product_acceptance"])
    def test_fault_and_invalid_never_hidden(self):
        d=ContactDetail(False)
        for c in ("UNEXPECTED","UNIDENTIFIED","NEW"):
            self.assertTrue(d.retain("p","t",c,10))
        for stamp in (0,-1,None,False):
            self.assertTrue(d.retain("p","t","GROUND_SUPPORT",stamp))
        self.assertEqual(d.summary()["omitted_normal_rows"],0)
    def test_bad_flag(self):
        for flag in ("false",0,None):
            with self.assertRaisesRegex(ValueError,"FLAG_TYPE"):
                ContactDetail(flag)

if __name__=="__main__":unittest.main()
