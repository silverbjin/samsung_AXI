import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import smartdish_qw_to_return_p3_admission as p

class Admission(unittest.TestCase):
    def setUp(self):
        self.ledger = dict(next=dict(task=p.TASK), goal_pass=False, owner_acceptance='HOLD',
            motion_authorization='DELEGATED_DEV_OFF_ONLY_FINAL_OWNER_HOLD',
            qw_to_return_payload_physics=dict(product_acceptance=False, goal_rtf=.8,
                frozen=['ECM_SHUTDOWN_EXTENSION','640X480','RETAIN_ALL_SENSORS','SAFETY_CONTRACT'],
                p2=dict(terminal_join=dict(source_sha=p.P2_PIN,job=p.P2_JOB,state_sha256=p.P2_DIGEST,
                    status='TERMINAL_JOINED_DIAGNOSTIC_HOLD_ATTRIBUTION',verified_files=100,product_acceptance=False)),
                p3=dict(reference_sha256=p.REF_DIGEST,reference_scope=p.REFERENCE_SCOPE,tests_pass=7,
                    reference_run='reference',reference_length_m=6.97)))
        self.ref = dict(scope=p.REFERENCE_SCOPE,run_id='reference',product_acceptance=False,native_samples=100,
                        route=dict(length_m=6.97,resampled=[[0,0]]*101))
        self.state = dict(source_sha=p.P2_PIN,status='TERMINAL_DIAGNOSTIC',product_acceptance=False)
    def check(self):
        return p.preflight(self.ledger,self.ref,self.state,ledger_head='a'*40)
    def test_no_motion(self):
        r=self.check();self.assertEqual(r['order'],list(p.ORDER));self.assertIs(r['motion_authorized'],False)
        self.assertIs(r['product_acceptance'],False)
    def test_wrong_stage(self):
        self.ledger['next']['task']='P4';self.assertRaisesRegex(ValueError,'WRONG_STAGE',self.check)
    def test_policy_change(self):
        self.ledger['qw_to_return_payload_physics']['frozen'].remove('640X480');self.assertRaisesRegex(ValueError,'FROZEN_POLICY',self.check)
    def test_p2_wrong_job(self):
        self.ledger['qw_to_return_payload_physics']['p2']['terminal_join']['job']='other';self.assertRaisesRegex(ValueError,'P2_IDENTITY',self.check)
    def test_p2_running(self):
        self.state['status']='RUNNING';self.assertRaisesRegex(ValueError,'P2_TERMINAL',self.check)
    def test_reference_not_new_arm(self):
        self.ref['scope']='P3_INDEPENDENT_ROUTE_DIAGNOSTIC';self.assertRaisesRegex(ValueError,'REFERENCE_SCOPE',self.check)
    def test_reference_coverage(self):
        self.ref['native_samples']=79;self.assertRaisesRegex(ValueError,'REFERENCE_COVERAGE',self.check)
    def test_raw_sha(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'x.json';f.write_text('{"a":1}');h=hashlib.sha256(f.read_bytes()).hexdigest()
            self.assertEqual(p.read_json(f,h),{'a':1});f.write_text('{"a":2}')
            self.assertRaisesRegex(ValueError,'RAW_SHA_MISMATCH',p.read_json,f,h)


class RoutePolicy(unittest.TestCase):
    def setUp(self):
        fixture=Admission()
        fixture.setUp()
        self.ledger,self.ref,self.state=fixture.ledger,fixture.ref,fixture.state
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.archive=Path(self.tmp.name)/'archive'
        self.archive.write_bytes(b'fixture')
        patcher=patch.object(p,'NO_GOAL_ARCHIVE',hashlib.sha256(b'fixture').hexdigest())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.p3=self.ledger['qw_to_return_payload_physics']['p3']
        self.p3['route_admission_policy']=dict(version=p.POLICY,scope='WSL2_GUI_AI_OFF_SIMULATION_DIAGNOSTIC_ONLY',
            no_goal_readiness_required=True,no_goal_clean_shutdown_required=False,known_shutdown_red_allowed_for_diagnostic_entry=True,
            product_clean_shutdown_required=True,product_acceptance=False,owner_acceptance='HOLD',live_safety_required=True,independent_raw_review_required=True)
        self.r=dict(source_sha=p.NO_GOAL_PIN,run_id=p.NO_GOAL_RUN,archive_sha256=p.NO_GOAL_ARCHIVE,archive_internal_files_verified=125,
            status='TERMINAL_JOINED_READY_DIAGNOSTIC_SHUTDOWN_RED',readiness='PASS_SCOPE_LIMITED',motion_authorized=False,product_acceptance=False,
            raw_stop_replay=dict(scope='INDEPENDENT_ARCHIVED_NO_GOAL_READINESS_ONLY',nav_events=0,unique_callbacks=143,final_continuous_stop_s=1.323,last_age_s=.026),
            shutdown=dict(status='RED',known_symptom=True,fault='CRASH_OR_KILL:[gazebo-3] Segmentation fault (core dumped)',
                all_writers_exited=True,remaining_processes=0,owner_lock_available=True,lifecycle_ack=3,ecm_complete_gaps=0))
        self.p3['runtime']=dict(owner_run=self.r)
    def route(self):
        return p.route_entry_policy(self.ledger,self.ref,self.state,ledger_head='a'*40,archive_path=self.archive)
    def test_known_shutdown_red_not_blocker(self):
        r=self.route()
        self.assertEqual(r['verdict'],'DIAGNOSTIC_ROUTE_ENTRY_ELIGIBLE')
        self.assertEqual(r['product_shutdown_gate'],'REQUIRED_UNCHANGED')
        self.assertIs(r['motion_authorized'],False)
        self.assertIs(r['product_acceptance'],False)
    def test_unknown_shutdown_fault_blocked(self):
        self.r['shutdown']['known_symptom']=False
        self.assertRaisesRegex(ValueError,'TERMINAL_SCOPE',self.route)
    def test_residual_blocked(self):
        self.r['shutdown']['remaining_processes']=1
        self.assertRaisesRegex(ValueError,'TERMINAL_SCOPE',self.route)
    def test_stop_blocked(self):
        self.r['raw_stop_replay']['final_continuous_stop_s']=1.29
        self.assertRaisesRegex(ValueError,'NO_GOAL_STOP',self.route)
    def test_no_product_gate_waiver(self):
        self.p3['route_admission_policy']['product_clean_shutdown_required']=False
        self.assertRaisesRegex(ValueError,'ROUTE_POLICY',self.route)
    def test_archive_tamper(self):
        self.archive.write_bytes(b'wrong')
        self.assertRaisesRegex(ValueError,'NO_GOAL_ARCHIVE_SHA',self.route)
    def test_readiness_missing(self):
        self.r['readiness']='FAIL'
        self.assertRaisesRegex(ValueError,'NO_GOAL_JOIN',self.route)

if __name__=='__main__':unittest.main()

