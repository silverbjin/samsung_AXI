"""RTF07 same-PIN four-arm screening. Strict Owner QA except numerical RTF target."""
import argparse,hashlib,json,math,re
from pathlib import Path
PIN="ee53130aa8cc469e8650a20ca51b4d6e92b05fe0"
RVIZ="fe77b7d9390a2d4fa5f7d44ab38d3a589bb684453172f4a47f2f59082bc0a7fd"
WINDOWS=("ALL_ACTIVE","TO_TABLE","TO_RETURN","TO_HOME")
ARMS={"A":(0,0,0),"B":(1,0,0),"C":(1,1,0),"D":(1,1,1)}
def need(v,m):
    if not v:raise ValueError(m)
def js(p):return p and json.loads(p.read_text())
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def sealed(root,name):
    p=root/name;s=root/(name+".sha256")
    lines=s.read_text().splitlines();need(len(lines)==1,"SIDECAR:"+name)
    expected=lines[0].split()[0];need(re.fullmatch("[0-9a-f]{64}",expected) and sha(p)==expected,"ARCHIVE_HASH:"+name)
    return expected
def collect(evd,arm,run,rc):
    n,o,t=ARMS[arm];evd=Path(evd);root=evd/"a04_live";q=evd/"qa"
    a=js(q/"owner_review.json");r=js(q/"rtf80_review.json");m=js(q/"owner_manifest_review.json")
    need(all(x["source_sha"]==PIN and x["run_id"]==run for x in (a,r,m)),"RUN_ID")
    need(a["mode"]=="off" and a["motion_authorization"]=="NONE","OFF_SCOPE")
    stages=a["stages"]
    for k in ("INTAKE","MANIFEST","B","RAW","SHADOW","PERF_OWNER"):need(stages[k]=="PASS","STRICT_QA:"+k)
    for k,v in (("NATIVE_RAW",n),("RTF05_TF_EVIDENCE",o),("RTF06_TF_INGRESS",t)):need(stages[k]==("PASS" if v else "NOT_REQUESTED"),"ARM:"+k)
    need((rc==0 and a["result"]=="OWNER_NOMINAL_ARCHIVE_QA_PASS_REVIEW_REQUIRED" and stages["RTF80"]=="PASS" and r["result"]=="RTF80_METRIC_PASS") or (rc==3 and a["result"]=="HOLD" and a["first_error"]=="ValueError:OWNER_RTF80_HOLD" and stages["RTF80"]=="FAIL" and r["result"]=="RTF80_TARGET_NOT_MET"),"RTF_GATE_OR_FAILURE")
    need(set(r["windows"])==set(WINDOWS) and r["scope"]=="OWNER_NATIVE_RTF_METRIC_ONLY","NATIVE_METRIC")
    metrics={k:r["windows"][k]["native_rtf"] for k in WINDOWS};need(all(math.isfinite(v) and v>0 for v in metrics.values()),"RTF_VALUES")
    need(m["passive_rviz"]["generated_sha256"]==RVIZ and m["passive_rviz"]["motion_authorization"]=="NONE","RVIZ_DRIFT")
    e=js(root/"session/evidence.json");need(e["first_error"] is None and e["launch_child_review"]["pass"] is True and e["launch_writer_shutdown"]["all_writers_exited"] is True,"GUI_SHUTDOWN")
    renderer=[x.strip() for x in (root/"renderer.log").read_text().splitlines() if "OpenGL renderer string:" in x]
    need(len(renderer)==1 and "NVIDIA" in renderer[0] and (root/"host.txt").read_text().strip().lower()=="desktop-edhhfag","HOST_GPU")
    common=dict(inputs=m["inputs"],installed_common_modules=m["installed_common_modules"],packages_sha256=m["packages_sha256"],renderer=renderer,host="DESKTOP-EDHHFAG",source=PIN,passive_rviz=m["passive_rviz"])
    native_binary=None
    if n:native_binary=js(root/"native_recorder/manifest.json")["binary_sha256"]
    return dict(arm=arm,run=run,source=PIN,flags=dict(native=n,offline=o,ingress=t),common=common,windows=metrics,native_binary_sha256=native_binary,archive_sha256=sealed(evd,"a04-live.tar.gz"),qa_sha256=sealed(evd,"qa.tar.gz"),goal_pass=False,motion_authorization="NONE")
def compare(a,b):
    need(a["common"]==b["common"] and a["run"]!=b["run"],"MATCHED_ENV")
    if a["flags"]["native"] and b["flags"]["native"]:need(a["native_binary_sha256"]==b["native_binary_sha256"],"NATIVE_BINARY_DRIFT")
    return {k:dict(baseline=a["windows"][k],candidate=b["windows"][k],delta_pp=100*(b["windows"][k]-a["windows"][k]),relative_pct=100*(b["windows"][k]/a["windows"][k]-1)) for k in WINDOWS}
def save(p,v):
    with p.open("x") as f:json.dump(v,f,indent=2,allow_nan=False);f.write("\n")
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--arm",choices=ARMS);p.add_argument("--evd",type=Path);p.add_argument("--run");p.add_argument("--rc",type=int);a=p.parse_args()
    if a.arm:
        row=collect(a.evd,a.arm,a.run,a.rc)
        i=list(ARMS).index(a.arm)
        if i:compare(js(a.out/(list(ARMS)[i-1]+".json")),row)
        save(a.out/(a.arm+".json"),row);print(json.dumps(row))
    else:
        rows=[js(a.out/(k+".json")) for k in ARMS]
        result=dict(scope="MATCHED_OWNER_FULL_PRODUCT_SCREENING_ONE_TRIAL_PER_ARM",source=PIN,RTF04=compare(rows[0],rows[1]),RTF05=compare(rows[1],rows[2]),RTF06=compare(rows[2],rows[3]),goal_pass=False,owner_acceptance="REVIEW_REQUIRED",motion_authorization="NONE")
        save(a.out/"summary.json",result);print(json.dumps(result,indent=2))
if __name__=="__main__":main()
