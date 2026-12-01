"""Offline independent receipt recomputation plus original CDR content join.
Not a motion guard. Cross-receiver missing samples are explicit; no send
completeness inference. B physical QA remains a separate strict oracle.
"""
import argparse,base64,collections,gzip,hashlib,json,math,struct,tempfile
from pathlib import Path
from smartdish_e_arch_safety_shadow import evaluate
from smartdish_e_arch_registration_shadow import RegistrationWindow
from smartdish_e_arch_identity_channel import identity
from smartdish_e_arch_safety_live_review import candidate_faults
from smartdish_robot.product_physics import ROBOT
from smartdish_robot.product_gazebo_backend import DISH_NAMES
def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
class CDR:
    def __init__(self,b):
        need(len(b)>=4 and b[:2] in (b"\x00\x00",b"\x00\x01"),"ORIGIN_CDR_FORMAT")
        self.b=b;self.offset=4;self.endian="<" if b[1]==1 else ">"
    def read(self,fmt):
        size=struct.calcsize(fmt);self.offset+=(-(self.offset-4))%size
        need(self.offset+size<=len(self.b),"ORIGIN_CDR_BOUNDS")
        v=struct.unpack_from(self.endian+fmt,self.b,self.offset)[0];self.offset+=size;return v
    def stamp(self):
        s,n=self.read("i"),self.read("I");need(s>=0 and n<1_000_000_000,"ORIGIN_CDR_STAMP");return s*1_000_000_000+n
    def string(self):
        n=self.read("I");need(0<n<=65536 and self.offset+n<=len(self.b) and self.b[self.offset+n-1]==0,"ORIGIN_CDR_STRING")
        v=self.b[self.offset:self.offset+n-1].decode();self.offset+=n;return v
    def vector(self,fmt,n):return [self.read(fmt) for _ in range(n)]
def decode(topic,b):
    c=CDR(b)
    if topic=="/clock":return [("clock",c.stamp(),{})]
    if topic=="/odom":
        s=c.stamp();frame=c.string();child=c.string();p=c.vector("d",3);q=c.vector("d",4);c.vector("d",36);v=c.vector("d",3);w=c.vector("d",3);c.vector("d",36)
        need(frame=="odom" and child=="base_footprint","ORIGIN_ODOM_FRAME")
        return [("odom",s,dict(position=p,orientation=q,linear=v,angular=w))]
    if topic=="/scan":
        s=c.stamp();frame=c.string();meta=c.vector("f",7);n=c.read("I");need(10<n<=1000000,"ORIGIN_SCAN_SIZE")
        v=c.vector("f",n);m=c.read("I");need(m<=1000000,"ORIGIN_SCAN_INTENSITIES");c.vector("f",m)
        return [("scan",s,dict(frame_id=frame,samples=n,metadata=[meta[i] for i in (0,1,2,5,6)],finite_ranges=sum(math.isfinite(x) for x in v)))]
    name=topic.rsplit("/",1)[-1];count=c.read("I");need(count<=10000,"ORIGIN_TF_COUNT");out=[]
    for _ in range(count):
        s=c.stamp();parent=c.string();child=c.string();xyz=c.vector("d",3);q=c.vector("d",4)
        if child.split("::")[-1].split("/")[-1]==name and s>0:out.append((name,s,dict(frame_id=child,parent_frame_id=parent,xyz=xyz,q=q)))
    return out
def equal(a,b):
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    if type(a) in (float,int) and type(b) in (float,int):
        if type(a) is int and type(b) is int:return a==b
        return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12)
    return a==b
