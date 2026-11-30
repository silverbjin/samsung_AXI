"""Offline audit of a contact-first dish injection RED; never upgrades dish or nominal verdict."""
import argparse, base64, csv, gzip, hashlib, json, math, tempfile
from pathlib import Path

REASON = 'CONTACT_UNEXPECTED'
CANDIDATE = 'CONTACT_OBSERVATION'
DISH = 'smartdish_product_dish_02::body::envelope'
MAST = 'waffle_pi::smartdish_product_tray::mast_collision'
KEYS = ('source_sha', 'run_id', 'request_id', 'leg', 'goal_uuid')

def need(value, code):
    if not value:
        raise ValueError(code)

def read(p):
    return json.loads(p.read_text())

def rows(p):
    with p.open() as f:
        return [json.loads(x) for x in f]

def ident(x):
    return {k: x[k] for k in KEYS}

def load_ids_match(wire, physical):
    return (isinstance(physical, list) and len(physical) == 3
            and all(type(x) is int and x > 0 for x in physical)
            and len(set(physical)) == 3 and wire == [str(x) for x in physical])

def audit(root, source, run):
    root = Path(root); p = root/'session'; a = p/'architecture_shadow'; s = a/'safety'
    e, f, i, m = [read(p/x) for x in ('evidence.json','first-fault.json','dish_negative.json','moving_progress.json')]
    t = f['steady_ns']; start = i['requested_ns']; target = i['identity']
    need(e['source_sha'] == source and str(e['run_id']) == run and e['verdict'] == 'FAIL' and f['reason'] == REASON and e['first_error'] == "RuntimeError('CONTACT_UNEXPECTED')", 'CONTACT_FIRST_FAULT')
    need(ident(f['context']) == target and target['source_sha'] == source and target['run_id'] == run and target['leg'] == 'TO_RETURN', 'CONTACT_FAULT_ID')
    need(i['scope'] == 'ACTUAL_CI_GAZEBO_DISH_POSE_PERTURBATION' and i['original_pose']['name'] == DISH.split('::')[0] and i['displacement_m'] > .35 and i['old_guard']['graph_ok'] is True and i['old_guard']['existing_motion_gate_and_witness_returned'] is True and i['response']['exit'] == 0 and 'data: true' in i['response']['stdout'].splitlines() and start <= i['response']['received_ns'] <= t, 'CONTACT_INJECTION')
    nav = rows(p/'raw_stop/nav_events.jsonl'); sent = read(a/'identity_sent.json'); inbox = read(s/'identity_events.json')
    need(len(nav) == len(sent) == len(inbox['rows']) == inbox['event_count'] == 6 and inbox['active'] is None and inbox['first_fault'] is None, 'CONTACT_ID_CHAIN')
    for n, v, q in zip(nav, sent, inbox['rows']):
        need({k:x for k,x in n.items() if k != 'profile'} == {k:x for k,x in v.items() if k != 'loaded_ids'} and q['event'] == v and q['status'] == 'ACK', 'CONTACT_ID_ORIGIN')
    for offset, leg, status in ((0,'TO_TABLE','SUCCEEDED'),(3,'TO_RETURN','CANCELED')):
        z = nav[offset:offset+3]
        need([x['kind'] for x in z] == ['accepted','terminal','stop_verified'] and all(x['leg'] == leg and ident(x) == ident(z[0]) and x['source_sha'] == source and x['run_id'] == run for x in z) and z[1]['terminal_status'] == z[2]['terminal_status'] == status and z[0]['steady_ns'] < z[1]['steady_ns'] < z[2]['steady_ns'], 'CONTACT_LIFECYCLE')
    ac, tr, st = nav[3:]; terminal = tr['steady_ns']; stop = st['steady_ns']
    need(ident(ac) == target and sent[3]['loaded_ids'] == i['loaded_ids'] and ac['steady_ns'] < start <= t < terminal < stop, 'CONTACT_CAUSALITY')
    need(e['navigate_to_pose_goals_sent'] == 2 and e['velocity_commands_published'] == 0 and m['cancel_drained'] and m['nav_quiescent'] and m['d_failure_terminal'] == ['ABORTED', REASON], 'CONTACT_CLOSURE')
    dds = rows(p/'collection_dds.jsonl'); loads = [x for x in dds if x['topic'] == 'dish_transfer_result']
    need(len(loads) == 1 and loads[0]['body']['operation'] == 'LOAD' and loads[0]['body']['status'] == 'ACK' and load_ids_match(loads[0]['body']['entity_ids'], i['loaded_ids']), 'CONTACT_LOAD_ID')
    for topic in ('nav_cancel_request','nav_cancel_result'):
        q = [x for x in dds if x['topic'] == topic]
        need(len(q) == 1 and all(q[0]['body'][k] == target[k] for k in ('request_id','leg','goal_uuid')), 'CONTACT_CANCEL_ID')
        b = q[0]['body']
        if topic.endswith('request'): need(b['reason'] == REASON and t <= q[0]['steady_ns'] <= terminal, 'CONTACT_CANCEL_REASON')
        else: need(b['status'] == 'ACK' and b['terminal_status'] == 'CANCELED' and b['stop_verified'] is True and q[0]['steady_ns'] >= stop, 'CONTACT_CANCEL_ACK')
    need(not any(x['steady_ns'] > t and x['topic'] in ('nav_goal','dish_transfer_request','capture_request','ai_check_request') for x in dds), 'CONTACT_POST_FAULT_SIDE_EFFECT')
    od = [x for x in rows(p/'raw_stop/odom_full.jsonl') if not x['duplicate']]
    need(all(x['source_sha'] == source and x['run_id'] == run for x in od), 'CONTACT_ODOM_ID')
    before = [x for x in od if x['steady_ns'] <= ac['steady_ns']]; moving = [x for x in od if ac['steady_ns'] <= x['steady_ns'] <= start]
    need(before and len(moving) >= 3 and max(math.dist(x['position'][:2],before[-1]['position'][:2]) for x in moving) > .25 and any(math.hypot(*x['linear']) > .01 for x in moving), 'CONTACT_MOVEMENT')
    tail = []; prev = None
    for x in od:
        if not terminal <= x['steady_ns'] <= stop: continue
        if prev is not None:
            need(x['steady_ns'] > prev['steady_ns'] and x['sim_ns'] > prev['sim_ns'], 'CONTACT_ODOM_ORDER')
            if x['steady_ns'] - prev['steady_ns'] > 300_000_000: tail = []
        prev = x
        if math.hypot(*x['linear']) <= .01 and math.hypot(*x['angular']) <= .02: tail.append(x)
        else: tail = []
    need(len(tail) >= 2 and tail[-1]['steady_ns'] - tail[0]['steady_ns'] >= 1_000_000_000 and 0 <= stop-tail[-1]['steady_ns'] <= 300_000_000, 'CONTACT_STOP_DWELL')
    contacts = [x for x in rows(p/'contacts.jsonl') if x['category'] in ('UNEXPECTED','UNIDENTIFIED')]
    need(contacts and all(x['category'] == 'UNEXPECTED' and x['phase'] == 'e-product_TO_RETURN' and {x['collision1'],x['collision2']} == {DISH,MAST} for x in contacts), 'CONTACT_OLD_PAIR')
    first = contacts[0]; sim = first['sim_ns']; pair = {str(first['collision1_id']),str(first['collision2_id'])}
    need(i['original_pose']['sim_ns'] < sim <= f['context']['clock_ns'], 'CONTACT_SIM_CAUSALITY')
    with (p/'ecm_pairs.tsv').open() as file:
        need(any({x['id1'],x['id2']} == pair and {x['name1'],x['name2']} == {DISH,MAST} for x in csv.DictReader(file,delimiter='\t')), 'CONTACT_ECM_PAIR')
    with (p/'ecm_ticks.tsv').open() as file:
        need(any(int(x['sim_ns']) == sim and any(set(v.split(':')) == pair for v in x['pairs'].split(';')) and int(x['smartdish_product_dish_02_id']) == i['loaded_ids'][2] for x in csv.DictReader(file,delimiter='\t')), 'CONTACT_ECM_TICK')
    w = read(s/'writer_receipt.json'); rr = read(a/'raw/receipt.json'); proc = read(a/'processes.json')
    need(w['complete'] and w['dropped'] == 0 and rr['dropped'] == 0 and rr['recorder_integrity'] == 'COMPLETE' and not proc['errors'] and all(x['exit'] == 0 and not x['forced'] and x['early_exit'] is None for x in proc['children'].values()), 'CONTACT_WRITERS')
    h = hashlib.sha256(); n = 0; match = []
    with gzip.open(a/'raw/raw_dds.jsonl.gz','rb') as file:
        for b in file:
            h.update(b); n += 1
            x = json.loads(b)
            if x['topic'] != first['topic'] or not start <= x['receive_steady_ns'] <= t: continue
            cdr = base64.b64decode(x['cdr_base64'],validate=True)
            need(hashlib.sha256(cdr).hexdigest() == x['cdr_sha256'], 'CONTACT_CDR_SHA')
            if DISH.encode() in cdr and MAST.encode() in cdr: match.append(x['seq'])
    need(n == rr['written'] == rr['received'] and h.hexdigest() == rr['raw_sha256'] and match, 'CONTACT_RAW_ORIGIN')
    h = hashlib.sha256(); n = 0; detection = None; dish_after = None
    with gzip.open(s/'history.jsonl.gz','rb') as file:
        for b in file:
            h.update(b); n += 1; x = json.loads(b); now = round(x['steady_s']*1e9)
            need(x['source_sha'] == source and x['run_id'] == run and x['health_seq'] == n, 'CONTACT_HISTORY_ID')
            if x['identity'] != target: continue
            c = x['inputs']['contact']; v = x['verdict']['checks'][CANDIDATE]
            if detection is None and start <= now <= terminal and c['fault'] == REASON:
                need(c['seen'] is True and c['categories']['UNEXPECTED'] > 0 and c['counts'][first['topic']] > 0 and v['status'] == 'FAIL' and CANDIDATE in x['candidate_faults'], 'CONTACT_SHADOW_PREDICATE')
                detection = dict(seq=n,steady_ns=now)
            d = x['verdict']['checks'].get('DISH_RELATIVE_POSE_'+DISH.split('::')[0],{})
            if dish_after is None and now >= start and d.get('status') == 'FAIL': dish_after = dict(seq=n,steady_ns=now,metric=d['metric'])
    need(n == w['written'] and h.hexdigest() == w['logical_sha256'] and detection is not None and dish_after is not None and dish_after['steady_ns'] > terminal, 'CONTACT_SHADOW_HISTORY')
    need(e['lifecycle_shutdown'] == {'a04_clearance_lifecycle':'ACK','lifecycle_manager_localization':'ACK','lifecycle_manager_navigation':'ACK'} and e['launch_writer_shutdown']['all_writers_exited'] and read(root/'archive_cleanup.json')['clean'], 'CONTACT_CLEANUP')
    return dict(result='ACTUAL_CONTACT_FIRST_OLD_CANCEL_AND_SHADOW_DETECTION_PASS',source_sha=source,run_id=run,scope='CONTACT_NEGATIVE_ONLY_SHADOW_NOT_AUTHORITY',original_dish_gate='FAIL',nominal_mission='FAIL_EXPECTED',release_status='HOLD',goal_uuid=target['goal_uuid'],first_contact_sim_ns=sim,contact_rows=len(contacts),first_raw_cdr_seq=match[0],shadow_contact=detection,postterminal_dish_observation=dish_after,raw_stop=dict(dwell_s=(tail[-1]['steady_ns']-tail[0]['steady_ns'])/1e9,samples=len(tail)),fault_to_terminal_ms=(terminal-t)/1e6,raw_rows=rr['written'],history_rows=w['written'])

def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ('tar','sidecar','out'): p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--source-sha',required=True);p.add_argument('--run-id',required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root, meta = intake(a.tar,a.sidecar,d); result = audit(root,a.source_sha,a.run_id)|meta
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print(json.dumps(result))
if __name__ == '__main__': main()
