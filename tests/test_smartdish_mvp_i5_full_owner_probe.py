import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from smartdish_mvp_i5_full_owner_probe import SPEC,PURPOSE,source
from test_smartdish_mvp_i3_live_route import Tests as Legacy,P,H,R
from smartdish_mvp_i3_live_route import check_release
class ProbeTests(unittest.TestCase):
    def rows(self):
        row,l,prior=Legacy().rows()
        l["integrated_profile"]["native_ingress"]="LIVE_ROUTE_DIAGNOSTIC_PASS"
        row["i5_server_probe"]=SPEC.copy()
        l["next"]["claim"].update(purpose=PURPOSE,probe_scope=SPEC.copy(),component_run=row["component_run"],component_receipt_sha256=row["component_receipt_sha256"])
        return row,l,prior
    def test_exact_new_release(self):
        self.assertEqual(check_release(*self.rows(),P,R,H)["i5_server_probe"],SPEC)
    def test_bad_probe(self):
        row,l,prior=self.rows();row["i5_server_probe"]["sched_stride"]=1
        with self.assertRaisesRegex(ValueError,"SPEC"):check_release(row,l,prior,P,R,H)
    def test_claim_missing_purpose(self):
        row,l,prior=self.rows();del l["next"]["claim"]["purpose"]
        with self.assertRaises((KeyError,ValueError)):check_release(row,l,prior,P,R,H)
    def test_prior_route_unverified(self):
        row,l,prior=self.rows();l["integrated_profile"]["i3_preparation"]["integrated_route_wiring"]["terminal_join"]["proof"]["result"]="HOLD"
        with self.assertRaisesRegex(ValueError,"PRIOR_ROUTE"):check_release(row,l,prior,P,R,H)
    def test_missing_startup_red(self):
        row,l,prior=self.rows();l["integrated_profile"]["i5"]["full_owner_startup_red"]["goals"]=1
        with self.assertRaisesRegex(ValueError,"STARTUP_RED"):check_release(row,l,prior,P,R,H)
    def test_scope_source(self):
        s=source();self.assertEqual(s.count("if(i==0)sched_sample(info);"),1);self.assertIn("world_seq",s)
        w=(ROOT/"src/restaurant_bringup/launch/world.launch.py").read_text()
        self.assertIn("server=GroupAction(scoped=True",w);self.assertEqual(w.count("SetEnvironmentVariable('LD_PRELOAD',probe)"),1)
        n=(ROOT/"scripts/smartdish_a04_no_goal.py").read_text()
        self.assertIn("explicit_localization_start=p3_route or i5_probe",n);self.assertIn("if p3_route or i5_probe:",n)
if __name__=="__main__":unittest.main()
