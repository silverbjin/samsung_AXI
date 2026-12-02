"""Scoped RTF51 recovery: authenticated original RED, trusted recipe, immutable receipt.
Never grants motion or RTF80 acceptance. No AI calls."""
import hashlib,io,json,os,subprocess,zipfile
from pathlib import Path
REPO="silverbjin/samsung_AXI"
RED=46666582403
ART=15501182305
DIGEST="60dfdf36a8c37433a527f9cf45ef5a1cebf6040feadd5ebebb19ce6238dac815"
CTRL="c912f20a8bcc05a318b3263bb45583593d994313"
PROD="9b2ed56fa19ff732cd4a146842490d87b458dddd"
REPAIR_BASE="0c97c14e7416c3ea071d2aa24ba9460b13b5b525"
LATEST_RED=46683570031
LATEST_ART=15506676231
LATEST_DIGEST="aa87d79cf601d1d8709c14f727bf6ea23735754b7423d6dff90319222af6225b"
LATEST_MAIN="0a6cbb4da1f2174b3806ca846e77ef8a1ea4b014"
SIXTH_RED=46682429661
SIXTH_ART=15505059997
SIXTH_DIGEST="63fb48571c58d61b6433b76deab5d24939d8e33b42517a861f8387b0d805966b"
FIFTH_RED=46680730876
FIFTH_ART=15503804191
FIFTH_DIGEST="177b84f4f5e378d8f77efa3cb47f89fb6946ac0b866bbcb5a7bc106a75958cdd"
FOURTH_RED=46679457505
FOURTH_ART=15503483343
FOURTH_DIGEST="07a142fda4c156e1bc4361dc975dcbf96adfdce5746502808fbd99846c998674"
THIRD_RED=46678414073
THIRD_ART=15504441568
THIRD_DIGEST="0dfc90b33879fed7815d7a33f4c72965fc1a4dc8da516eb0c39f175ff7008196"
SECOND_RED=46677644006
SECOND_ART=15504065956
SECOND_DIGEST="2fc399623e7dcc72fb239578801950e8aeba7757f8c7e315de7145eddad87645"
REC="feat/smartdish-rtf51-recovery-controller"
PB="feat/smartdish-e-observation-performance"
D=Path("docs/reports/smartdish/e/performance")
WORK="smartdish-rtf51-recovery.yml"
def need(v,c):
    if not v:raise RuntimeError(c)
def gh(p):
    # Read-only GET: bounded retry for explicit transient errors, never write/dispatch.
    import time
    for attempt in range(3):
        try:
            r=subprocess.run(["gh","api","repos/"+REPO+"/"+p],capture_output=True,timeout=45)
        except subprocess.TimeoutExpired:
            if attempt==2:raise
            time.sleep(2**attempt);continue
        if r.returncode==0:return r.stdout
        err=r.stderr.decode("utf-8","replace")
        if attempt==2 or not any("HTTP "+str(code) in err for code in (429,500,502,503,504)):
            raise RuntimeError("GET_FAILED:"+p)
        print("RTF51_TRANSIENT_GET_RETRY",p,attempt+1,flush=True)
        time.sleep(2**attempt)
    raise RuntimeError("GET_EXHAUSTED")
