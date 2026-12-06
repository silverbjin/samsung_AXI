import copy,hashlib,json,pathlib,tempfile,unittest,sys,xml.etree.ElementTree as E
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from smartdish_mvp_step2ms_contract import *
from smartdish_mvp_i5_full_owner_probe import P00_SPEC,PURPOSE,apply_collision_candidate
import test_smartdish_mvp_i5_full_owner_probe as legacy
from test_smartdish_mvp_i5_full_owner_probe import P,H,R
from smartdish_mvp_i3_live_route import check_release
class StepTests(unittest.TestCase):
    def rows(self):
        row,l,prior=legacy.ProbeTests().rows();i=l["integrated_profile"]["i5"];c=l["next"]["claim"]
        i["next_detail"]=DETAIL
        d=dict(i["p02_solver_affinity"],status="ADMISSION_CI_VERIFIED",product_acceptance=False,physics_step_ns=STEP,gui_receipt_sha256=FEASIBILITY,admission_ci=dict(conclusion="success",source_sha=H,run_id=row["component_run"],receipt_sha256=row["component_receipt_sha256"]),owner_component=dict(status="PASS_IMU_CADENCE_SCOPE_ONLY",source_sha=H,step_ns=STEP,motion_authorized=False,receipt_sha256="e"*64))
        i["rtf80_step2ms_product"]=d
        row.update(i5_server_probe=P00_SPEC.copy(),physics_step_ns=STEP,step2ms_gui_receipt_sha256=FEASIBILITY,step2ms_owner_component_sha256="e"*64)
        c.update(probe_scope=P00_SPEC.copy(),diagnostic_scope="P00_BULLET_NATIVE_PRODUCT_QA",transport="LOCALHOST_DEFAULT",stop_odom_reliability="RELIABLE",matched_collision_receipt_sha256=i["matched_collision_result"]["receipt_sha256"],stop_odom_history_depth=32,p01_contact_native=True,p01_screen_sha256=d["component_screen_sha256"],prior_p00_archive_review_sha256=i["p00_archive_recovery"]["review_sha256"],p01_odom_writer_depth=64,prior_p01_red_review_sha256=i["p01_d06_writer"]["prior_review_sha256"],p02_solver_affinity=[12,13],p02_prior_review_sha256=d["prior_review_sha256"],p02_comparison_sha256=d["comparison_sha256"],physics_step_ns=STEP,step2ms_gui_receipt_sha256=FEASIBILITY,step2ms_owner_component_sha256="e"*64)
        return row,l,prior
    def test_exact_admission_and_legacy_ref_preserved(self):
        row,l,prior=self.rows();orig=copy.deepcopy(l);v=check_release(row,l,prior,P,R,H)
        self.assertEqual(v["physics_step_ns"],STEP);self.assertEqual(l,orig)
        self.assertEqual(route_step(v),STEP)
    def test_reject_bad_claim(self):
        for key,val in [("physics_step_ns",1000000),("physics_step_ns",True),("p05_solver_mask",[12,13,14,15]),("step2ms_owner_component_sha256","f"*64)]:
            row,l,prior=self.rows();l["next"]["claim"][key]=val
            with self.assertRaises(ValueError):check_release(row,l,prior,P,R,H)
    def test_reject_wrong_owner_pin(self):
        row,l,prior=self.rows();l["integrated_profile"]["i5"]["rtf80_step2ms_product"]["owner_component"]["source_sha"]="f"*40
        with self.assertRaisesRegex(ValueError,"OWNER_COMPONENT"):check_release(row,l,prior,P,R,H)
    def test_world_only_candidate_step(self):
        row,l,prior=self.rows();v=check_release(row,l,prior,P,R,H)
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"world.sdf";raw=b'<sdf version="1.9"><world name="restaurant"><model name="x"/></world></sdf>';p.write_bytes(raw)
            scene=dict(world_sha256=hashlib.sha256(raw).hexdigest(),observer_only_overlay=True)
            p.with_suffix(".manifest.json").write_text(json.dumps(scene))
            receipt=apply_collision_candidate(p,v,scene)
            self.assertEqual(receipt["step_ns"],STEP);self.assertIn(b"<max_step_size>0.002</max_step_size>",p.read_bytes())
            self.assertEqual(receipt["normalized_xml_sha256"],hashlib.sha256(E.tostring(E.fromstring(raw))).hexdigest())
    def test_bridge_admission_separate(self):
        from smartdish_mvp_bridge_split import SCOPE as BS,SCREEN,PRIOR_IMU_SOURCE
        row,l,prior=self.rows();i=l["integrated_profile"]["i5"];c=l["next"]["claim"]
        i["rtf80_step2ms_product"]["owner_component"]["source_sha"]=PRIOR_IMU_SOURCE
        d=copy.deepcopy(i["rtf80_step2ms_product"]);d.update(bridge_partition=BS,bridge_screen_sha256=SCREEN,imu_reuse_scope="UNCHANGED_PHYSICS_AND_IMU_PATH_BRIDGE_CONTACT_ONLY")
        i["rtf80_step2ms_bridge_product"]=d
        row.update(bridge_partition=BS,bridge_screen_sha256=SCREEN);c.update(bridge_partition=BS,bridge_screen_sha256=SCREEN)
        self.assertEqual(check_release(row,l,prior,P,R,H)["bridge_partition"],BS)
        c["bridge_screen_sha256"]="a"*64
        with self.assertRaisesRegex(ValueError,"BRIDGE_SPLIT_BIND"):check_release(row,l,prior,P,R,H)
    def test_step_coverage(self):
        legs=[dict(leg=n,status="SUCCEEDED",start_sim_ns=a*STEP,end_sim_ns=(a+2)*STEP) for n,a in zip(("TO_TABLE","TO_RETURN","TO_HOME"),(1,5,9))]
        head="sim_ns\titeration\tdt_ns"+"\tx"*35+"\n"
        rows=[f"{i*STEP}\t{i}\t{STEP}"+"\t0"*35+"\n" for i in range(1,13)]
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"ticks.tsv";p.write_text(head+"".join(rows));self.assertEqual(verify_ticks(p,legs)["valid_rows"],12)
            for bad in (rows[:1]+rows[2:], [rows[0].replace("\t2000000\t","\t1000000\t",1)]+rows[1:],rows[:1]+["bad\n"]+rows[2:]):
                p.write_text(head+"".join(bad))
                with self.assertRaises(ValueError):verify_ticks(p,legs)
if __name__=="__main__":unittest.main()
