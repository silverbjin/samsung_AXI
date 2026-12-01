#!/usr/bin/env python3
"""Read-only replay of an original G06 ZIP; never an acceptance decision."""
import argparse
import base64
import collections
import gzip
import hashlib
import json
import shutil
import statistics
import struct
import tarfile
import tempfile
import zipfile
from pathlib import Path


def require(ok, code):
    if not ok:
        raise ValueError(code)


def digest(f):
    return hashlib.file_digest(f, 'sha256').hexdigest()


def decode_clock(row):
    b = base64.b64decode(row['cdr_base64'], validate=True)
    require(len(b) == 12 and b[:2] in (b'\x00\x00', b'\x00\x01'), 'CLOCK_CDR')
    sec, ns = struct.unpack_from('<iI' if b[1] else '>iI', b, 4)
    require(ns < 10**9, 'CLOCK_NSEC')
    return sec * 10**9 + ns


def decode_contact_header(payload):
    # ros_gz_interfaces/msg/Contacts begins with std_msgs/Header (sec, nanosec).
    require(len(payload) >= 12 and payload[:2] in (b'\x00\x00', b'\x00\x01'), 'CONTACT_CDR')
    sec, ns = struct.unpack_from('<iI' if payload[1] else '>iI', payload, 4)
    require(ns < 10**9, 'CONTACT_NSEC')
    return sec * 10**9 + ns


def observed_contact_rate(points):
    stamps = [p[0] for p in points]
    gaps = [b-a for a,b in zip(stamps, stamps[1:])]
    positive = [x for x in gaps if x>0]
    sim = (stamps[-1]-stamps[0])/1e9 if len(points)>1 else 0
    wall = (points[-1][1]-points[0][1])/1e9 if len(points)>1 else 0
    return dict(count=len(points),unique_stamps=len(set(stamps)),duplicate_adjacent=sum(x==0 for x in gaps),reversed=sum(x<0 for x in gaps),median_positive_stamp_gap_ns=statistics.median(positive) if positive else None,observed_sim_hz=(len(points)-1)/sim if sim>0 and all(x>=0 for x in gaps) else None,observed_wall_hz=(len(points)-1)/wall if wall>0 else None,scope='RECEIVED_HEADERS_NOT_PUBLISHER_RATE')


