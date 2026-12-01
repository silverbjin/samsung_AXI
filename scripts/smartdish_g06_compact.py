#!/usr/bin/env python3
"""Derive an upload-only RTF diagnostic ZIP; never change/delete original evidence."""
import argparse, base64, collections, gzip, hashlib, json, os, struct, tarfile, zipfile
from pathlib import Path

KEEP = set('first-fault.json evidence.json ui_result.json moving_progress.json renderer.log resource_samples.jsonl resource_receipt.json processes.json health_receipt.json pose_diagnostics_summary.json receipt.json ready.json manifest.json SHA256SUMS source_sha.txt supervisor.json startup_phases.jsonl startup_phase.json launch.log launch_child_review.json launch_writer_shutdown.json executor_timing_tail.json world.sdf transfer_robot.sdf live_bridge.yaml live_nav2.yaml live_nav2.s7.yaml contact_sources.json owner_common_input_manifest.json installed_origin.json host.txt runner_receipt.txt ecm_binary.sha256 nav_events.jsonl odom_manifest.json transfer_journal.json a_runtime_events.jsonl'.split())
MAX_MEMBER = 2_000_000

def digest(f):
    return hashlib.file_digest(f, 'sha256').hexdigest()

def compact(src, dst):
    src, dst = Path(src), Path(dst)
    if src.resolve() == dst.resolve() or dst.exists():
        raise ValueError('output must be a new file')
    tmp = dst.with_name(dst.name + '.tmp')
    if tmp.exists(): raise ValueError('temporary output exists')
    kept, omitted, topics, bins = {}, [], collections.defaultdict(lambda: [0,0]), {}
    last_clock = None; regressions = 0
    def add(z, n, b):
        if n in kept: raise ValueError('duplicate member: '+n)
        z.writestr(n,b); kept[n]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    try:
        with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as zout:
            original = json.loads(zin.read('DIAGNOSTIC_MANIFEST.json'))
            if original.get('scope') != 'DIAGNOSTIC_BUNDLE_NOT_ACCEPTANCE': raise ValueError('wrong source scope')
            for n, meta in original['files'].items():
                with zin.open(n) as f:
                    if digest(f)!=meta['sha256']: raise ValueError('source hash mismatch: '+n)
            add(zout,'ORIGINAL_DIAGNOSTIC_MANIFEST.json',zin.read('DIAGNOSTIC_MANIFEST.json'))
            for n in ('console.log','bootstrap/bootstrap.tar.gz','bootstrap/bootstrap.tar.gz.sha256','owner/a04-live.tar.gz.sha256','owner/qa.tar.gz.sha256','owner/qa_console.log'):
                if n in original['files'] and original['files'][n]['bytes']<=MAX_MEMBER: add(zout,n,zin.read(n))
            n='owner/a04-live.tar.gz'
            if n in original['files']:
                with zin.open(n) as archive, tarfile.open(fileobj=archive,mode='r|gz') as tar:
                    for m in tar:
                        if not m.isfile(): continue
                        name=Path(m.name).name
                        if m.name.endswith('/raw/raw_dds.jsonl.gz'):
                            with gzip.GzipFile(fileobj=tar.extractfile(m)) as f:
                                for line in f:
                                    a=json.loads(line); topic=a['topic']; topics[topic][0]+=1;topics[topic][1]+=len(line)
                                    if topic != '/clock': continue
                                    b=base64.b64decode(a['cdr_base64'],validate=True)
                                    if b[:2] not in (b'\x00\x00',b'\x00\x01') or len(b)!=12: raise ValueError('unsupported Clock CDR')
                                    sec, ns=struct.unpack_from('<iI' if b[1]==1 else '>iI',b,4)
                                    sim=sec*1_000_000_000+ns; steady=a['receive_steady_ns']; bucket=steady//1_000_000_000
                                    if last_clock is not None and sim<last_clock: regressions+=1
                                    last_clock=sim
                                    v=bins.setdefault(bucket,{'first_steady_ns':steady,'first_sim_ns':sim,'count':0})
                                    v.update(last_steady_ns=steady,last_sim_ns=sim,count=v['count']+1)
                            omitted.append({'member':m.name,'bytes':m.size,'reason':'DERIVED_TOPIC_CLOCK_SUMMARY_ONLY'})
                        elif name in KEEP and m.size<=MAX_MEMBER:
                            add(zout,'owner_selected/'+m.name,tar.extractfile(m).read())
                        else: omitted.append({'member':m.name,'bytes':m.size,'reason':'FULL_EVIDENCE_RETAIN_LOCALLY'})
            add(zout,'derived/dds_clock_summary.json',json.dumps({'scope':'DIAGNOSTIC_ONLY','clock_regressions':regressions,'topics':{k:{'count':v[0],'jsonl_bytes':v[1]} for k,v in topics.items()},'clock_bins_1s':[bins[k] for k in sorted(bins)]},indent=2).encode())
            outer_omitted=[n for n in original['files'] if n not in kept]
            with src.open('rb') as f: source_hash=digest(f)
            manifest={'schema':1,'scope':'COMPACT_DIAGNOSTIC_NOT_ACCEPTANCE','source_sha':original['source_sha'],'run_id':original['run_id'],'original_zip_sha256':source_hash,'original_zip_bytes':src.stat().st_size,'original_missing':original.get('missing',[]),'outer_omitted':outer_omitted,'omitted_members':omitted,'included':kept,'original_retention':'REQUIRED_LOCAL_FULL_EVIDENCE','acceptance':False}
            zout.writestr('COMPACT_MANIFEST.json',json.dumps(manifest,indent=2))
        with zipfile.ZipFile(tmp) as z:
            if z.testzip(): raise ValueError('output CRC failure')
            for n,meta in kept.items():
                with z.open(n) as f:
                    if digest(f)!=meta['sha256']: raise ValueError('output hash mismatch: '+n)
        os.replace(tmp,dst)
    finally:
        if tmp.exists(): tmp.unlink()
    print(f'{src.stat().st_size} -> {dst.stat().st_size} bytes; original preserved: {src}')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();compact(a.source,a.output)
