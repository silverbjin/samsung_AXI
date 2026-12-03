"""U04 inert mailbox admission. Product launch and arbitrary command paths absent."""
import io,json,os,zipfile
from datetime import datetime
from smartdish_qw_copilot_scope import REPO,BRANCH,WORKFLOW,HEX,require
from smartdish_qw_terminal import canonical,sha,HASH,TRANSPORT_SCOPE,TRANSPORT_STAGE,validate,event_id
from smartdish_qw_ci_collect import collect,decode,integer,read_api
from smartdish_qw_relay_probe import marker,verify_run,WORKFLOW as RECEIVER_WORKFLOW

HOST="desktop-edhhfag"
ACK_WORKFLOW=RECEIVER_WORKFLOW

def artifact_json(run,name,member,get=read_api):
    listing=decode(get(f"actions/runs/{run}/artifacts"))
    require(listing["total_count"]==len(listing["artifacts"]),"ARTIFACT_PAGE")
    a=[x for x in listing["artifacts"] if x["name"]==name]
    require(len(a)==1 and a[0]["expired"] is False,"ARTIFACT_IDENTITY")
    a=a[0]
    require(integer(a["id"]) and 0<a["size_in_bytes"]<=1_000_000 and
            isinstance(a["digest"],str) and a["digest"].startswith("sha256:"),"ARTIFACT_METADATA")
    raw=get(f"actions/artifacts/{a['id']}/zip")
    require(len(raw)==a["size_in_bytes"] and sha(raw)==a["digest"][7:],"ARTIFACT_HASH")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        i=z.infolist()
        require(len(i)==1 and i[0].filename==member and 0<i[0].file_size<=65536,"ZIP_MEMBER")
        require(z.testzip() is None,"ZIP_CRC")
        return decode(z.read(member)),a["digest"][7:]

def build_mailbox(qualification_run,receiver_run,source,controller_head,get=read_api):
    require(integer(qualification_run) and integer(receiver_run) and qualification_run!=receiver_run,
            "RUN_ID")
    require(type(controller_head) is str and HEX.fullmatch(controller_head),"CONTROLLER_PIN")
    receiver=decode(get(f"actions/runs/{receiver_run}"))
    verify_run(receiver,receiver_run,source,"workflow_dispatch",RECEIVER_WORKFLOW)
    require(receiver["status"]=="completed" and receiver["conclusion"]=="success","RECEIVER_NOT_GREEN")
    jobs=decode(get(f"actions/runs/{receiver_run}/attempts/1/jobs"))
    require(jobs["total_count"]==len(jobs["jobs"]) and len(jobs["jobs"]) in (3,4),"RECEIVER_JOBS")
    by={j["name"]:j for j in jobs["jobs"]}
    base={"receive-probe","verify-probe","dispatch-probe"}
    require(len(by)==len(jobs["jobs"]) and set(by) in (base,base|{"local-ack"}) and
            ("local-ack" not in by or by["local-ack"]["conclusion"]=="skipped") and
            by["receive-probe"]["conclusion"]=="success" and
            all(by[k]["conclusion"]=="skipped" for k in ("verify-probe","dispatch-probe")),
            "RECEIVER_JOBS")
    payload,digest=artifact_json(receiver_run,f"qw-inert-relay-receive-{receiver_run}","relay-result.json",get)
    evidence=collect(qualification_run,1,source,BRANCH,get)
    require(payload==dict(status="QUALIFICATION_RECEIVER_VERIFIED",producer_run=qualification_run,
            receiver_run=receiver_run,source_sha=source,qualification_evidence=evidence,
            ai_calls=0,local_dispatch=False,product_acceptance=False),"RECEIVER_PAYLOAD")
    require(evidence["component_pass"] is True and evidence["dispatch_authorized"] is False,
            "CI_NOT_GREEN")
    ref=decode(get("git/ref/"+marker(qualification_run).removeprefix("refs/")))
    require(ref["object"]["sha"]==source,"CI_CLAIM")
    started=datetime.fromisoformat(receiver["created_at"].replace("Z","+00:00"))
    return dict(schema=1,repo=REPO,branch=BRANCH,source_sha=source,ledger_head=controller_head,
        qualification_run=qualification_run,receiver_run=receiver_run,
        receiver_artifact_sha256=digest,ci_artifact_sha256=evidence["artifact_sha256"],
        ci_receipt_sha256=evidence["receipt_sha256"],host=HOST,
        claim_id=f"transport-{qualification_run}-{receiver_run}",
        run_id=started.strftime("%Y%m%dT%H%M%SZ")+"-"+str(receiver_run),
        mode="INERT_LOCAL_TRANSPORT",product_acceptance=False)

def admit_mailbox(mailbox,trusted,current_head,host):
    require(type(mailbox) is dict and mailbox==trusted,"MAILBOX_MISMATCH")
    require(mailbox["schema"]==1 and mailbox["mode"]=="INERT_LOCAL_TRANSPORT"
            and mailbox["product_acceptance"] is False,"MODE")
    require(mailbox["ledger_head"]==current_head,"STALE_HEAD")
    require(host==mailbox["host"]==HOST,"HOST")
    return dict(status="INERT_COMPONENT_ONLY",motion_authorized=False,product_acceptance=False)

def envelope(mailbox,started,finished,archive_sha,receipt_sha):
    e=dict(repo=REPO,branch=BRANCH,workflow_path=WORKFLOW,event_kind="LOCAL",
        source_sha=mailbox["source_sha"],ledger_head=mailbox["ledger_head"],
        stage_id=TRANSPORT_STAGE,scope_id=TRANSPORT_SCOPE,claim_id=mailbox["claim_id"],
        run_id=mailbox["run_id"],run_attempt=1,job_id="transport-"+str(mailbox["receiver_run"]),
        status="HOLD",exit_code=0,first_fault="INERT_TRANSPORT_ONLY",started_at=started,
        finished_at=finished,artifact_sha256=archive_sha,receipt_sha256=receipt_sha,
        reviewer_sha=mailbox["source_sha"],evidence_summary={"transport_only":True,
            "mailbox_sha256":sha(canonical(mailbox)),"raw_qa":False},product_acceptance=False)
    return validate(e)

def check_envelope(mailbox,event):
    validate(event)
    expected=envelope(mailbox,event["started_at"],event["finished_at"],
                      event["artifact_sha256"],event["receipt_sha256"])
    require(event==expected,"ENVELOPE_MAILBOX_MISMATCH")
    return event_id(event),sha(canonical(event))