def api(p):return json.loads(gh(p))
def head(b):return api("git/ref/heads/"+b)["object"]["sha"]
def verify_red():
    r=api("actions/runs/"+str(RED))
    need(r["head_sha"]==CTRL and r["head_branch"]=="feat/smartdish-perf-orchestrator" and r["head_repository"]["full_name"]==REPO and r["path"].split("@")[0]==".github/workflows/smartdish-rtf80-continuation.yml" and r["status"]=="completed" and r["conclusion"]=="cancelled" and r["run_attempt"]==1,"RED_ID")
    a=api("actions/artifacts/"+str(ART))
    need(a["workflow_run"]["id"]==RED and not a["expired"] and a["digest"]=="sha256:"+DIGEST,"RED_ARTIFACT")
    b=gh("actions/artifacts/"+str(ART)+"/zip")
    need(hashlib.sha256(b).hexdigest()==DIGEST,"RED_SHA")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        need(z.namelist()==["rtf51-dds.log"] and z.testzip() is None,"RED_ZIP")
        log=z.read("rtf51-dds.log").decode()
    need("Built target rtf80_native_spool" in log,"RED_BUILD_MISSING")
    job=api("actions/jobs/142710078640")
    need(job["run_id"]==RED and job["head_sha"]==CTRL and job["status"]=="completed","RED_JOB_ID")
    original_job_log=subprocess.check_output(["gh","api","--allow-escape-sequences","repos/"+REPO+"/actions/jobs/142710078640/logs"],timeout=90)
    err=original_job_log.decode("utf-8")
    need("Built target rtf80_native_spool" in err and "failed to initialize logging" in err and "Failed to create log directory '/nonexistent/.ros/log': 13" in err,"UNKNOWN_RED")
    second=api("actions/runs/"+str(SECOND_RED))
    need(second["head_sha"]=="1606b6d739fa9ef1c0a888a1875f7bd87a367429" and second["head_branch"]=="main" and second["head_repository"]["full_name"]==REPO and second["path"].split("@")[0]==".github/workflows/"+WORK and second["display_title"]=="RTF51 recovery verify" and second["status"]=="completed" and second["conclusion"]=="failure" and second["run_attempt"]==1,"SECOND_RED_ID")
    a2=api("actions/artifacts/"+str(SECOND_ART));need(a2["workflow_run"]["id"]==SECOND_RED and not a2["expired"] and a2["digest"]=="sha256:"+SECOND_DIGEST,"SECOND_ART_ID")
    b2=gh("actions/artifacts/"+str(SECOND_ART)+"/zip");need(hashlib.sha256(b2).hexdigest()==SECOND_DIGEST,"SECOND_ART_SHA")
    with zipfile.ZipFile(io.BytesIO(b2)) as z:
        need(z.namelist()==["dds.log"] and z.testzip() is None,"SECOND_ZIP")
        need("AMENT_TRACE_SETUP_FILES: unbound variable" in z.read("dds.log").decode(),"SECOND_UNKNOWN_RED")
    third=api("actions/runs/"+str(THIRD_RED))
    need(third["head_sha"]=="f900b47f51579d4ec8f25f6a99ef7ad849383b18" and third["head_branch"]=="main" and third["head_repository"]["full_name"]==REPO and third["path"].split("@")[0]==".github/workflows/"+WORK and third["display_title"]=="RTF51 recovery verify" and third["status"]=="completed" and third["conclusion"]=="failure" and third["run_attempt"]==1,"THIRD_RED_ID")
    a3=api("actions/artifacts/"+str(THIRD_ART));need(a3["workflow_run"]["id"]==THIRD_RED and not a3["expired"] and a3["digest"]=="sha256:"+THIRD_DIGEST,"THIRD_ART_ID")
    b3=gh("actions/artifacts/"+str(THIRD_ART)+"/zip");need(hashlib.sha256(b3).hexdigest()==THIRD_DIGEST,"THIRD_ART_SHA")
    with zipfile.ZipFile(io.BytesIO(b3)) as z:
        need(z.namelist()==["dds.log"] and z.testzip() is None,"THIRD_ZIP")
        log3=z.read("dds.log").decode();need("Built target rtf80_native_spool" in log3 and 'wait(lambda:(out/"warm").exists(),10)' in log3 and "AssertionError" in log3,"THIRD_UNKNOWN_RED")
    fourth=api("actions/runs/"+str(FOURTH_RED))
    need(fourth["head_sha"]=="15facb2f9b49e4def6f44827ddfbf6ecc927f213" and fourth["head_branch"]=="main" and fourth["head_repository"]["full_name"]==REPO and fourth["path"].split("@")[0]==".github/workflows/"+WORK and fourth["display_title"]=="RTF51 recovery verify" and fourth["status"]=="completed" and fourth["conclusion"]=="failure" and fourth["run_attempt"]==1,"FOURTH_RED_ID")
    a4=api("actions/artifacts/"+str(FOURTH_ART));need(a4["workflow_run"]["id"]==FOURTH_RED and not a4["expired"] and a4["digest"]=="sha256:"+FOURTH_DIGEST,"FOURTH_ART_ID")
    b4=gh("actions/artifacts/"+str(FOURTH_ART)+"/zip");need(hashlib.sha256(b4).hexdigest()==FOURTH_DIGEST,"FOURTH_ART_SHA")
    with zipfile.ZipFile(io.BytesIO(b4)) as z:
        need(z.namelist()==["dds.log"] and z.testzip() is None,"FOURTH_ZIP")
        log4=z.read("dds.log").decode();need("RTF51_WARM_ROUNDS 2" in log4 and "assert set(got)==set(expected)" in log4 and "AssertionError" in log4,"FOURTH_UNKNOWN_RED")
    fifth=api("actions/runs/"+str(FIFTH_RED))
    need(fifth["head_sha"]=="2a219e15c428888dd1edd1f935a2cabb6fb0a5a7" and fifth["head_branch"]=="main" and fifth["head_repository"]["full_name"]==REPO and fifth["path"].split("@")[0]==".github/workflows/"+WORK and fifth["display_title"]=="RTF51 recovery verify" and fifth["status"]=="completed" and fifth["conclusion"]=="failure" and fifth["run_attempt"]==1,"FIFTH_RED_ID")
    a5=api("actions/artifacts/"+str(FIFTH_ART));need(a5["workflow_run"]["id"]==FIFTH_RED and not a5["expired"] and a5["digest"]=="sha256:"+FIFTH_DIGEST,"FIFTH_ART_ID")
    b5=gh("actions/artifacts/"+str(FIFTH_ART)+"/zip");need(hashlib.sha256(b5).hexdigest()==FIFTH_DIGEST,"FIFTH_ART_SHA")
    with zipfile.ZipFile(io.BytesIO(b5)) as z:
        need(z.namelist()==["dds.log"] and z.testzip() is None,"FIFTH_ZIP")
        lines=z.read("dds.log").decode().splitlines();matches=[json.loads(x.split("RTF51_MEASURED_DIAGNOSTIC ",1)[1]) for x in lines if x.startswith("RTF51_MEASURED_DIAGNOSTIC ")]
        need(len(matches)==1,"FIFTH_DIAGNOSTIC");m=matches[0]
        need(m["received"]==m["written"]==153 and len(m["counts"])==51 and set(m["counts"].values())=={3} and len(m["mismatches"])==13 and not m["unexpected"],"FIFTH_COUNT")
        raw=bytes.fromhex("000100000100000000");padded=raw+b"\x00"*3
        need(all(x["original"].startswith("/collection/") and x["count"]==3 and x["expected_bytes"]==9 and x["expected_sha"]==hashlib.sha256(raw).hexdigest() and x["received_bytes"]==[12]*3 and x["received_sha"]==[hashlib.sha256(padded).hexdigest()]*3 for x in m["mismatches"]),"FIFTH_PADDING_PROOF")
    sixth=api("actions/runs/"+str(SIXTH_RED))
    need(sixth["head_sha"]=="dde505905689015c331c35cbd0f77e2eb6462054" and sixth["head_branch"]=="main" and sixth["head_repository"]["full_name"]==REPO and sixth["path"].split("@")[0]==".github/workflows/"+WORK and sixth["display_title"]=="RTF51 recovery verify" and sixth["status"]=="completed" and sixth["conclusion"]=="failure" and sixth["run_attempt"]==1,"SIXTH_RED_ID")
    a6=api("actions/artifacts/"+str(SIXTH_ART));need(a6["workflow_run"]["id"]==SIXTH_RED and not a6["expired"] and a6["digest"]=="sha256:"+SIXTH_DIGEST,"SIXTH_ART_ID")
    b6=gh("actions/artifacts/"+str(SIXTH_ART)+"/zip");need(hashlib.sha256(b6).hexdigest()==SIXTH_DIGEST,"SIXTH_ART_SHA")
    with zipfile.ZipFile(io.BytesIO(b6)) as z:
        need(z.namelist()==["dds.log"] and z.testzip() is None,"SIXTH_ZIP")
        lines=z.read("dds.log").decode().splitlines();matches=[json.loads(x.split("RTF51_RAW_REFERENCE_DIAGNOSTIC ",1)[1]) for x in lines if x.startswith("RTF51_RAW_REFERENCE_DIAGNOSTIC ")]
        need(len(matches)==1,"SIXTH_DIAGNOSTIC");m=matches[0]
        need(m["received"]==m["written"]==153 and len(m["native_counts"])==len(m["reference_counts"])==51 and set(m["native_counts"].values())==set(m["reference_counts"].values())=={3} and len(m["mismatches"])==13,"SIXTH_COUNT")
        need(all(x["original"].startswith("/collection/") and x["native_sha"]==[hashlib.sha256(padded).hexdigest()]*3 and x["reference_sha"]==[hashlib.sha256(raw).hexdigest()]*3 for x in m["mismatches"]),"SIXTH_LOCAL_REFERENCE_PROOF")
    latest=api("actions/runs/"+str(LATEST_RED))
    need(latest["head_sha"]==LATEST_MAIN and latest["head_branch"]=="main" and latest["head_repository"]["full_name"]==REPO and latest["path"].split("@")[0]==".github/workflows/"+WORK and latest["display_title"]=="RTF51 recovery verify" and latest["status"]=="completed" and latest["conclusion"]=="failure" and latest["run_attempt"]==1,"LATEST_RED_ID")
    a7=api("actions/artifacts/"+str(LATEST_ART))
    need(a7["workflow_run"]["id"]==LATEST_RED and not a7["expired"] and a7["digest"]=="sha256:"+LATEST_DIGEST,"LATEST_ART_ID")
    b7=gh("actions/artifacts/"+str(LATEST_ART)+"/zip")
    need(hashlib.sha256(b7).hexdigest()==LATEST_DIGEST,"LATEST_ART_SHA")
    with zipfile.ZipFile(io.BytesIO(b7)) as z:
        need(z.namelist()==["dds.log"] and z.testzip() is None,"LATEST_ZIP")
        log7=z.read("dds.log").decode()
        need("Built target rtf80_native_spool" in log7 and "RTF51_WARM_ROUNDS" in log7 and "RuntimeError: RECORDER_RECEIPT" in log7,"LATEST_UNKNOWN_RED")
    return dict(result="RTF51_RECORDER_RECEIPT_RED",latest_red=LATEST_RED,latest_artifact=LATEST_ART,latest_digest=LATEST_DIGEST,sixth_red=SIXTH_RED,sixth_artifact=SIXTH_ART,sixth_digest=SIXTH_DIGEST,fifth_red=FIFTH_RED,fifth_artifact=FIFTH_ART,fifth_digest=FIFTH_DIGEST,fourth_red=FOURTH_RED,fourth_artifact=FOURTH_ART,fourth_digest=FOURTH_DIGEST,third_red=THIRD_RED,third_artifact=THIRD_ART,third_digest=THIRD_DIGEST,second_red=SECOND_RED,second_artifact=SECOND_ART,second_digest=SECOND_DIGEST,repair_base=REPAIR_BASE,red=RED,artifact=ART,digest=DIGEST,controller_base=CTRL,product_base=PROD,job_id=142710078640,job_log_sha256=hashlib.sha256(original_job_log).hexdigest(),final_conclusion="cancelled",motion_authorization="NONE",goal_pass=False)
