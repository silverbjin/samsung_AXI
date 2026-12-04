#!/usr/bin/env python3
"""P3 read-only preflight and diagnostic route entry policy, never product acceptance."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ORDER = ('B1_LOADED', 'A1_EMPTY', 'A2_EMPTY', 'B2_LOADED')
TASK = 'P3_IDENTICAL_RETURN_ROUTE_EMPTY_LOADED'
REFERENCE_SCOPE = 'R08_LOADED_REFERENCE_ONLY_NOT_P3_ARM'
P2_PIN = '254960ecdc68a4dd5184025c78f657247e562bba'
P2_JOB = 'job_2ae0a5e35998'
P2_DIGEST = 'e7bfa394bdd5de650f42bb05fd88e197a8b1d18324f8b6124345007f5d4d7366'
REF_DIGEST = '4722b38fdda9bca31fd9f98d9ca15e3b8106c67d5e9a46f2111d671f3ca6cefb'

def need(ok, code):
    if not ok:
        raise ValueError('P3_ADMISSION_' + code)

def read_json(path, digest):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == digest, 'RAW_SHA_MISMATCH')
    return json.loads(raw)

def preflight(ledger, reference, p2_state, *, ledger_head):
    need(re.fullmatch('[0-9a-f]{40}', ledger_head), 'LEDGER_PIN')
    need(ledger['next']['task'] == TASK, 'WRONG_STAGE')
    need(ledger['goal_pass'] is False and ledger['owner_acceptance'] == 'HOLD', 'OWNER_HOLD')
    p = ledger['qw_to_return_payload_physics']
    need(p['product_acceptance'] is False and p['goal_rtf'] == .8, 'PRODUCT_POLICY')
    need(set(p['frozen']) == {'ECM_SHUTDOWN_EXTENSION','640X480','RETAIN_ALL_SENSORS','SAFETY_CONTRACT'}, 'FROZEN_POLICY')
    need(ledger['motion_authorization'] == 'DELEGATED_DEV_OFF_ONLY_FINAL_OWNER_HOLD', 'SCOPE')
    join = p['p2']['terminal_join']
    need(join['source_sha'] == P2_PIN and join['job'] == P2_JOB and join['state_sha256'] == P2_DIGEST, 'P2_IDENTITY')
    need(join['status'] == 'TERMINAL_JOINED_DIAGNOSTIC_HOLD_ATTRIBUTION' and join['verified_files'] == 100 and join['product_acceptance'] is False, 'P2_JOIN')
    need(p2_state['source_sha'] == P2_PIN and p2_state['status'] == 'TERMINAL_DIAGNOSTIC' and p2_state['product_acceptance'] is False, 'P2_TERMINAL')
    gate = p['p3']
    need(gate['reference_sha256'] == REF_DIGEST and gate['reference_scope'] == REFERENCE_SCOPE and gate['tests_pass'] >= 7, 'REFERENCE_JOIN')
    need(reference['scope'] == REFERENCE_SCOPE and reference['run_id'] == gate['reference_run'] and reference['product_acceptance'] is False, 'REFERENCE_SCOPE')
    need(reference['native_samples'] >= 80 and len(reference['route']['resampled']) == 101, 'REFERENCE_COVERAGE')
    need(abs(reference['route']['length_m'] - gate['reference_length_m']) < 1e-9, 'REFERENCE_LENGTH')
    return dict(scope='P3_READ_ONLY_RUNTIME_ADMISSION_PREFLIGHT', ledger_head=ledger_head,
                p2_source=P2_PIN, p2_job=P2_JOB, reference_sha256=REF_DIGEST, order=list(ORDER),
                verdict='PRECONDITIONS_VERIFIED_NO_MOTION', motion_authorized=False,
                goal_pass=False, product_acceptance=False, owner_acceptance='HOLD',
                required_next=['PINNED_DIAGNOSTIC_RUNTIME','NATIVE_CI_REGRESSION','OWNER_LOCK_AND_IDLE','LIVE_SAFETY_ADMISSION','INDEPENDENT_RAW_REVIEW'])


NO_GOAL_PIN = '9a1be2da35e263856728f5965dc40436a360cd73'
NO_GOAL_RUN = '20261203T001500Z-300002'
NO_GOAL_ARCHIVE = 'b970aaf2165fe1b9434be0675df14c348f33fe134448ceee8c0eaa8cc845cb7f'
POLICY = 'P3_ROUTE_ADMISSION_V2'

def route_entry_policy(ledger, reference, p2_state, *, ledger_head, archive_path):
    """Determine eligibility to IMPLEMENT/ADMIT a diagnostic route.
    Prior NO_GOAL clean exit is deliberately not an entry requirement.
    Never itself sends or authorizes a goal; each actual arm needs pinned
    CI, an exclusive lock and fresh same-session live safety admission.
    """
    base = preflight(ledger, reference, p2_state, ledger_head=ledger_head)
    p3 = ledger['qw_to_return_payload_physics']['p3']
    p = p3['route_admission_policy']
    need(p['version'] == POLICY and p['scope'] == 'WSL2_GUI_AI_OFF_SIMULATION_DIAGNOSTIC_ONLY'
         and p['no_goal_readiness_required'] is True and p['no_goal_clean_shutdown_required'] is False
         and p['known_shutdown_red_allowed_for_diagnostic_entry'] is True
         and p['product_clean_shutdown_required'] is True and p['product_acceptance'] is False
         and p['owner_acceptance'] == 'HOLD' and p['live_safety_required'] is True
         and p['independent_raw_review_required'] is True, 'ROUTE_POLICY')
    r = p3['runtime']['owner_run']
    need(r['source_sha'] == NO_GOAL_PIN and r['run_id'] == NO_GOAL_RUN
         and r['archive_sha256'] == NO_GOAL_ARCHIVE and r['archive_internal_files_verified'] == 125
         and r['status'] == 'TERMINAL_JOINED_READY_DIAGNOSTIC_SHUTDOWN_RED'
         and r['readiness'] == 'PASS_SCOPE_LIMITED' and r['motion_authorized'] is False
         and r['product_acceptance'] is False, 'NO_GOAL_JOIN')
    with archive_path.open('rb') as f:
        need(hashlib.file_digest(f, 'sha256').hexdigest() == NO_GOAL_ARCHIVE, 'NO_GOAL_ARCHIVE_SHA')
    raw = r['raw_stop_replay']
    need(raw['scope'] == 'INDEPENDENT_ARCHIVED_NO_GOAL_READINESS_ONLY'
         and raw['nav_events'] == 0 and raw['unique_callbacks'] >= 2
         and raw['final_continuous_stop_s'] >= 1.3 and 0 <= raw['last_age_s'] <= .3, 'NO_GOAL_STOP')
    q = r['shutdown']
    # Only the already identified post-readiness shutdown RED is deferred.
    # No missing writers, forced cleanup, unknown fault or residual process.
    need(q['status'] == 'RED' and q['known_symptom'] is True
         and q['fault'] == 'CRASH_OR_KILL:[gazebo-3] Segmentation fault (core dumped)'
         and q['all_writers_exited'] is True and q['remaining_processes'] == 0
         and q['owner_lock_available'] is True and q['lifecycle_ack'] == 3
         and q['ecm_complete_gaps'] == 0, 'NO_GOAL_TERMINAL_SCOPE')
    return base | dict(policy=POLICY, verdict='DIAGNOSTIC_ROUTE_ENTRY_ELIGIBLE',
         prior_no_goal_shutdown='RED_PRESERVED_NOT_ENTRY_BLOCKER',
         product_shutdown_gate='REQUIRED_UNCHANGED', motion_authorized=False,
         required_next=['PINNED_ROUTE_RUNTIME','NATIVE_CI_REGRESSION','OWNER_LOCK_AND_IDLE',
                        'LIVE_SAFETY_ADMISSION_EACH_ARM','INDEPENDENT_RAW_REVIEW'])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', type=Path, required=True)
    ap.add_argument('--ledger-head', required=True)
    ap.add_argument('--ledger-sha256', required=True)
    ap.add_argument('--reference', type=Path, required=True)
    ap.add_argument('--p2-state', type=Path, required=True)
    ap.add_argument('--no-goal-archive', type=Path)
    a = ap.parse_args()
    args = (read_json(a.ledger, a.ledger_sha256), read_json(a.reference, REF_DIGEST), read_json(a.p2_state, P2_DIGEST))
    result = route_entry_policy(*args, ledger_head=a.ledger_head, archive_path=a.no_goal_archive) if a.no_goal_archive else preflight(*args, ledger_head=a.ledger_head)
    print(json.dumps(result, allow_nan=False))

if __name__ == '__main__':
    main()
