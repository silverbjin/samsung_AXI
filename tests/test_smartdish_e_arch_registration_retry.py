import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_smartdish_e_arch_registration_shadow import ID,snapshot,RegistrationWindow
def snap(s,at,complete=True,x=0.,history=None):
    d=snapshot(s,at,complete,x);d["historical"]=history or {};return d
def probe(s,x=0.):return snapshot(s,10.,True,x)["current"]
class Tests(unittest.TestCase):
    def prepared(self):
        w=RegistrationWindow(ID,retry_original_pairs=True)
        self.assertEqual(w.observe(ID,snap(1000000000,10.),10.01)["status"],"EXACT_CURRENT")
        self.assertEqual(w.observe(ID,snap(1100000000,10.25,False),10.26)["status"],"RECENT_ORIGINAL_TF_PENDING")
        return w
    def test_late_original_pair(self):
        w=self.prepared();d=snap(1200000000,10.49,False,history={"1100000000":probe(1100000000)})
        self.assertEqual(w.pending_stamps(d,10.55),(1100000000,))
        r=w.observe(ID,d,10.55);self.assertEqual(r["status"],"RECENT_ORIGINAL_TF_PENDING")
        self.assertEqual(r["reason"],"ARCH_REGISTRATION_RECOVERED_ORIGINAL_PAIR")
        self.assertEqual(r["pair_received_s"],10.25);self.assertEqual(r["pair_stamp_ns"],1100000000)
    def test_no_query_no_forgiveness(self):
        w=self.prepared()
        r=w.observe(ID,snap(1200000000,10.49,False),10.55)
        self.assertEqual(r["status"],"FAIL");self.assertEqual(r["reason"],"ARCH_REGISTRATION_RETRY_QUERY_SET")
    def test_query_still_missing(self):
        w=self.prepared();q=snapshot(1100000000,10.25,False)["current"]
        r=w.observe(ID,snap(1200000000,10.49,False,history={"1100000000":q}),10.55)
        self.assertEqual(r["reason"],"ARCH_REGISTRATION_ORIGINAL_PAIR_EXPIRED")
    def test_bad_historical_geometry_sticky(self):
        w=self.prepared()
        r=w.observe(ID,snap(1200000000,10.49,False,history={"1100000000":probe(1100000000,.11)}),10.55)
        self.assertEqual(r["reason"],"ACTUAL_MOVING_REGISTRATION")
        self.assertEqual(w.observe(ID,snap(1250000000,10.56),10.57)["status"],"FAIL")
    def test_bad_current_not_replaced(self):
        w=self.prepared();self.assertEqual(w.observe(ID,snap(1200000000,10.49,True,.11),10.50)["status"],"FAIL")
    def test_expired_original_not_selected(self):
        w=self.prepared()
        d=snap(1200000000,10.8,False)
        self.assertEqual(w.pending_stamps(d,10.81),())
        self.assertEqual(w.observe(ID,d,10.81)["status"],"MISSING")
    def test_new_uuid_cannot_use_old_pose(self):
        w=RegistrationWindow(ID|{"goal_uuid":"c"*32},retry_original_pairs=True)
        d=snap(1200000000,10.49,False)
        self.assertEqual(w.pending_stamps(d,10.55),())
        self.assertEqual(w.observe(ID|{"goal_uuid":"c"*32},d,10.55)["status"],"MISSING")
if __name__=="__main__":unittest.main()
