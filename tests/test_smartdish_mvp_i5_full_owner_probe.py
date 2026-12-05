import pathlib,sys,unittest,tempfile,json,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from smartdish_mvp_i5_full_owner_probe import SPEC,BULLET_SPEC,ODE_MATCHED_SPEC,P00_SPEC,PURPOSE,source,detector_source,apply_collision_candidate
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
    def test_matched_ode_requires_exact_reliable_scope(self):
        row,l,prior=self.rows();i=l["integrated_profile"]["i5"];c=l["next"]["claim"]
        h="9919969e86c943225d30d51c00b29b1273270c5905ddf65187b0710b35ae08fd"
        i["next_detail"]="I5_ODE_RELIABLE_MATCHED_ADMISSION"
        i["dds_active_route_closure"]=dict(status="MITIGATION_VALIDATED_ACTIVE_ROUTE_ONLY",receipt_sha256=h)
        i["matched_ode_comparison"]=dict(status="ADMISSION_CI_VERIFIED",product_acceptance=False,admission_ci=dict(conclusion="success",source_sha=H,run_id=row["component_run"],receipt_sha256=row["component_receipt_sha256"]))
        row["i5_server_probe"]=ODE_MATCHED_SPEC.copy();c.update(probe_scope=ODE_MATCHED_SPEC.copy(),diagnostic_scope="I5_ODE_MATCHED_RELIABLE_STOP",transport="LOCALHOST_DEFAULT",stop_odom_reliability="RELIABLE",dds_scope_receipt_sha256=h)
        self.assertTrue(check_release(row,l,prior,P,R,H)["dds_stop_reliable"])
        c["stop_odom_reliability"]="BEST_EFFORT"
        with self.assertRaisesRegex(ValueError,"ODE_MATCHED_ADMISSION"):check_release(row,l,prior,P,R,H)
    def test_p00_exact_matched_admission_and_sparse_source(self):
        row,l,prior=self.rows();i=l["integrated_profile"]["i5"];c=l["next"]["claim"]
        h="e379cc8cbcebe7d00b013df4cf83fc44a0e9fdaf234408ddea8770f7dabb5536"
        i["next_detail"]="I5_P00_NATIVE_PRODUCT_QA_ADMISSION"
        i["matched_collision_result"]=dict(status="BULLET_MATCHED_EFFECT_OBSERVED",receipt_sha256=h)
        i["dds_active_route_closure"]=dict(status="MITIGATION_VALIDATED_ACTIVE_ROUTE_ONLY")
        i["p00_product_qa"]=dict(status="ADMISSION_CI_VERIFIED",product_acceptance=False,admission_ci=dict(conclusion="success",source_sha=H,run_id=row["component_run"],receipt_sha256=row["component_receipt_sha256"]))
        row["i5_server_probe"]=P00_SPEC.copy();c.update(probe_scope=P00_SPEC.copy(),diagnostic_scope="P00_BULLET_NATIVE_PRODUCT_QA",transport="LOCALHOST_DEFAULT",stop_odom_reliability="RELIABLE",matched_collision_receipt_sha256=h)
        self.assertTrue(check_release(row,l,prior,P,R,H)["dds_stop_reliable"])
        c["stop_odom_history_depth"]=32
        with self.assertRaises((KeyError,ValueError)):check_release(row,l,prior,P,R,H)
        i["p00_dds_recurrence"]=dict(status="CLOSED_PRE_GOAL_RELIABLE_DEPTH5_LOSS_ARCHIVE_VERIFIED",review_sha256="3065773c481da0ddc55a2f3289258043c55d2f3c81a5d817bee4a8663f673527",archive_sha256="8f6c50fd69e1d5c64319119b84ab783d83a2bd8ca15babac49f3535d0bbb5c4f",reported_lost=2,goals=0,root_cause="UNPROVEN",run_id="old")
        c.update(prior_p00_red_review_sha256=i["p00_dds_recurrence"]["review_sha256"],retry_index=1)
        self.assertEqual(check_release(row,l,prior,P,R,H)["stop_odom_history_depth"],32)
        c["p01_contact_native"]=True;i["next_detail"]="I5_P01_CONTACT_NATIVE_ADMISSION"
        i["p00_archive_recovery"]=dict(review_sha256="38714b3af080b86805783138a02acfd2ee198194ae7615ec2af2ef3f370448b3",run_id="p00-old",product_acceptance=False)
        i["p01_contact_native"]=dict(i["p00_product_qa"],component_screen_sha256="04204f59fd6b2f26006bad8fc9c69bff11779f4eca03c0a3e124a2d6591573cb")
        c.update(p01_screen_sha256=i["p01_contact_native"]["component_screen_sha256"],prior_p00_archive_review_sha256=i["p00_archive_recovery"]["review_sha256"])
        self.assertTrue(check_release(row,l,prior,P,R,H)["p01_contact_native"])
        c.update(p01_odom_writer_depth=64,prior_p01_red_review_sha256="a9e029252eb24ecada112a1e72f7c883f36dd39865a1234bbb16dfc54c79a560");i["next_detail"]="I5_P01_D06_WRITER_ADMISSION"
        i["p01_d06_writer"]=dict(prior_review_sha256=c["prior_p01_red_review_sha256"],prior_run_id="p01-old",prior_goals=0,prior_reported_lost=2,component_actual_depths=[10,64,32],root_cause="UNPROVEN",product_acceptance=False)
        self.assertEqual(check_release(row,l,prior,P,R,H)["p01_odom_writer_depth"],64)
        c.update(p02_solver_affinity=[12,13],p02_prior_review_sha256="667f323514ec89c8aedc51ff7bc50b8b545ca2affe67c64aeba8f70da0c1a9c0",p02_comparison_sha256="3b8cf27a8b2b575dd65043b7bfe4052752e8f1138069b341488cff40a78eb5f1")
        i["p01_contact_native"].update(review_sha256=c["p02_prior_review_sha256"],run_id="old")
        i["p02_solver_affinity"]=dict(i["p01_contact_native"],prior_review_sha256=c["p02_prior_review_sha256"],comparison_sha256=c["p02_comparison_sha256"],component_topology="OWNER_16CPU_8_SMT_PAIRS")
        i["next_detail"]="I5_P02_SOLVER_AFFINITY_ADMISSION"
        self.assertEqual(check_release(row,l,prior,P,R,H)["p02_solver_affinity"],[12,13])
        c.update(p03_nav_composition=True,p03_prior_review_sha256="4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41",p03_comparison_sha256="b5adc2374467e9210c5ce6d14543d77144712aee52bc0d5ebe7a55bfc273b309")
        i["p02_solver_affinity"].update(review_sha256=c["p03_prior_review_sha256"],run_id="p02-old")
        i["p02_affinity_comparison"]=dict(receipt_sha256=c["p03_comparison_sha256"],decision="RETAIN_P02_DIAGNOSTIC_FOR_P03_NOT_DEFAULT_PROMOTION",dds_zero_loss=True,physical_derivative_pass=True)
        i["p03_nav_composition"]=dict(i["p02_solver_affinity"],p03_prior_review_sha256=c["p03_prior_review_sha256"],p03_comparison_sha256=c["p03_comparison_sha256"],component_overlay_scope="OFFICIAL_NAV2_CONTAINER_ONLY")
        i["next_detail"]="I5_P03_NAV_COMPOSITION_ADMISSION"
        self.assertTrue(check_release(row,l,prior,P,R,H)["p03_nav_composition"])
        c["p03_nav_composition"]=False
        with self.assertRaisesRegex(ValueError,"P03_COMPOSITION_ADMISSION"):check_release(row,l,prior,P,R,H)
        for k in ("p03_nav_composition","p03_prior_review_sha256","p03_comparison_sha256"):c.pop(k)
        c.update(p04_launch_partition=True,p04_p03_red_sha256="c54f1421a6ba3d30512fe596d73164918c265f2203e70719d0a1a8f684dda26e",p04_p02_review_sha256="4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41")
        i["p03_red_observation"]=dict(receipt_sha256=c["p04_p03_red_sha256"],decision="REJECT_COMPOSITION_RETAIN_P02_DIAGNOSTIC")
        i["p04_launch_partition"]=dict(i["p02_solver_affinity"],p04_p03_red_sha256=c["p04_p03_red_sha256"],component_scope="LAUNCH_CHILD_LEADERS_EXCLUDE_SOLVER_PAIR")
        i["next_detail"]="I5_P04_LAUNCH_PARTITION_ADMISSION"
        self.assertTrue(check_release(row,l,prior,P,R,H)["p04_launch_partition"])
        c["p04_launch_partition"]=False
        with self.assertRaisesRegex(ValueError,"P04_PARTITION_ADMISSION"):check_release(row,l,prior,P,R,H)
        for k in ("p04_launch_partition","p04_p03_red_sha256","p04_p02_review_sha256"):c.pop(k)
        i["next_detail"]="I5_P02_SOLVER_AFFINITY_ADMISSION"
        c.update(p05_solver_mask=[12,13,14,15],p05_p04_comparison_sha256="92fc147d4998a3c09e2110ceca0cfeb1fb45074e5005c770d2938609dadb7ff2",p05_p02_review_sha256="4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41")
        i["p04_partition_comparison"]=dict(receipt_sha256=c["p05_p04_comparison_sha256"],decision="P04_NOT_PROMOTED_NO_OBSERVED_GAIN_KEEP_P02_DIAGNOSTIC",matched_static=True,all_routes_matched=True)
        i["p05_solver_mask"]=dict(i["p02_solver_affinity"],p05_p04_comparison_sha256=c["p05_p04_comparison_sha256"],component_scope="SOLVER_TWO_SMT_PAIRS_NO_CPU_RESERVATION")
        i["next_detail"]="I5_P05_SOLVER_MASK_ADMISSION"
        self.assertEqual(check_release(row,l,prior,P,R,H)["p05_solver_mask"],[12,13,14,15])
        c["p05_solver_mask"]=[12,14]
        with self.assertRaisesRegex(ValueError,"P05_MASK_ADMISSION"):check_release(row,l,prior,P,R,H)
        for k in ("p05_solver_mask","p05_p04_comparison_sha256","p05_p02_review_sha256"):c.pop(k)
        i["next_detail"]="I5_P02_SOLVER_AFFINITY_ADMISSION"
        c["p02_solver_affinity"]=[0,1]
        with self.assertRaisesRegex(ValueError,"P02_AFFINITY_ADMISSION"):check_release(row,l,prior,P,R,H)
        for k in ("p02_solver_affinity","p02_prior_review_sha256","p02_comparison_sha256"):c.pop(k)
        i["next_detail"]="I5_P01_D06_WRITER_ADMISSION"
        self.assertNotIn("sched_setaffinity",detector_source())
        self.assertIn("sched_setaffinity",detector_source(True))
        self.assertIn("CPU_SET(15,&mask)",detector_source(True,[12,13,14,15]))
        self.assertNotIn("CPU_SET(15,&mask)",detector_source(True))
        with self.assertRaisesRegex(ValueError,"P05_MASK"):detector_source(True,[12,14])
        c["prior_p01_red_review_sha256"]="bad"
        with self.assertRaisesRegex(ValueError,"D06_WRITER_ADMISSION"):check_release(row,l,prior,P,R,H)
        c.pop("p01_odom_writer_depth");c.pop("prior_p01_red_review_sha256");i["next_detail"]="I5_P01_CONTACT_NATIVE_ADMISSION"
        c["p01_screen_sha256"]="bad"
        with self.assertRaisesRegex(ValueError,"P01_CONTACT_ADMISSION"):check_release(row,l,prior,P,R,H)
        c.pop("p01_contact_native");i["next_detail"]="I5_P00_NATIVE_PRODUCT_QA_ADMISSION"
        c["stop_odom_history_depth"]=64
        with self.assertRaisesRegex(ValueError,"P00_HISTORY"):check_release(row,l,prior,P,R,H)
        c.pop("stop_odom_history_depth")
        c["matched_collision_receipt_sha256"]="bad"
        with self.assertRaisesRegex(ValueError,"P00_ADMISSION"):check_release(row,l,prior,P,R,H)
        s=detector_source();self.assertIn("count%1000",s);self.assertNotIn("World4step",s);self.assertNotIn("CLOCK_THREAD_CPUTIME_ID",s)
    def test_d06_writer_overlay_only(self):
        from smartdish_mvp_i3_live_route import apply_p01_odom_writer
        import copy
        b=[dict(ros_topic_name="/odom",ros_type_name="nav_msgs/msg/Odometry",direction="GZ_TO_ROS"),dict(ros_topic_name="/scan")]
        original=copy.deepcopy(b)
        self.assertIsNone(apply_p01_odom_writer(b,None));self.assertEqual(b,original)
        route=dict(p01_contact_native=True,dds_stop_reliable=True,stop_odom_history_depth=32,p01_odom_writer_depth=64)
        self.assertEqual(apply_p01_odom_writer(b,route)["requested_depth"],64)
        self.assertEqual(b[1],original[1]);b[0].pop("publisher_queue");self.assertEqual(b,original)
        with self.assertRaisesRegex(ValueError,"D06_SCOPE"):apply_p01_odom_writer(b,dict(route,p01_odom_writer_depth=128))
        with self.assertRaisesRegex(ValueError,"D06_ODOM_TOPIC"):apply_p01_odom_writer(b+b,route)
    def test_bullet_exact(self):
        self.assertEqual(check_release(*self.bullet_rows(),P,R,H)["i5_server_probe"],BULLET_SPEC)
    def test_bullet_wrong_review(self):
        row,l,prior=self.bullet_rows();l["integrated_profile"]["i5"]["collision_screen"]["review_sha256"]="bad"
        with self.assertRaisesRegex(ValueError,"BULLET_PRIOR"):check_release(row,l,prior,P,R,H)
    def test_candidate_world_default_and_only_factor(self):
        import xml.etree.ElementTree as E
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"world.sdf";original=b'<sdf version="1.9"><world name="restaurant"><model name="x"/></world></sdf>';p.write_bytes(original)
            scene=dict(world_sha256=hashlib.sha256(original).hexdigest(),observer_only_overlay=True,stack_id="fixture")
            m=p.with_suffix(".manifest.json");m.write_text(json.dumps(scene))
            route=dict(i5_server_probe=SPEC,product_acceptance=False,motion_authorization="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY")
            self.assertIsNone(apply_collision_candidate(p,route,scene));self.assertEqual(p.read_bytes(),original)
            route["i5_server_probe"]=BULLET_SPEC
            r=apply_collision_candidate(p,route,scene);self.assertTrue(r["geometry_unchanged"])
            self.assertEqual(scene["world_sha256"],hashlib.sha256(p.read_bytes()).hexdigest());self.assertEqual(json.loads(m.read_text()),scene)
            self.assertEqual(r["manifest_world_sha256"],r["after_sha256"]);self.assertEqual(scene["stack_id"],"fixture")
            root=E.parse(p).getroot();w=root.find("world");self.assertEqual(w.findtext("physics/dart/collision_detector"),"bullet");w.remove(w.find("physics"))
            self.assertEqual(E.tostring(root),E.tostring(E.fromstring(original)))
            with self.assertRaisesRegex(ValueError,"COLLISION_ORIGINAL_PHYSICS"):apply_collision_candidate(p,route,scene)
    def test_world_preimage_drift_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"world.sdf";p.write_text('<sdf><world name="restaurant"/></sdf>')
            scene=dict(world_sha256="wrong",observer_only_overlay=True)
            p.with_suffix(".manifest.json").write_text(json.dumps(scene))
            before=p.read_bytes()
            with self.assertRaisesRegex(ValueError,"MANIFEST_PREIMAGE"):
                apply_collision_candidate(p,dict(i5_server_probe=BULLET_SPEC,product_acceptance=False,motion_authorization="EXISTING_OWNER_OFF_PRODUCT_PATH_ONLY"),scene)
            self.assertEqual(p.read_bytes(),before)
    def test_bullet_hash_repair_admission(self):
        row,l,prior=self.bullet_rows()
        i=l["integrated_profile"]["i5"];i["next_detail"]="I5_BULLET_FIXTURE_HASH_REPAIR_ADMISSION"
        l["next"]["claim"].update(repair_of="job_4f3c344ae8d0",repair_scope="WORLD_MANIFEST_HASH_ONLY")
        self.assertEqual(check_release(row,l,prior,P,R,H)["i5_server_probe"],BULLET_SPEC)
        i["bullet_load_hash_red"]["fixture_mutation_calls"]=1
        with self.assertRaisesRegex(ValueError,"BULLET_HASH_REPAIR"):check_release(row,l,prior,P,R,H)
    def test_d01_explicit_admission_and_reject_unverified(self):
        row,l,prior=self.bullet_rows();i=l["integrated_profile"]["i5"];c=l["next"]["claim"]
        i["next_detail"]="I5_DDS_D01_ACTUAL_PRODUCT_ADMISSION"
        h="44732cdcba1f87ec147e41cd8a664a61701d51a6ef01e7e59f385c824f8faf92"
        i["dds_actual_load"]=dict(status="CLOSED_BOTH_ARMS_EXACT_NO_MOTION_ROOT_CAUSE_UNPROVEN",claim_closed=True,receipt_sha256=h,raw_hashes_verified=128)
        i["dds_d01"]=dict(status="ADMISSION_CI_VERIFIED",root_cause="UNPROVEN",product_acceptance=False,admission_ci=dict(conclusion="success",source_sha=H,run_id=row["component_run"],receipt_sha256=row["component_receipt_sha256"]))
        c.update(diagnostic_scope="D01_EXISTING_LOCALHOST_OBSERVATION_ONLY",transport="LOCALHOST_DEFAULT",prior_dds_receipt_sha256=h)
        self.assertEqual(check_release(row,l,prior,P,R,H)["i5_server_probe"],BULLET_SPEC)
        c["transport"]="SYSTEM_DEFAULT"
        with self.assertRaisesRegex(ValueError,"DDS_D01_ADMISSION"):check_release(row,l,prior,P,R,H)
        c["transport"]="LOCALHOST_DEFAULT";i["dds_d01"]["admission_ci"]["conclusion"]="failure"
        with self.assertRaisesRegex(ValueError,"DDS_D01_ADMISSION"):check_release(row,l,prior,P,R,H)
    def test_d02_reliable_only_exact_admission(self):
        row,l,prior=self.bullet_rows();i=l["integrated_profile"]["i5"];c=l["next"]["claim"]
        h="21b7b8b90f4f7361ada4f5023fc13fae88879fc736c9e1ef7f2170cf2c03168d"
        i["next_detail"]="I5_DDS_D02_RELIABLE_STOP_ADMISSION"
        i["dds_d01"]=dict(status="D01_BOUNDARY_JOINED_OBSERVATION_ONLY",terminal_review_sha256=h)
        i["dds_d02"]=dict(status="ADMISSION_CI_VERIFIED",product_acceptance=False,root_cause="UNPROVEN",admission_ci=dict(conclusion="success",source_sha=H,run_id=row["component_run"],receipt_sha256=row["component_receipt_sha256"]))
        c.update(diagnostic_scope="D02_STOP_ODOM_RELIABLE_ONLY",transport="LOCALHOST_DEFAULT",stop_odom_reliability="RELIABLE",prior_d01_review_sha256=h)
        self.assertTrue(check_release(row,l,prior,P,R,H)["dds_stop_reliable"])
        c["stop_odom_reliability"]="BEST_EFFORT"
        with self.assertRaisesRegex(ValueError,"DDS_D02_ADMISSION"):check_release(row,l,prior,P,R,H)
        c["stop_odom_reliability"]="RELIABLE";i["next_detail"]="I5_BULLET_FULL_OWNER_DIAGNOSTIC_ADMISSION"
        with self.assertRaisesRegex(ValueError,"DDS_D02_SCOPE"):check_release(row,l,prior,P,R,H)

    def test_d03_repeat_requires_sealed_first_run_and_distinct_run(self):
        row,l,prior=self.bullet_rows();i=l["integrated_profile"]["i5"];c=l["next"]["claim"]
        h="f6655ff8b18dd25fd94bb2a65964bc0c5e08d643e225acf7e9649c779606c7b1"
        i["next_detail"]="I5_DDS_D03_RELIABLE_STOP_REPEAT_ADMISSION"
        i["dds_d02"]=dict(candidate_verdict="ONE_RUN_DDS_SCOPE_PASS_PENDING_REPEAT",terminal_review_sha256="1aa79a4fc079a157910554ce97e805a77b09dbcda0df43fc24fec82e1f0ccabd",cross_review_sha256=h,reported_lost=0,stop_reliable_verified=True,run_id="prior-run")
        i["dds_d03"]=dict(status="ADMISSION_CI_VERIFIED",product_acceptance=False,root_cause="UNPROVEN",admission_ci=dict(conclusion="success",source_sha=H,run_id=row["component_run"],receipt_sha256=row["component_receipt_sha256"]))
        c.update(diagnostic_scope="D03_STOP_ODOM_RELIABLE_REPEAT",transport="LOCALHOST_DEFAULT",stop_odom_reliability="RELIABLE",prior_cross_review_sha256=h,repeat_index=1)
        self.assertTrue(check_release(row,l,prior,P,R,H)["dds_stop_reliable"])
        i["dds_d02"]["run_id"]=c["run_id"]
        with self.assertRaisesRegex(ValueError,"DDS_D03_ADMISSION"):check_release(row,l,prior,P,R,H)
        i["dds_d02"]["run_id"]="prior-run";c["repeat_index"]=2
        with self.assertRaisesRegex(ValueError,"DDS_D03_ADMISSION"):check_release(row,l,prior,P,R,H)

    def test_bullet_probe_contact_scope(self):
        s=source(True);self.assertEqual(s.count("contacts(self)"),1);self.assertIn("%100!=0",s)
    def test_scope_source(self):
        s=source();self.assertEqual(s.count("if(i==0)sched_sample(info);"),1);self.assertIn("world_seq",s)
        w=(ROOT/"src/restaurant_bringup/launch/world.launch.py").read_text()
        self.assertIn("server=GroupAction(scoped=True",w);self.assertEqual(w.count("SetEnvironmentVariable('LD_PRELOAD',probe)"),1)
        n=(ROOT/"scripts/smartdish_a04_no_goal.py").read_text()
        self.assertIn("explicit_localization_start=p3_route or i5_probe",n);self.assertIn("if p3_route or i5_probe:",n)
if __name__=="__main__":unittest.main()
