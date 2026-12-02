"""Native recorder product evidence adapter candidate; not live activation.
Only sealed, stopped native capture may be converted to existing raw QA schema."""
import json,os,re
from pathlib import Path
from smartdish_e_rtf80_manifest import compile_fixture
from smartdish_e_rtf80_spool import records,sha,materialize,need
def finalize(root,manifest,source,run,*,child_exit,forced,scope="OWNER_NATIVE_RAW_SPOOL_CANDIDATE"):
    need(scope in ("OWNER_NATIVE_RAW_SPOOL_CANDIDATE","RTF04_ISOLATED_PRODUCT_PROTOCOL","CI_OFF_NATIVE_RAW_SPOOL_CANDIDATE"),"NATIVE_SCOPE")
    root=Path(root)
    need(re.fullmatch("[0-9a-f]{40}",source) is not None and isinstance(run,str) and bool(run),"NATIVE_ID")
    need(type(child_exit) is int and child_exit==0 and forced is False,"NATIVE_CHILD_EXIT")
    expected={r["original"]:r["type"] for r in compile_fixture(manifest)}
    p=root/"raw.spool";r=json.loads((root/"native_receipt.json").read_text())
    need(r["scope"]==scope and r["source_sha"]==source and r["run_id"]==run and r["motion_authorization"]=="NONE","NATIVE_RECEIPT_ID")
    need(r["complete"] is True and r["writer_stopped"] is True and r["dropped"]==0 and type(r["written"]) is int and 0<r["written"]==r["received"] and type(r["queue_high_water"]) is int and 0<=r["queue_high_water"]<=4096,"NATIVE_INTEGRITY")
    need(sha(p)==r["spool_sha256"],"NATIVE_HASH")
    counts={}
    with p.open("rb") as f:
        for _,t,y,_,_ in records(f,r["written"]):
            need(expected.get(t)==y,"NATIVE_TOPIC_TYPE")
            counts[t]=counts.get(t,0)+1
    need(all(not row["required"] or counts.get(row["topic"],0)>0 for row in manifest),"NATIVE_REQUIRED_MISSING")
    dst=root/"raw_dds.jsonl.gz";receipt=root/"receipt.json"
    need(not receipt.exists() and not dst.exists(),"NATIVE_ALREADY_FINALIZED")
    v=materialize(p,dst,r["written"],r["spool_sha256"])
    result=dict(schema_version=1,scope="SHADOW_RAW_DDS_ONLY_NOT_SAFETY_OR_QA",source_sha=source,run_id=run,received=r["received"],dropped=0,written=r["written"],capacity=4096,queue_high_water=r["queue_high_water"],writer_stopped=True,writer_error=None,raw_sha256=v["raw_sha256"],raw_file=dst.name,raw_compression="gzip",recorder_integrity="COMPLETE",release_status="HOLD_INDEPENDENT_QA_REQUIRED",native_spool_sha256=r["spool_sha256"],native_counts=counts)
    tmp=root/"receipt.native.tmp"
    with tmp.open("x") as f:
        json.dump(result,f,indent=2,sort_keys=True);f.flush();os.fsync(f.fileno())
    os.link(tmp,receipt);tmp.unlink()
    return result