def replay(source):
    with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(source) as z:
        require(len(z.namelist()) == len(set(z.namelist())), 'ZIP_DUPLICATE')
        m = json.loads(z.read('DIAGNOSTIC_MANIFEST.json'))
        require(m['scope'] == 'DIAGNOSTIC_BUNDLE_NOT_ACCEPTANCE', 'ZIP_SCOPE')
        for name, meta in m['files'].items():
            with z.open(name) as f:
                require(z.getinfo(name).file_size == meta['bytes'] and digest(f) == meta['sha256'], 'ZIP_HASH:' + name)
        n = 'owner/a04-live.tar.gz'
        require(z.read(n+'.sha256').decode().split()[0] == m['files'][n]['sha256'], 'TAR_SIDECAR')
        local = Path(work)/'source.tar.gz'
        with z.open(n) as f, local.open('xb') as out:
            shutil.copyfileobj(f, out)
        with tarfile.open(local, 'r:gz') as t:
            members = {x.name:x for x in t if x.isfile()}
            prefix = 'a04_live/session/'
            arch = prefix+'architecture_shadow/'
            def read(name):
                return t.extractfile(members[name]).read()
            def js(name):
                return json.loads(read(name))
            e = js(prefix+'evidence.json')
            receipt = js(arch+'raw/receipt.json')
            for a in (e, receipt):
                require(a['source_sha']==m['source_sha'] and a['run_id']==m['run_id'], 'IDENTITY')
            require(receipt['raw_file']=='raw_dds.jsonl.gz', 'RAW_FORMAT')
            events = [json.loads(x) for x in read(prefix+'raw_stop/nav_events.jsonl').splitlines()]
            by_goal = {}
            for ev in events:
                require(ev['source_sha']==m['source_sha'] and ev['run_id']==m['run_id'], 'EVENT_IDENTITY')
                g = by_goal.setdefault(ev['goal_uuid'], {'leg':ev['leg']})
                require(g['leg']==ev['leg'] and ev['kind'] not in g, 'EVENT_ORDER')
                g[ev['kind']] = ev['steady_ns']
                if ev['kind']=='terminal': g['terminal_status']=ev['terminal_status']
            spans = {}
            for g in by_goal.values():
                if all(k in g for k in ('accepted','terminal','stop_verified')):
                    require(g['accepted']<g['terminal']<g['stop_verified'], 'EVENT_ORDER')
                    require(g['leg'] not in spans, 'REPEATED_LEG')
                    spans[g['leg']] = g
            ordered = sorted(spans.values(), key=lambda g:g['accepted'])
            require(all(a['stop_verified']<=b['accepted'] for a,b in zip(ordered,ordered[1:])), 'LEG_OVERLAP')
            groups = collections.defaultdict(list)
            contacts = collections.defaultdict(list)
            counts = collections.Counter(); sizes = collections.Counter(); h = hashlib.sha256(); prev = None; seq=0; regressions=0
            with t.extractfile(members[arch+'raw/'+receipt['raw_file']]) as f, gzip.GzipFile(fileobj=f) as raw:
                for line in raw:
                    h.update(line); row=json.loads(line);seq+=1
                    require(row['seq']==seq, 'RAW_SEQUENCE')
                    payload=base64.b64decode(row['cdr_base64'],validate=True)
                    require(hashlib.sha256(payload).hexdigest()==row['cdr_sha256'], 'CDR_HASH')
                    topic=row['topic']; counts[topic]+=1;sizes[topic]+=len(line)
                    if row['ros_type']=='ros_gz_interfaces/msg/Contacts':
                        contacts[topic].append((decode_contact_header(payload),row['receive_steady_ns']))
                    if topic!='/clock':continue
                    pt=(row['receive_steady_ns'],decode_clock(row))
                    if prev is not None:
                        require(pt[0]>=prev[0], 'STEADY_REVERSED')
                        regressions+=int(pt[1]<prev[1])
                    prev=pt;groups['ALL'].append(pt)
                    for leg,g in spans.items():
                        if g['accepted']<=pt[0]<=g['stop_verified']: groups[leg].append(pt)
                    if ordered and pt[0]<ordered[0]['accepted']:groups['PRE_FIRST_GOAL'].append(pt)
                    for a,b in zip(ordered,ordered[1:]):
                        if a['stop_verified']<pt[0]<b['accepted']:groups[a['leg']+'_TO_'+b['leg']+'_INTERVAL'].append(pt)
            require(h.hexdigest()==receipt['raw_sha256'] and seq==receipt['received']==receipt['written'] and receipt['dropped']==0 and receipt['recorder_integrity']=='COMPLETE','RAW_RECEIPT')
            def metric(v):
                if len(v)<2 or v[-1][0]<=v[0][0] or any(b[1]<a[1] for a,b in zip(v,v[1:])):return {'status':'UNKNOWN','count':len(v)}
                wall=(v[-1][0]-v[0][0])/1e9;sim=(v[-1][1]-v[0][1])/1e9
                return {'status':'MEASURED','count':len(v),'wall_s':wall,'sim_s':sim,'effective_rtf':sim/wall}
            resources=[json.loads(x) for x in read(arch+'resource_samples.jsonl').splitlines()]
            rr=js(arch+'resource_receipt.json')
            require(rr['source_sha']==m['source_sha'] and rr['run_id']==m['run_id'] and rr['samples']==len(resources) and rr['stopped'] and rr['error'] is None,'RESOURCE_RECEIPT')
            children=js(arch+'processes.json')['children']
            cpu={}
            for name,child in children.items():
                p=child['pid']; values=[]
                for row in resources:
                    require(row['source_sha']==m['source_sha'] and row['run_id']==m['run_id'], 'RESOURCE_IDENTITY')
                    for q in row['processes']:
                        if q['pid']==p:values.append((row['steady_ns'],q['start_ticks'],q['user_ticks']+q['system_ticks'],row['clock_ticks_per_s']))
                if len(values)>1:
                    a,b=values[0],values[-1];require(a[1]==b[1] and a[3]==b[3] and b[0]>a[0] and b[2]>=a[2],'CPU_COUNTER')
                    cpu[name]=100*(b[2]-a[2])/a[3]/((b[0]-a[0])/1e9)
            def psi(key):
                vals=[]
                for row in resources:
                    v=row[key]
                    if v['available']:
                        vals.append(float(next(x.split('=')[1] for x in v['text'].splitlines()[0].split() if x.startswith('avg10='))))
                return statistics.median(vals) if vals else None
            elapsed_ms = sorted((row['end_ns']-row['steady_ns'])/1e6 for row in resources)
            require(elapsed_ms and elapsed_ms[0]>=0,'RESOURCE_TIME')
            return dict(contact_observed_rates={k:observed_contact_rate(v) for k,v in contacts.items()},resource_probe_elapsed_ms=dict(median=statistics.median(elapsed_ms),p95_floor=elapsed_ms[int(.95*(len(elapsed_ms)-1))],max=max(elapsed_ms),scope='WALL_DURATION_NOT_CPU_TIME'),scope='PERF_DIAGNOSTIC_ONLY',source_sha=m['source_sha'],run_id=m['run_id'],mode=m['mode'],exit_code=m['exit_code'],host=read('a04_live/host.txt').decode().strip(),raw_rows=seq,clock_regressions=regressions,clock_windows={k:metric(v) for k,v in groups.items()},goal_windows=spans,topic_counts=dict(counts),topic_logical_bytes=dict(sizes),cpu_process_percent=cpu,cpu_psi_median=psi('cpu_pressure'),io_psi_median=psi('io_pressure'),resource_samples=len(resources),config_hashes={k:v for k,v in e.items() if k.endswith('_sha256')},native_rtf=None,gpu_utilization=None,producer_contact_rate=None,queue_high_water=None,thread_cpu=None,acceptance=False,performance_gate='HOLD_UNMATCHED_BASELINE')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    result=replay(a.source)
    with a.output.open('x') as f:json.dump(result,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')
