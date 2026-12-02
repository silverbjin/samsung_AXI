#!/usr/bin/env python3
"""PERF07 lossless provenance audit and upload-only diagnostic selection.
Never extract untrusted paths or publish an acceptance verdict.
"""
import argparse,base64,collections,gzip,hashlib,io,json,os,re,shutil,struct,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
SCOPE="COMPACT_DIAGNOSTIC_NOT_ACCEPTANCE"
MAX_MEMBER=400_000_000
MAX_TOTAL=1_000_000_000
MAX_SELECTED=2_000_000
MAX_RAW=2_000_000_000
OUTER={"console.log","bootstrap/bootstrap.tar.gz","bootstrap/bootstrap.tar.gz.sha256","owner/a04-live.tar.gz","owner/a04-live.tar.gz.sha256","owner/qa.tar.gz","owner/qa.tar.gz.sha256","owner/qa_console.log"}
KEEP=set("first-fault.json evidence.json ui_result.json moving_progress.json renderer.log resource_samples.jsonl resource_receipt.json processes.json health_receipt.json pose_diagnostics_summary.json receipt.json ready.json manifest.json source_sha.txt supervisor.json startup_phases.jsonl startup_phase.json launch_child_review.json launch_writer_shutdown.json executor_timing_tail.json contact_sources.json owner_common_input_manifest.json installed_origin.json host.txt runner_receipt.txt scan_ingress_receipt.json startup_admitted.json pose_window_receipt.json archive_cleanup.json perf_native_receipt.json rtf80_review.json".split())
def need(ok,why):
    if not ok:raise ValueError(why)
def safe(n):
    return isinstance(n,str) and bool(n) and not n.startswith("/") and "\\" not in n and all(x not in ("",".","..") for x in n.rstrip("/").split("/")) and "\x00" not in n
def digest(f):return hashlib.file_digest(f,"sha256").hexdigest()
def sha(p):
    with Path(p).open("rb") as f:return digest(f)
