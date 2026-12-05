import pathlib,sys,unittest,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from smartdish_mvp_i5_full_owner_probe import SPEC,BULLET_SPEC,PURPOSE,source,apply_collision_candidate
from test_smartdish_mvp_i3_live_route import Tests as Legacy,P,H,R
from smartdish_mvp_i3_live_route import check_release
class ProbeTests(unittest.TestCase):
    def rows(self):
        row,l,prior=Legacy().rows()
        l["integrated_profile"]["native_ingress"]="LIVE_ROUTE_DIAGNOSTIC_PASS"
        l["integrated_profile"]["i5"]["next_detail"]="FULL_OWNER_ACTUAL_PHASE_SERVER_PROBE_AND_SCHEDULER_ADMISSION"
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
    def bullet_rows(self):
        row,l,prior=self.rows()
        l["integrated_profile"]["i5"]["next_detail"]="I5_BULLET_FULL_OWNER_DIAGNOSTIC_ADMISSION"
        row["i5_server_probe"]=BULLET_SPEC.copy();l["next"]["claim"]["probe_scope"]=BULLET_SPEC.copy()
        return row,l,prior
    def test_bullet_exact(self):
        self.assertEqual(check_release(*self.bullet_rows(),P,R,H)["i5_server_probe"],BULLET_SPEC)
    def test_bullet_wrong_review(self):
        row,l,prior=self.bullet_rows();l["integrated_profile"]["i5"]["collision_screen"]["review_sha256"]="bad"
        with self.assertRaisesRegex(ValueError,"BULLET_PRIOR"):check_release(row,l,prior,P,R,H)
    def test_candidate_world_default_and_only_factor(self):
        import xml.etree.ElementTree as E
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"world.sdf";original=b'<sdf version="1.9"><world name="restaurant"><model name="x"/></world></sdf>';p.write_bytes(original)
            route=dict(i5_server_probe=SPEC,product_acceptance=False,motion_authorization="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY")
            self.assertIsNone(apply_collision_candidate(p,route));self.assertEqual(p.read_bytes(),original)
            route["i5_server_probe"]=BULLET_SPEC
            r=apply_collision_candidate(p,route);self.assertTrue(r["geometry_unchanged"])
            root=E.parse(p).getroot();w=root.find("world");self.assertEqual(w.findtext("physics/dart/collision_detector"),"bullet");w.remove(w.find("physics"))
            self.assertEqual(E.tostring(root),E.tostring(E.fromstring(original)))
            with self.assertRaisesRegex(ValueError,"COLLISION_ORIGINAL_PHYSICS"):apply_collision_candidate(p,route)
    def test_bullet_probe_contact_scope(self):
        s=source(True);self.assertEqual(s.count("contacts(self)"),1);self.assertIn("%100!=0",s)
    def test_scope_source(self):
        s=source();self.assertEqual(s.count("if(i==0)sched_sample(info);"),1);self.assertIn("world_seq",s)
        w=(ROOT/"src/restaurant_bringup/launch/world.launch.py").read_text()
        self.assertIn("server=GroupAction(scoped=True",w);self.assertEqual(w.count("SetEnvironmentVariable('LD_PRELOAD',probe)"),1)
        n=(ROOT/"scripts/smartdish_a04_no_goal.py").read_text()
        self.assertIn("explicit_localization_start=p3_route or i5_probe",n);self.assertIn("if p3_route or i5_probe:",n)
if __name__=="__main__":unittest.main()
