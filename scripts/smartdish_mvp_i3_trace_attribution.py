"""Offline I3 attribution, no motion or transport qualification authority."""
import argparse, collections, hashlib, json
from pathlib import Path


def analyze(lines):
    sent = collections.defaultdict(list)
    rx = collections.defaultdict(collections.Counter)
    ordinals = set()
    for line in lines:
        fields = line.rstrip('\n').split('\t')
        kind, topic = fields[:2]
        if kind == 'S' and len(fields) == 7:
            i, orig, before, after = map(int, fields[2:6]); d = fields[6]
            if i in ordinals or after < before or min(i, orig, before) < 0:
                raise ValueError('invalid send identity/time')
            ordinals.add(i); sent[topic].append((i, orig, before, after, d))
        elif kind == 'R' and len(fields) == 4:
            if int(fields[2]) < 0: raise ValueError('invalid receive time')
            d = fields[3]; rx[topic][d] += 1
        else: raise ValueError('invalid trace row')
        if len(d) != 64 or any(c not in '0123456789abcdef' for c in d):
            raise ValueError('invalid payload digest')
    if sorted(ordinals) != list(range(len(ordinals))) or not sent or set(rx)-set(sent):
        raise ValueError('incomplete send identity or unknown receive topic')
    out = {}
    for t, rows in sent.items():
        rows.sort(); ec = collections.Counter(r[4] for r in rows)
        missing = ec-rx[t]; extra = rx[t]-ec
        groups = {k: {'unique_sent': 0, 'unique_missing': 0} for k in ('compressed', 'other', 'first')}
        ambiguous = sum(n for d,n in missing.items() if ec[d]>1)
        examples=[]
        for n, r in enumerate(rows):
            i, orig, before, after, d = r
            og=sg=None
            if n:
                og=orig-rows[n-1][1];sg=before-rows[n-1][2]
                if min(og,sg)<0: raise ValueError('nonmonotonic send')
            if ec[d]!=1: continue
            k='first' if not n else ('compressed' if og>=1000000 and sg<100000 else 'other')
            groups[k]['unique_sent']+=1
            if missing[d]:
                groups[k]['unique_missing']+=1
                if len(examples)<32: examples.append(dict(ordinal=i,original_ns=orig,publish_ns=before,original_gap_ns=og,publish_gap_ns=sg,category=k))
        out[t]=dict(sent=len(rows),received=sum(rx[t].values()),missing=sum(missing.values()),extra=sum(extra.values()),ambiguous_missing=ambiguous,unique_groups=groups,examples=examples)
    return dict(scope='ISOLATED_TRACE_ATTRIBUTION_ONLY',topics=out,causality='NOT_ESTABLISHED',motion_authorization='NONE',product_acceptance=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('trace',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args()
    with a.trace.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=a.sha256: raise ValueError('trace hash mismatch')
    with a.trace.open() as f: result=analyze(f)
    result['trace_sha256']=digest
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
