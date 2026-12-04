"""Isolated I3 replay trace: distinguish observed deficit from inferred cause."""
from collections import Counter,defaultdict
import hashlib
def digest(raw):return hashlib.sha256(raw).digest()
class Trace:
    def __init__(self,rows):
        self.expected=defaultdict(list);self.sent=defaultdict(list);self.rx=defaultdict(list);self.schedule=[]
        for i,(t,b,at) in enumerate(rows):
            d=digest(b);self.expected[t].append((i,at,d));self.schedule.append((t,at,d))
    def publish(self,i,before,after):
        t,at,d=self.schedule[i];self.sent[t].append((i,at,before,after,d))
    def receive(self,t,d,at):self.rx[t].append((at,d))
    def summarize(self):
        out={}
        for t,e in self.expected.items():
            s=self.sent[t];a=self.rx[t];ec=Counter(x[2] for x in e);ac=Counter(x[1] for x in a)
            missing=ec-ac;extra=ac-ec
            unique=[(i,at,d.hex()) for i,at,d in e if missing[d] and ec[d]==1]
            ambiguous=sum(n for d,n in missing.items() if ec[d]>1)
            g=[s[i][2]-s[i-1][2] for i in range(1,len(s))]
            orig=[s[i][1]-s[i-1][1] for i in range(1,len(s))]
            out[t]=dict(expected=len(e),sent=len(s),received=len(a),missing=sum(missing.values()),extra=sum(extra.values()),
                        first_unique_missing=unique[:32],ambiguous_missing=ambiguous,
                        min_send_gap_ns=min(g,default=None),min_original_gap_ns=min(orig,default=None),
                        compressed_gap_count=sum(1 for x,y in zip(g,orig) if y>=1000000 and x<100000),
                        max_publish_duration_ns=max((x[3]-x[2] for x in s),default=0))
        return out
    def export(self,path):
        with path.open("x") as f:
            for t,rows in self.sent.items():
                for i,at,before,after,d in rows:f.write(f"S\t{t}\t{i}\t{at}\t{before}\t{after}\t{d.hex()}\n")
            for t,rows in self.rx.items():
                for at,d in rows:f.write(f"R\t{t}\t{at}\t{d.hex()}\n")
