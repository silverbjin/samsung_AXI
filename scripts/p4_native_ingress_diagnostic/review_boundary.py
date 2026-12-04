import collections, hashlib, json, pathlib, sys
def load(p): return json.loads(p.read_text())
def digest(rows): return hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()
root=pathlib.Path(sys.argv[1]);arm=root/"B_paced"
source=load(root/"source.json"); topics=load(root/"topics.json"); b=load(arm/"boundary.json")
native=[]
for line in (arm/"native.json.trace.tsv").read_text().splitlines():
 ix,seq,at,attempt,commit,h=line.split("\t")
 native.append(dict(topic=topics[int(ix)],seq=int(seq),at=int(at),attempt=int(attempt),commit=int(commit),sha256=h))
committed=[x for x in native if x["commit"]]; accepted=b["consumer"]; published=b["published"]
def by(rows):
 d=collections.defaultdict(list)
 for x in rows:d[x["topic"]].append(x["sha256"])
 return d
groups=[by(rows) for rows in (source,b["attempts"],published,native,committed,accepted)]
names=["expected","attempted","published","callback","committed","accepted"]
counts=dict(zip(names,map(len,(source,b["attempts"],published,native,committed,accepted))))
def subseq(a,b):
 i=0
 for x in a:
  if i<len(b) and x==b[i]:i+=1
 return i==len(b)
per={t:{**{n:len(g[t]) for n,g in zip(names,groups)}, "ordered_hashes":{n:digest(g[t]) for n,g in zip(names,groups)},"callback_subsequence_of_published":subseq(groups[2][t],groups[3][t]),"duplicate_published_hashes":len(groups[2][t])-len(set(groups[2][t]))} for t in topics}
nr=load(arm/"native.json")
assert len(source)==4096 and len(topics)==36 and nr["received"]==len(native) and nr["committed"]==len(committed)
assert [x["seq"] for x in native]==list(range(1,len(native)+1))
assert all(x["attempt"]>=x["at"] and (not x["commit"] or x["commit"]>=x["attempt"]) for x in native)
assert all(x["returned_ns"]>=x["attempt_ns"] for x in published)
assert all(x["accepted_ns"]>=x["native_ns"] for x in accepted)
equal=[all(groups[i][t]==groups[i+1][t] for t in topics) for i in range(5)]
first=next((names[i]+"_TO_"+names[i+1] for i,v in enumerate(equal) if not v),"NONE")
result=dict(counts=counts,per_topic=per,first_divergent_boundary=first,all_ordered_equal=all(equal),native=nr,errors=b["errors"],child_rc=b["child_rc"],state=load(arm/"state.json"),limits=["No RMW take-level trace; published-to-callback gap does not uniquely attribute DDS vs executor scheduling.","Identical CDR hashes cannot identify missing duplicate occurrence.","Instrumented timing not a performance qualification."],product_acceptance=False)
(root/"independent_review.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print(json.dumps({k:v for k,v in result.items() if k!="per_topic"},indent=2))