def jsonbytes(d):return (json.dumps(d,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
def ident(pin,run,mode,rc):
    need(isinstance(pin,str) and re.fullmatch("[0-9a-f]{40}",pin),"COMPACT_PIN")
    need(isinstance(run,str) and re.fullmatch("[A-Za-z0-9_.-]{1,128}",run),"COMPACT_RUN")
    need(mode in ("off-test","integration-test","run","CI_OFF","CI_ON"),"COMPACT_MODE")
    need(type(rc) is int and 0<=rc<=255,"COMPACT_EXIT")
def zipset(z):
    names=z.namelist()
    need(len(names)==len(set(names)) and 0<len(names)<32 and all(safe(n) for n in names),"COMPACT_ZIP_SET")
    need(all(not i.is_dir() and i.file_size<=MAX_MEMBER and (i.external_attr>>16)&0o170000 not in (0o120000,) for i in z.infolist()),"COMPACT_ZIP_MEMBER")
    need(sum(i.file_size for i in z.infolist())<=MAX_TOTAL,"COMPACT_ZIP_LIMIT")
    need(z.testzip() is None,"COMPACT_ZIP_CRC")
    return set(names)
def stream_clock(path):
    topics=collections.defaultdict(lambda:[0,0]);bins={};previous=None;regressions=0;logical=hashlib.sha256();size=0
    with gzip.open(path,"rb") as f:
        for line in f:
            size+=len(line);need(size<=MAX_RAW and len(line)<=8_000_000,"COMPACT_RAW_LIMIT")
            logical.update(line);a=json.loads(line);topic=a["topic"]
            need(isinstance(topic,str) and topic.startswith("/") and len(topic)<512,"COMPACT_RAW_TOPIC")
            topics[topic][0]+=1;topics[topic][1]+=len(line)
            if topic!="/clock":continue
            b=base64.b64decode(a["cdr_base64"],validate=True)
            need(b[:2] in (b"\x00\x00",b"\x00\x01") and len(b)==12,"COMPACT_CLOCK_CDR")
            sec,ns=struct.unpack_from("<iI" if b[1]==1 else ">iI",b,4);steady=a["receive_steady_ns"]
            need(0<=ns<10**9 and type(steady) is int and steady>=0,"COMPACT_CLOCK_VALUE")
            sim=sec*10**9+ns;k=steady//10**9
            if previous is not None and sim<previous:regressions+=1
            previous=sim;v=bins.setdefault(k,dict(first_steady_ns=steady,first_sim_ns=sim,count=0))
            v.update(last_steady_ns=steady,last_sim_ns=sim,count=v["count"]+1)
    return dict(scope="DIAGNOSTIC_ONLY",raw_sha256=logical.hexdigest(),raw_bytes=size,clock_regressions=regressions,topics={k:dict(count=v[0],jsonl_bytes=v[1]) for k,v in topics.items()},clock_bins_1s=[bins[k] for k in sorted(bins)])
def inspect_tar(path,pin,run,mode,rc,add,work,*,kind="owner"):
    hashes={};seen=set();selected={};omitted=[];total=0;raw=None
    with tarfile.open(path,"r:gz") as t:
        for m in t:
            n=m.name.removeprefix("./").rstrip("/")
            if n in ("",".") and m.isdir():continue
            need(safe(n) and n not in seen and (m.isfile() or m.isdir()) and not m.issparse(),"COMPACT_TAR_MEMBER")
            seen.add(n);total+=m.size
            need(total<=MAX_TOTAL and m.size<=MAX_MEMBER and len(seen)<3000,"COMPACT_TAR_LIMIT")
            if m.isdir():continue
            if kind=="owner":need(n.startswith("a04_live/"),"COMPACT_TAR_ROOT");key=n.removeprefix("a04_live/")
            elif kind=="qa":need(n.startswith("qa/"),"COMPACT_QA_ROOT");key=n.removeprefix("qa/")
            else:key=n
            f=t.extractfile(m);h=hashlib.sha256();buf=bytearray()
            israw=kind=="owner" and key=="session/architecture_shadow/raw/raw_dds.jsonl.gz"
            if israw:
                raw=work/"raw.gz"
                with raw.open("xb") as dest:
                    while b:=f.read(1<<20):h.update(b);dest.write(b)
            else:
                retain=(kind=="owner" and PurePosixPath(key).name in KEEP or key=="SHA256SUMS" or kind=="bootstrap" and key=="status.txt" or kind=="qa" and key in ("owner_review.json","rtf80_review.json")) and m.size<=MAX_SELECTED
                while b:=f.read(1<<20):
                    h.update(b)
                    if retain:buf.extend(b)
                if retain:selected[key]=bytes(buf)
            hashes[key]=h.hexdigest()
            if key not in selected:omitted.append(dict(member=n,bytes=m.size,sha256=h.hexdigest(),reason="DERIVED_ONLY" if israw else "FULL_EVIDENCE_RETAIN_LOCALLY"))
    need("SHA256SUMS" in selected,"COMPACT_INDEX_MISSING")
    index={}
    for line in selected["SHA256SUMS"].decode().splitlines():
        h,n=line.split("  ",1);n=n.removeprefix("./")
        need(safe(n) and n not in index and re.fullmatch("[0-9a-f]{64}",h),"COMPACT_INDEX_ENTRY")
        index[n]=h
    need(index=={k:v for k,v in hashes.items() if k!="SHA256SUMS"},"COMPACT_INDEX_SET_HASH")
    details=dict(internal_files=len(index),tar_sha256=sha(path),omitted=omitted)
    if kind=="owner":
        need(selected.get("source_sha.txt",b"").decode().strip()==pin,"COMPACT_TAR_PIN")
        ev=json.loads(selected["session/evidence.json"]) if "session/evidence.json" in selected else None
        receipt=None
        if "runner_receipt.txt" in selected:
            receipt=dict(x.split("=",1) for x in selected["runner_receipt.txt"].decode().splitlines())
            need(receipt["source_sha"]==pin and receipt["run_id"]==run and receipt["mode"]=="--"+mode,"COMPACT_RUNNER_ID")
            # runner records runtime exit; wrapper exit may additionally reflect QA failure.
            need(int(receipt["exit_code"])==rc or (int(receipt["exit_code"])==0 and rc!=0),"COMPACT_RUNNER_EXIT")
        if ev is not None:
            need(ev["source_sha"]==pin and str(ev["run_id"])==run,"COMPACT_EVIDENCE_ID")
            need(ev["ai_enabled"] is (mode not in ("CI_OFF","off-test")),"COMPACT_EVIDENCE_MODE")
            prof=ev.get("perf_runtime_manifest",{}).get("profile_contract")
            if prof is not None:
                need(prof["source_sha"]==pin and str(prof["run_id"])==run and prof["ai_mode"]==("ON" if ev["ai_enabled"] else "OFF") and prof["profile"]=="ACCEPT","COMPACT_PROFILE_ID")
            details["profile"]=prof["profile"] if prof else "UNKNOWN_HISTORICAL"
            details["verdict"]=ev.get("verdict");details["first_error"]=ev.get("first_error")
        else:
            need(rc!=0,"COMPACT_SUCCESS_EVIDENCE_MISSING");details["profile"]="UNKNOWN_PARTIAL"
        if raw is not None:
            summary=stream_clock(raw);raw.unlink()
            if "session/architecture_shadow/raw/receipt.json" in selected:
                rr=json.loads(selected["session/architecture_shadow/raw/receipt.json"])
                need(rr["raw_sha256"]==summary["raw_sha256"],"COMPACT_RAW_LOGICAL_SHA")
                details["raw_dropped"]=rr.get("dropped")
            add("derived/dds_clock_summary.json",jsonbytes(summary))
            details["raw_records"]=sum(v["count"] for v in summary["topics"].values())
        else:details["raw_records"]=None
        if mode.startswith("CI_"):
            sup=json.loads(selected["supervisor.json"]);need(sup["process_exit"]==rc,"COMPACT_CI_EXIT")
        elif receipt is None:need(rc!=0,"COMPACT_RUNNER_RECEIPT_MISSING")
    elif kind=="bootstrap":
        r=dict(x.split("=",1) for x in selected["status.txt"].decode().splitlines())
        need(r["bootstrap_pin"]==pin and r["owner_pin"]==pin and r["run_id"]==run and r["mode"]=="--"+mode and int(r["exit_code"])==rc,"COMPACT_BOOTSTRAP_ID")
    elif "owner_review.json" in selected:
        q=json.loads(selected["owner_review.json"]);need(q["source_sha"]==pin and q["run_id"]==run,"COMPACT_QA_ID")
    for k,v in selected.items():add(kind+"_selected/"+k,v)
    return details
def compact(src,dst,*,native=None,expected_sha=None):
    src,dst=Path(src),Path(dst)
    need(src.is_file() and not src.is_symlink() and src.resolve()!=dst.resolve() and not dst.exists(),"COMPACT_OUTPUT_NEW")
    tmp=dst.with_name(dst.name+".tmp");need(not tmp.exists(),"COMPACT_TEMP_EXISTS")
    source_hash=sha(src)
    if expected_sha is not None:need(source_hash==expected_sha,"COMPACT_SOURCE_SHA")
    included={}
    try:
        with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(src) as z,zipfile.ZipFile(tmp,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as out:
            work=Path(d);names=zipset(z)
            def add(n,b):
                need(safe(n) and n not in included,"COMPACT_OUTPUT_DUPLICATE")
                out.writestr(n,b);included[n]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
            if native:
                pin,run,mode,rc=native;ident(pin,run,mode,rc)
                need(names=={"a04-live.tar.gz","a04-live.tar.gz.sha256"},"COMPACT_NATIVE_SET")
                files={"owner/a04-live.tar.gz":"a04-live.tar.gz","owner/a04-live.tar.gz.sha256":"a04-live.tar.gz.sha256"}
                missing=[];origin="CI_ORIGINAL_ARTIFACT";outer={}
            else:
                need("DIAGNOSTIC_MANIFEST.json" in names,"COMPACT_SOURCE_SCOPE")
                raw=z.read("DIAGNOSTIC_MANIFEST.json");m=json.loads(raw)
                need(m["scope"]=="DIAGNOSTIC_BUNDLE_NOT_ACCEPTANCE" and m["schema"]==1,"COMPACT_SOURCE_SCOPE")
                pin,run,mode,rc=m["source_sha"],m["run_id"],m["mode"],m["exit_code"];ident(pin,run,mode,rc)
                outer=m["files"];missing=m["missing"]
                need(type(outer) is dict and type(missing) is list and len(set(missing))==len(missing) and set(outer).isdisjoint(missing) and set(outer)|set(missing)==OUTER,"COMPACT_OUTER_CONTRACT")
                need(names==set(outer)|{"DIAGNOSTIC_MANIFEST.json"},"COMPACT_OUTER_SET")
                for n,v in outer.items():
                    with z.open(n) as f:need(digest(f)==v["sha256"] and z.getinfo(n).file_size==v["bytes"],"COMPACT_OUTER_HASH")
                files={n:n for n in outer};origin="OWNER_DIAGNOSTIC_BUNDLE"
                add("ORIGINAL_DIAGNOSTIC_MANIFEST.json",raw)
            archives={}
            for kind,key in (("bootstrap","bootstrap/bootstrap.tar.gz"),("owner","owner/a04-live.tar.gz"),("qa","owner/qa.tar.gz")):
                side=key+".sha256"
                if key not in files:
                    need(side not in files,"COMPACT_ORPHAN_SIDECAR");continue
                need(side in files,"COMPACT_SIDECAR_MISSING")
                p=work/(kind+".tar.gz")
                with z.open(files[key]) as f,p.open("xb") as f2:shutil.copyfileobj(f,f2)
                h=sha(p);words=z.read(files[side]).decode().split()
                need(words and words[0]==h,"COMPACT_TAR_SIDECAR")
                archives[kind]=inspect_tar(p,pin,run,mode,rc,add,work,kind=kind);p.unlink()
            # Missing archives may be reported for failed/interrupted runs, not fabricated.
            if native:need("owner" in archives,"COMPACT_NATIVE_MISSING")
            elif rc==0:need(not missing and set(archives)=={"bootstrap","owner","qa"},"COMPACT_SUCCESS_PARTIAL")
            for n in ("console.log","owner/qa_console.log"):
                if n in files and z.getinfo(files[n]).file_size<=MAX_SELECTED:add(n,z.read(files[n]))
            manifest=dict(schema=2,scope=SCOPE,source_sha=pin,run_id=run,mode=mode,exit_code=rc,origin=origin,profile=archives.get("owner",{}).get("profile","UNKNOWN_PARTIAL"),original_zip_sha256=source_hash,original_zip_bytes=src.stat().st_size,original_missing=missing,archives=archives,included=included,original_retention="REQUIRED_LOCAL_FULL_EVIDENCE",acceptance=False,motion_authorization="NONE",diagnostic_status="PARTIAL" if missing else "COMPLETE_DIAGNOSTIC_ONLY")
            out.writestr("COMPACT_MANIFEST.json",jsonbytes(manifest))
        with zipfile.ZipFile(tmp) as z:
            need(z.testzip() is None and set(z.namelist())==set(included)|{"COMPACT_MANIFEST.json"},"COMPACT_OUTPUT_CRC_SET")
            for n,v in included.items():
                with z.open(n) as f:need(digest(f)==v["sha256"],"COMPACT_OUTPUT_HASH")
        need(sha(src)==source_hash and not dst.exists(),"COMPACT_ORIGINAL_CHANGED")
        # Link new final name without overwriting an existing file even in a race.
        os.link(tmp,dst)
        return manifest
    finally:
        if tmp.exists():tmp.unlink()
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("output",type=Path);p.add_argument("--native",nargs=4);p.add_argument("--expected-sha")
    a=p.parse_args();n=a.native
    m=compact(a.source,a.output,native=(n[0],n[1],n[2],int(n[3])) if n else None,expected_sha=a.expected_sha)
    print(json.dumps({k:m[k] for k in ("scope","source_sha","run_id","mode","exit_code","profile","diagnostic_status","original_zip_sha256")}))
    print("SMARTDISH_FULL_ORIGINAL="+str(a.source));print("SMARTDISH_COMPACT_DIAGNOSTIC="+str(a.output))
if __name__=="__main__":main()
