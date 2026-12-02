import hashlib,json,unittest
from smartdish_e_perf_profile import resolve
PIN="a"*40
RUN="fixture-1"
REQUIRED={"guard","health","raw_dds","historical_tf","contact_ecm","strict_b","provenance"}
class Contract(unittest.TestCase):
    def test_all_profiles_and_modes(self):
        for p in ("DEV","PRODUCT","ACCEPT","FORENSIC"):
            for m in ("OFF","ON"):
                r=resolve(p,m,PIN,RUN)
                self.assertEqual(set(r),{"schema_version","profile","ai_mode","source_sha","run_id","required","profile_eligible","motion_authorization","config_sha256"})
                self.assertEqual((r["schema_version"],r["profile"],r["ai_mode"],r["source_sha"],r["run_id"]),(1,p,m,PIN,RUN))
                self.assertEqual(set(r["required"]),REQUIRED)
                self.assertTrue(all(v is True for v in r["required"].values()))
                self.assertIs(r["profile_eligible"],p=="ACCEPT")
                self.assertEqual(r["motion_authorization"],"NONE")
                body={k:v for k,v in r.items() if k!="config_sha256"}
                self.assertEqual(r["config_sha256"],hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest())
    def test_default(self):
        self.assertEqual(resolve(None,"OFF",PIN,RUN),resolve("ACCEPT","OFF",PIN,RUN))
    def test_invalid(self):
        for p,m,s,r in [("","OFF",PIN,RUN),("accept","OFF",PIN,RUN),("UNKNOWN","ON",PIN,RUN),("ACCEPT","auto",PIN,RUN),("ACCEPT",True,PIN,RUN),("ACCEPT","OFF","main",RUN),("ACCEPT","OFF","G"*40,RUN),("ACCEPT","OFF",PIN,""),("ACCEPT","OFF",PIN,"a/b"),("ACCEPT","OFF",PIN,None),("ACCEPT","OFF",PIN,"a\nb"),("ACCEPT","OFF",PIN,"x"*129),([], "OFF",PIN,RUN)]:
            with self.subTest(p=p,m=m,s=s,r=r):
                with self.assertRaises(ValueError):resolve(p,m,s,r)
    def test_fresh_and_deterministic(self):
        a=resolve("DEV","OFF",PIN,RUN);b=resolve("DEV","OFF",PIN,RUN)
        self.assertEqual(a,b);a["required"]["guard"]=False
        self.assertIs(b["required"]["guard"],True)
        self.assertNotEqual(b["config_sha256"],resolve("DEV","ON",PIN,RUN)["config_sha256"])
        self.assertNotEqual(b["config_sha256"],resolve("DEV","OFF",PIN,"fixture-2")["config_sha256"])
if __name__=="__main__":unittest.main()