def audit(root,source,run):
    p=Path(root)/"session";a=p/"architecture_shadow";s=a/"safety"
    geom=js(p/"static/geometry.json");raw=js(a/"raw/receipt.json");writer=js(s/"writer_receipt.json")
    tables=collections.defaultdict(dict);counts=collections.Counter();conflicts=collections.Counter();h=hashlib.sha256();n=0
    topics={"/scan","/odom","/clock",*("/smartdish/product/gz_pose/"+name for name in (ROBOT,*DISH_NAMES))}
    with gzip.open(a/"raw/raw_dds.jsonl.gz","rb") as f:
        for b in f:
            h.update(b);n+=1;r=json.loads(b);need(r["seq"]==n,"ORIGIN_RAW_SEQ")
            if r["topic"] not in topics:continue
            cdr=base64.b64decode(r["cdr_base64"],validate=True);need(hashlib.sha256(cdr).hexdigest()==r["cdr_sha256"],"ORIGIN_CDR_SHA")
            for key,st,body in decode(r["topic"],cdr):
                counts[key]+=1
                if st in tables[key] and tables[key][st]!=body:conflicts[key]+=1
                tables[key][st]=body
    need(raw["source_sha"]==source and raw["run_id"]==run and raw["raw_sha256"]==h.hexdigest() and n==raw["written"]==raw["received"] and raw["dropped"]==0,"ORIGIN_RAW_RECEIPT")
    nav=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").open()]
    ids={x["goal_uuid"]:identity(x) for x in nav if x["kind"]=="accepted"}
    trackers={uid:RegistrationWindow(i) for uid,i in ids.items()}
    joins=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    faults=collections.Counter();mismatches=[];active=collections.Counter();h=hashlib.sha256();n=0;prepared={};handoffs={}
    inbox=js(s/"identity_events.json");accepted={x["event"]["goal_uuid"]:x for x in inbox["rows"] if x["event"]["kind"]=="accepted"}
    def compare(leg,key,st,body):
        origin=tables[key].get(st)
        status="missing_in_independent_receiver" if origin is None else "exact" if origin==body else "value_mismatch"
        joins[leg][key][status]+=1
    with gzip.open(s/"history.jsonl.gz","rb") as f:
        for b in f:
            h.update(b);n+=1;r=json.loads(b)
            need(r["health_seq"]==n and r["source_sha"]==source and r["run_id"]==run and r["motion_authorization"]=="NONE","ORIGIN_HISTORY_ID")
            ident=r["identity"]
            if ident is None:
                if r.get("preaccept_receipt") is not None:prepared[n]=r
                continue
            uid=ident["goal_uuid"];leg=ident["leg"];active[leg]+=1
            need(ids[uid]==ident,"ORIGIN_GOAL_ID")
            inp=r["inputs"];p=r["pose_tf"];now=r["steady_s"]
            need(p["now_steady_s"]==now and inp["robot"]==p["latest"].get(ROBOT) and inp["dishes"]=={name:p["latest"].get(name) for name in DISH_NAMES} and inp["previous_pose_stamps"]==p["previous_pose_stamps"] and inp["tf_exact"]==(p.get("current") or {}).get("tf_exact"),"ORIGIN_INPUT_BIND")
            predicted=evaluate(inp,geom,now)
            actual=r["verdict"]
            for key,check in predicted["checks"].items():
                if not equal(check,actual["checks"].get(key)):mismatches.append(dict(seq=n,key=key,predicted=check,actual=actual["checks"].get(key)))
            expected_health="FAIL" if inp["input_faults"] or p["fault_counts"] else "PASS"
            expected_contact="PASS" if all(v==1 for v in inp["graph"]["contact_publishers"].values()) else "MISSING"
            for key,status in (("ARCH_REQUIRED_SENSOR_INPUT_HEALTH",expected_health),("ARCH_SAFETY_IDENTITY","PASS"),("ARCH_CONTACT_GRAPH",expected_contact)):
                if actual["checks"][key]["status"]!=status:mismatches.append(dict(seq=n,key=key,predicted=status,actual=actual["checks"][key]["status"]))
            proof=r.get("registration_handoff")
            if uid not in handoffs:
                handoffs[uid]=proof
                if proof is not None:
                    event=accepted[uid]
                    need(proof["accepted"]==event["event"] and proof["received_ns"]==event["received_ns"],"ORIGIN_HANDOFF_ACCEPTED")
                    if proof["seeded"]:
                        origin=prepared[proof["seed_health_seq"]]
                        need(trackers[uid].seed_prepared(event["event"],origin["preaccept_receipt"],origin,event["received_ns"]),"ORIGIN_HANDOFF_SEED")
                    else:need(proof["seed_health_seq"] is None,"ORIGIN_HANDOFF_EMPTY")
            need(proof==handoffs[uid],"ORIGIN_HANDOFF_DRIFT")
            reg=trackers[uid].observe(ident,p,now)
            if not equal(reg,r["registration_candidate"]):mismatches.append(dict(seq=n,key="REGISTRATION_RECOMPUTE"))
            if candidate_faults(r)!=r["candidate_faults"]:mismatches.append(dict(seq=n,key="CANDIDATE_FAULTS_RECOMPUTE"))
            faults.update(r["candidate_faults"])
            for k in ("scan","odom","clock"):
                v=inp[k+"_observation"]
                if v is None:joins[leg][k]["unavailable"]+=1
                else:compare(leg,k,v["stamp_ns"],v["body"])
            for name in (ROBOT,*(DISH_NAMES if leg=="TO_RETURN" else ())):
                v=p["latest"].get(name)
                if v is None:joins[leg][name]["unavailable"]+=1
                else:compare(leg,name,v["sim_ns"],{k:v[k] for k in ("frame_id","parent_frame_id","xyz","q")})
    need(writer["logical_sha256"]==h.hexdigest() and writer["written"]==n,"ORIGIN_HISTORY_SHA")
    value_mismatch=sum(c["value_mismatch"] for group in joins.values() for c in group.values())
    missing=sum(c["missing_in_independent_receiver"] for group in joins.values() for c in group.values())
    need(not conflicts and not mismatches and value_mismatch==0 and bool(active),"ORIGIN_RECOMPUTATION_MISMATCH:"+str(mismatches[:1]))
    return dict(source_sha=source,run_id=run,scope="ORIGINAL_CDR_AND_DERIVED_RECOMPUTATION_NOT_LIVE_AUTHORIZATION",
        raw_counts=dict(counts),history_rows=n,active_samples=dict(active),joins={k:{j:dict(c) for j,c in v.items()} for k,v in joins.items()},
        recompute_mismatch=0,value_mismatch=0,missing_cross_receiver_samples=missing,actual_candidate_faults=dict(faults),
        result="RECOMPUTATION_AND_OBSERVED_CDR_VALUES_PASS",publication_completeness="NOT_PROVEN",
        safety_equivalence="NOT_PROVEN",motion_authorization="NONE")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,receipt=intake(a.tar,a.sidecar,d);r=audit(root,a.source_sha,a.run_id)|receipt
    a.out.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
