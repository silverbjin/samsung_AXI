"""Independent original request CDR identity audit, not a motion/release gate."""
import argparse,base64,gzip,hashlib,json,struct,tempfile
from pathlib import Path
from smartdish_e_arch_request_transport import evaluate_endpoints
def need(ok,code):
    if not ok:raise ValueError(code)
def js(p):return json.loads(p.read_text())
def decode_string(b):
    need(len(b)>=9 and b[:2] in (b"\x00\x01",b"\x00\x00"),"REQUEST_CDR_FORMAT")
    n=struct.unpack_from("<I" if b[1]==1 else ">I",b,4)[0]
    need(0<n<=1_000_000 and 8+n<=len(b) and b[7+n]==0,"REQUEST_CDR_STRING")
    need(len(b)-8-n<=3 and all(x==0 for x in b[8+n:]),"REQUEST_CDR_TRAILING")
    v=json.loads(b[8:7+n].decode());need(isinstance(v,dict),"REQUEST_JSON_OBJECT");return v
def one(a,code):
    need(len(a)==1,code);return a[0]
def audit(root,source,run,*,require_three=False,expected_missing=False):
    p=Path(root)/"session";a=p/"architecture_shadow";e=js(p/"evidence.json");raw=js(a/"raw/receipt.json")
    need(e["source_sha"]==source and str(e["run_id"])==run and raw["source_sha"]==source and raw["run_id"]==run,"REQUEST_SOURCE")
    ui=js(p/"ui_events.json");req=one([x for x in ui if x["event"]=="request"],"REQUEST_UI_COUNT")
    pre=one([x for x in ui if x["event"]=="request_transport_before_click"],"REQUEST_BEFORE_CLICK")
    pub=one([x for x in ui if x["event"]=="request_transport_at_publish"],"REQUEST_AT_PUBLISH")
    need(pre["steady_s"]<=pub["steady_s"]<=req["steady_s"],"REQUEST_UI_ORDER")
    for g in (pre["body"],pub["body"]):
        new=evaluate_endpoints(g["endpoints"],g["matched"],require_shadow=require_three)
        need(g["ready"] is True and new["ready"] is True,"REQUEST_REQUIRED_ENDPOINTS")
        if require_three:need(g.get("required_counts")==new["required_counts"] and g.get("required_nodes")==new["required_nodes"],"REQUEST_GATE_RECEIPT")
    original=req["body"];rid=original["request_id"]
    observed=one([x["body"] for x in map(json.loads,(p/"collection_dds.jsonl").open()) if x["topic"]=="request"],"REQUEST_A_COUNT")
    need(observed==original,"REQUEST_A_BODY")
    d=[x["body"] for x in map(json.loads,(p/"d_events.jsonl").open()) if x["topic"]=="/collection/nav_goal"]
    nav=[x for x in map(json.loads,(p/"raw_stop/nav_events.jsonl").open()) if x["kind"]=="accepted"]
    need(len(d)==len(nav)==3 and all(x["request_id"]==rid for x in [*d,*nav]),"REQUEST_D_A_NAV_JOIN")
    h=hashlib.sha256();n=0;seen=[]
    with gzip.open(a/"raw/raw_dds.jsonl.gz","rb") as f:
        for b in f:
            h.update(b);n+=1;x=json.loads(b);need(x["seq"]==n,"REQUEST_RAW_SEQ")
            if x["topic"]!="/collection/request":continue
            cdr=base64.b64decode(x["cdr_base64"],validate=True);need(hashlib.sha256(cdr).hexdigest()==x["cdr_sha256"],"REQUEST_CDR_SHA")
            seen.append(dict(body=decode_string(cdr),cdr_sha256=x["cdr_sha256"],receive_steady_ns=x["receive_steady_ns"]))
    need(h.hexdigest()==raw["raw_sha256"] and n==raw["written"]==raw["received"] and raw["dropped"]==0,"REQUEST_RAW_RECEIPT")
    if expected_missing:
        need(not seen and not require_three,"REQUEST_EXPECTED_MISSING_NOT_REPRODUCED")
        result="HISTORICAL_REQUEST_MISSING_REPRODUCED_NOT_PASS"
    else:
        v=one(seen,"REQUEST_RAW_COUNT")
        need(v["body"]==original and v["receive_steady_ns"]>=round(req["steady_s"]*1e9),"REQUEST_RAW_BODY_OR_TIME")
        result="ORIGINAL_REQUEST_IDENTITY_PASS"
    return dict(source_sha=source,run_id=run,request_id=rid,scope="EXACT_UI_A_D_AND_RAW_REQUEST_NOT_DELIVERY_COMPLETENESS",result=result,
        require_three=require_three,gate_at_publish=pub["body"],raw_count=len(seen),raw_requests=seen,
        motion_authorization="NONE",release_status="NOT_A_RELEASE_GATE")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True)
    p.add_argument("--require-three",action="store_true");p.add_argument("--expected-missing",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,receipt=intake(a.tar,a.sidecar,d);r=audit(root,a.source_sha,a.run_id,require_three=a.require_three,expected_missing=a.expected_missing)|receipt
    a.out.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
