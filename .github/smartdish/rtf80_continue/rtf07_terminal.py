"""Trusted RTF06 terminal evidence gate. Never executes candidate code with write authority."""
import hashlib,io,json,os,re,subprocess,zipfile
from pathlib import Path
import gate
from gate import api,artifact,zip_json,need,head
PIN="ee53130aa8cc469e8650a20ca51b4d6e92b05fe0"
RUN=46796247357
BRANCH="feat/smartdish-rtf07-owner-gui-stability"
WORK=".github/workflows/smartdish-rtf04-product-protocol.yml"
def main():
    need(os.environ["GITHUB_REPOSITORY"]==gate.REPO and os.environ["GITHUB_REF"]=="refs/heads/main","CONTROLLER_SCOPE")
    r=api("actions/runs/"+str(RUN))
    need(r["head_sha"]==PIN and r["head_branch"]==BRANCH and r["head_repository"]["full_name"]==gate.REPO and r["path"].split("@")[0]==WORK and r["run_attempt"]==1 and head(BRANCH)==PIN,"RUN_IDENTITY")
    d=dict(source_sha=PIN,run_id=RUN,goal_pass=False,owner_acceptance="HOLD",motion_authorization="NONE",paid_ai=False)
    if r["status"]!="completed":d["route"]="WAIT_TERMINAL"
    else:
        jobs=api("actions/runs/"+str(RUN)+"/jobs?per_page=100")["jobs"];names={j["name"]:j for j in jobs}
        need(set(names)=={"protocol","actual-off","independent-qa","terminal"} and all(j["status"]=="completed" for j in jobs),"JOB_SET")
        b,meta=artifact(RUN,"rtf04-terminal-"+str(RUN),2_000_000);t=zip_json(b,"result.json");d["terminal_artifact"]=meta
        expected={k:names[n]["conclusion"] for k,n in (("PROTOCOL","protocol"),("OFF","actual-off"),("QA","independent-qa"))}
        green=all(v=="success" for v in expected.values()) and names["terminal"]["conclusion"]=="success"
        need(t["jobs"]==expected and t["source_sha"]==PIN and str(t["run_id"])==str(RUN) and str(t["attempt"])=="1" and t["rtf06_ci_pass"] is green and t["goal_pass"] is False and t["owner_acceptance"]=="HOLD" and t["motion_authorization"]=="NONE" and (r["conclusion"]=="success")==green,"TERMINAL_IDENTITY")
        if green:
            gate.SOURCE=PIN;gate.RUN=RUN
            gate.QA["rtf05_tf_evidence_review.json"]=("result","RTF05_ACTUAL_OFF_TF_EVIDENCE_PARITY_PASS")
            gate.QA["rtf06_tf_ingress_review.json"]=("result","RTF06_ACTUAL_OFF_TF_INGRESS_PASS")
            b,bm=artifact(RUN,"rtf04-native-off-qa-"+str(RUN),40_000_000)
            d["proof"]=gate.check_green(b);d["qa_artifact"]=bm
            b,bm=artifact(RUN,"rtf04-native-off-"+str(RUN),800_000_000)
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                rows=[i for i in z.infolist() if i.filename.endswith("a04-live.tar.gz")]
                need(len(rows)==1 and rows[0].file_size<=800_000_000,"TAR")
                h=hashlib.sha256()
                with z.open(rows[0]) as f:
                    for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
                need(h.hexdigest()==d["proof"]["tar_sha256"],"TAR_HASH")
            d["off_artifact"]=bm
            ledger=json.loads(Path(gate.D+"RTF80_STAGE_PERFORMANCE_LEDGER.json").read_text())
            need(ledger["goal"]=="OWNER_OFF_RTF80" and ledger["goal_pass"] is False and ledger["owner_a_diagnostic"]["verdict"]=="FAIL" and ledger["stages"]["RTF07"]["ci"]["source"]==PIN,"PERF_LEDGER")
            need(ledger["stages"]["RTF07"]["shutdown"]["status"]=="PASS_ISOLATED_GUI_ABBA_PRODUCT_NOT_RUN" and ledger["stages"]["RTF07"]["shutdown"]["passive_rviz_pass"]==2,"GUI_FIXTURE")
            d["local_diagnostic"]=ledger["stages"]["RTF07"]["shutdown"]
            d["owner_runner"]=ledger["stages"]["RTF07"]["owner_runner"]
            d["route"]="CI_GREEN_MANUAL_OWNER_ABCD_REQUIRED"
            d["next_task"]="RTF07_OWNER_GUI_ABCD_SCREENING"
            d["full_product_attribution"]="HOLD"
        else:
            d["route"]="ACTIVE_BLOCKED_UNREGISTERED_RTF07_RED"
            try:
                b,bm=artifact(RUN,"rtf04-native-off-"+str(RUN),800_000_000);d["off_artifact"]=bm;d["receipts"]=gate.red_receipts(b)
            except Exception as e:d["evidence_error"]=str(e)
            d["failed_jobs"]=[dict(id=j["id"],name=j["name"],conclusion=j["conclusion"]) for j in jobs if j["conclusion"]!="success"]
    out=Path("rtf07-terminal");out.mkdir(exist_ok=True)
    (out/"result.json").write_text(json.dumps(d,indent=2)+"\n")
    print(json.dumps(d),flush=True)
if __name__=="__main__":main()