def dispatch(phase,pin,parent):
    args=dict(ref="main",inputs=dict(phase=phase,candidate=pin,parent=str(parent)))
    subprocess.run(["gh","api","-X","POST","repos/"+REPO+"/actions/workflows/"+WORK+"/dispatches","--input","-"],input=json.dumps(args),text=True,check=True,timeout=45)
def parent(rid,phase):
    import time
    deadline=time.monotonic()+180
    while True:
        r=api("actions/runs/"+str(rid))
        need(r["head_branch"]=="main" and r["head_repository"]["full_name"]==REPO and r["path"].split("@")[0]==".github/workflows/"+WORK and r["run_attempt"]==1 and r["display_title"].startswith("RTF51 recovery "+phase+" ") and r["display_title"].rsplit(" ",1)[1].isdigit(),"PARENT_ID")
        if r["status"]=="completed":
            need(r["conclusion"]=="success","PARENT_RED");return r
        need(time.monotonic()<deadline,"PARENT_WAIT")
        time.sleep(5)
def strict_pass(rid,pin):
    r=parent(rid,"verify")
    rows=api("actions/runs/"+str(rid)+"/artifacts")["artifacts"]
    a=[x for x in rows if x["name"]=="rtf51-recovered-"+str(rid)]
    need(len(a)==1 and not a[0]["expired"],"VERIFY_ARTIFACT")
    b=gh("actions/artifacts/"+str(a[0]["id"])+"/zip")
    need("sha256:"+hashlib.sha256(b).hexdigest()==a[0]["digest"],"VERIFY_HASH")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        need(z.testzip() is None and set(z.namelist())=={"result.json","dds.log"},"VERIFY_ZIP")
        v=json.loads(z.read("result.json"));log=z.read("dds.log").decode()
    need(v["result"]=="RTF51_ACTUAL_DDS_PASS" and v["rows"]==153 and v["topics"]==51 and v["repair_sha"]==pin and v["product_sha"]==PROD and v["run_id"]==rid and v["goal_pass"] is False and v["raw_reference_exact"] is True and v["publisher_transport_verified"] is True and v["fixture_sha256"]==hashlib.sha256(Path(__file__).with_name("manifest_dds_repair.py").read_bytes()).hexdigest() and '"result": "RTF51_ACTUAL_DDS_PASS"' in log,"VERIFY_RECEIPT")
    return dict(run=rid,id=a[0]["id"],digest=a[0]["digest"],repair_sha=pin)
