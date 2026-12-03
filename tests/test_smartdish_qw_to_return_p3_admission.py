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

if __name__=='__main__':unittest.main()
