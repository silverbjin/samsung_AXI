"""Goal-level controller: terminal run is input, not completion.
Trusted orchestration only, no model-generated code execution.
"""
import argparse,hashlib,json,os,re,subprocess,time,tarfile,zipfile,csv,math
from pathlib import Path
from smartdish_perf_orchestrator import api,valid_run,wait,need,artifact
from smartdish_perf_fault_archive import safe,sha
ROOT=Path("docs/reports/smartdish/e/performance")
REPO="silverbjin/samsung_AXI"
BRANCH="feat/smartdish-e-observation-performance"
CONTROLLER="feat/smartdish-perf-orchestrator"
def select(policy, evidence, used):
    if evidence.get("pair_pass"):return "GOAL_PASS",None
    for r in policy["recipes"]:
        if r["id"] not in used and r["when"]==evidence.get("eligible_recipe"):
            return "DEVELOP",r
    return "AUTO_DIAGNOSE",None
def run_info(rid):
    return api("actions/runs/"+str(rid))
def red_archive(run,source,mode,out,*,expected_id=None,expected_digest=None):
    name=f"perf06-{mode}-{run}"
    arts=[a for a in api(f"actions/runs/{run}/artifacts?per_page=100")["artifacts"] if a["name"]==name and not a["expired"]]
    need(len(arts)==1,"GOAL_ORIGINAL_ARTIFACT");a=arts[0]
    need(type(a["size_in_bytes"]) is int and 0<a["size_in_bytes"]<=500_000_000,"GOAL_ZIP_LIMIT")
    if expected_id is not None:need(a["id"]==expected_id and a["digest"]==expected_digest,"GOAL_ORIGINAL_PIN")
    p=out/"original.zip"
    with p.open("xb") as f:subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{a['id']}/zip"],stdout=f,check=True,timeout=180)
    need("sha256:"+sha(p)==a["digest"],"GOAL_ZIP_HASH")
    tar=out/"original.tar.gz"
    with zipfile.ZipFile(p) as z:
        need(len(z.namelist())==2 and set(z.namelist())=={"a04-live.tar.gz","a04-live.tar.gz.sha256"} and z.testzip() is None,"GOAL_ZIP_SET")
        with z.open("a04-live.tar.gz") as f,tar.open("xb") as dest:
            while b:=f.read(1<<20):dest.write(b)
        h=sha(tar);need(z.read("a04-live.tar.gz.sha256").decode().split()[0]==h,"GOAL_TAR_HASH")
    data={};hashes={};seen=set();total=0
    names={"SHA256SUMS","session/first-fault.json","session/scan_ingress_receipt.json","session/evidence.json","session/moving_progress.json"}
    with tarfile.open(tar,"r:gz") as t:
        for m in t:
            need(safe(m.name) and m.name not in seen and (m.isfile() or m.isdir()) and not m.issparse() and m.name.split("/")[0]=="a04_live","GOAL_TAR_MEMBER")
            seen.add(m.name);total+=m.size
            need(total<1_000_000_000 and len(seen)<3000 and m.size<=400_000_000,"GOAL_TAR_LIMIT")
            if not m.isfile():continue
            n=m.name.removeprefix("a04_live/");f=t.extractfile(m);digest=hashlib.sha256();buf=bytearray()
            while b:=f.read(1<<20):
                digest.update(b)
                if n in names:buf.extend(b);need(len(buf)<20_000_000,"GOAL_META_LIMIT")
            hashes[n]=digest.hexdigest()
            if n in names:data[n]=bytes(buf)
    index={}
    for line in data["SHA256SUMS"].decode().splitlines():
        digest,n=line.split("  ",1);n=n.removeprefix("./")
        need(safe(n) and n not in index and re.fullmatch("[0-9a-f]{64}",digest),"GOAL_INDEX")
        index[n]=digest
    need(index=={k:v for k,v in hashes.items() if k!="SHA256SUMS"},"GOAL_INDEX_SET")
    result=dict(source_sha=source,run_id=run,artifact_id=a["id"],artifact_digest=a["digest"],tar_sha256=h,internal_files=len(index),mode=mode,scope="EXACT_ORIGINAL_DIAGNOSTIC_NOT_ACCEPTANCE")
    if "session/first-fault.json" in data:
        fault=json.loads(data["session/first-fault.json"]);c=fault["context"]
        need(c.get("source_sha")==source and str(c.get("run_id"))==str(run),"GOAL_FAULT_ID")
        result["fault"]={"reason":fault["reason"],"steady_ns":fault["steady_ns"],"leg":c.get("leg"),"context":c}
        if fault["reason"]=="DISH_RELATIVE_POSE_LIMIT" and c.get("robot") and c.get("dishes"):
            target=c["robot"]["sim_ns"];skew=[d["sim_ns"]-target for d in c["dishes"]]
            same=[];observed=None
            with tarfile.open(tar,"r:gz") as t:
                import io
                for line in t:
                    if line.name=="a04_live/session/ecm_ticks.tsv":
                        f=io.TextIOWrapper(t.extractfile(line));reader=csv.DictReader(f,delimiter="\t")
                        for x in reader:
                            ts=int(x["sim_ns"])
                            if target-100_000_000<=ts<=target+100_000_000:
                                rx,ry=float(x["waffle_pi_x"]),float(x["waffle_pi_y"])
                                same.append((ts,max(math.hypot(float(x[f"smartdish_product_dish_{i:02d}_x"])-rx,float(x[f"smartdish_product_dish_{i:02d}_y"])-ry) for i in range(3))))
                    elif line.name=="a04_live/session/motion_pose.jsonl":
                        for row in t.extractfile(line):
                            x=json.loads(row)
                            if x["robot_world"]["sim_ns"]==target and x["phase"]==c["phase"]:observed=x["relative"]
            result["pose_join"]={"skew_ns":skew,"same_tick_xy_rows":len(same),"same_tick_xy_max_m":max(v for _,v in same) if same else None,"relative":observed,"causal_proof":False}
            if same and any(t==target for t,_ in same) and max(abs(s) for s in skew)>50_000_000 and max(v for _,v in same)<.015 and observed and max(x["center_m"] for x in observed)>.015:
                result["eligible_recipe"]="DISH_RELATIVE_POSE_LIMIT_AND_ORIGINAL_77MS_JOIN_SKEW_WITH_SAME_TICK_ECM_XY_BELOW_LIMIT"
    if "session/scan_ingress_receipt.json" in data:
        r=json.loads(data["session/scan_ingress_receipt.json"]);need(r["source_sha"]==source and str(r["run_id"])==str(run),"GOAL_SCAN_ID")
        result["scan_receipt"]=r
    p.unlink();tar.unlink()
    return result
def collect(run,source,seconds,out):
    out.mkdir(parents=True,exist_ok=False)
    decision=wait(run,source,seconds,out)
    result={"decision":decision,"pair_pass":decision["route"]=="PERF07_COMPACT"}
    if not result["pair_pass"]:
        mode="on" if decision.get("first_failed_job") in ("pair / actual-on","pair / independent-on-qa") else "off"
        if decision.get("first_failed_job") in ("pair / actual-off","pair / independent-qa","pair / actual-on","pair / independent-on-qa"):
            result["original"]=red_archive(run,source,mode,out)
            result["eligible_recipe"]=result["original"].get("eligible_recipe")
    (out/"goal_evidence.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,allow_nan=False))
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run",type=int,required=True);p.add_argument("--source",required=True);p.add_argument("--seconds",type=int,default=0);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    collect(a.run,a.source,a.seconds,a.out)
