import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_qw_p4_mppi as p
from test_smartdish_qw06_profile_candidate import base
class Tests(unittest.TestCase):
    def setUp(self):
        self.b=base();self.b["bt_navigator"]={"ros__parameters":{"default_nav_to_pose_bt_xml":"/test/bt.xml"}}
        self.r={"generated_path":"/test/bt.xml","generated_sha256":"a"*64}
        self.release=dict(stage="P4",factor=p.FACTOR,arm=p.ARM,source_sha="c"*40,run_id="new",release_join="d"*40)
    def test_scope(self):
        self.assertIsNone(p.requested({}))
        with self.assertRaises(ValueError):p.requested({p.FLAG:p.FACTOR})
        env={p.FLAG:p.FACTOR,"SMARTDISH_QW_P3_PHASE":"ROUTE","SMARTDISH_QW_P3_ARM":p.ARM,"SMARTDISH_QW_P3_RELEASE_JOIN":"a"*40}
        self.assertEqual(p.requested(env),p.FACTOR)
        with self.assertRaises(ValueError):p.requested(env|{"SMARTDISH_QW_P3_ARM":"A1_EMPTY"})
    def test_exact_profile_and_live_parameter(self):
        with patch.object(p,"BASELINE_PARAMS",p.normalized_digest(self.b,self.r)):
            c,r=p.apply_profile(self.b,self.r,self.release)
            self.assertEqual(c["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"],1500)
            e=dict(nav_recovery_policy=self.r,p4_profile=r,p4_live_batch=p.live_batch_receipt(r,1500))
            self.assertEqual(p.review_profile(e,self.release,c,r["candidate_params"]),r)
            with self.assertRaises(ValueError):p.live_batch_receipt(r,2000)
            c["collision_monitor"]["ros__parameters"]["enabled"]=False
            with self.assertRaises(ValueError):p.review_profile(e,self.release,c,r["candidate_params"])
    def test_mixed_factor(self):
        self.assertTrue(p.verify_diff(["docs/x.md","scripts/smartdish_qw_p4_mppi.py"]))
        with self.assertRaises(ValueError):p.verify_diff(["scripts/smartdish_e_arch_contact_projection.py"])
    def test_release_frozen_and_ci(self):
        z=dict(frozen=["ECM_SHUTDOWN_EXTENSION"],p3=dict(route_runtime_release=dict(active_arm=None),final_diagnostic=dict(formal_decision="HOLD_INCOMPLETE")),goal_rtf=.8,product_acceptance=False)
        old=copy.deepcopy(z)
        c=dict(id="claim",scope=p.SCOPE,factor=p.FACTOR,baseline_sha=p.BASELINE,source_sha="c"*40,run_id="new",arm=p.ARM)
        z["p4"]=dict(owner_authorization="OWNER_APPROVED_P3_FREEZE_P4_TRANSITION_20261203",p3_formal_hold_preserved=True,baseline_runtime=p.BASELINE,mppi_release=dict(scope=p.SCOPE,source_sha="c"*40,reviewer_source_sha="c"*40,baseline_sha=p.BASELINE,factor=p.FACTOR,product_acceptance=False,ci=dict(source_sha="c"*40,conclusion="success",artifact_sha_crc="PASS"),local_component_pass=True,active_claim=c))
        l=dict(next=dict(task=p.TASK,status="P4_MPPI_ARM_CLAIMED",claim=c,job=None),goal_pass=False,owner_acceptance="HOLD",motion_authorization="DELEGATED_DEV_OFF_ONLY_FINAL_OWNER_HOLD",qw_to_return_payload_physics=z)
        o=dict(pin="c"*40,run_id="new")
        self.assertEqual(p.release_claim(l,dict(qw_to_return_payload_physics=old),o,p.ARM),c)
        z["p3"]["final_diagnostic"]["formal_decision"]="PASS"
        with self.assertRaises(ValueError):p.release_claim(l,dict(qw_to_return_payload_physics=old),o,p.ARM)
if __name__=="__main__":unittest.main()
