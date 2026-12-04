"""Exact prior evidence intake. No runtime launch or motion authority."""
import hashlib,json
from pathlib import Path
from smartdish_mvp_promoted_mppi import approval
from smartdish_mvp_i3_depth16_eligibility import SOURCE,BINARY,COUNTS,HEX
LEDGER="docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
TRANSPORT="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/depth16_all_legs_join.json"
PARITY="docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/offline_state_parity_join.json"
COMBINED="a9447f2796cf59bad8f721b2b02b43afdaff304cf03d1e5320eca5a4a729d22a"
REVIEWS={"TO_TABLE":"21d524d138765529a44740753a6c5c3993ef141a20f35c45498dcc8520931ff6","TO_RETURN":"7011d560c27e894d8e543609ec02213488ba5b96a7317ea252f88a7c0a7dcdfa","TO_HOME":"2255dd678d0e4635554dbe5621a2d57a15ad6ab175e1f8edbbf2ab4121b82ef8"}
I2="34a27362e104d8c4b358b11e023f23012c19010d"
ARCHIVE="c2918715b0baf5c2bcb8010353a6c0f5de369c355f8c3d7fd35cdce8891c7b11"
RUN="20261204T100315Z-306023"
PARITY_RESULT="9dfe8114db3b60266c107c1862d6492d98f93d8f89781f3b6415fa83b5087cb2"
def need(ok,reason):
    if not ok:raise ValueError("MVP_I3_LIVE_PREP_"+reason)
def read(root,path):
    p=Path(root)/path
    need(p.is_file() and not p.is_symlink(),"FILE")
    b=p.read_bytes()
    return json.loads(b),hashlib.sha256(b).hexdigest()
def qualify(ledger,transport,parity):
    a=approval(ledger);profile=ledger["integrated_profile"];p=profile["i3_preparation"]
    need(profile["name"]=="MVP_LIGHT_INTEGRATED" and profile["odom_boundary"]=="I1_FULL_ROUTE_AND_RAW_STOP_PASS_SHUTDOWN_RED" and profile["product_acceptance"] is False,"PROFILE")
    i1=profile["i1_fresh_actual"]
    need(i1["source_sha"]=="97ac57c9f784a62d06def0f9179bcf8894f337b9" and i1["route"]==["SUCCEEDED"]*3 and i1["raw_stop_replay"]["verdict"]=="RAW_STOP_DWELL_REPLAY_PASS" and i1["first_error"]=="E_LAUNCH_CHILD_EXIT_UNPROVEN" and i1["product_acceptance"] is False,"ODOM_EVIDENCE")
    need(p["diagnostic_depth16"]["all_legs"]==transport and p["offline_state_parity"]==parity,"LEDGER_RECEIPT_BINDING")
    need(transport["scope"]=="I3_ISOLATED_DEPTH16_ALL_LEGS_ONLY" and transport["source_sha"]==SOURCE and transport["source_run"]==RUN and transport["binary_sha256"]==BINARY and transport["diagnostic_depth"]==16 and transport["combined_review_sha256"]==COMBINED and transport["review_sha256"]==REVIEWS,"TRANSPORT_IDENTITY")
    need(transport["isolated_transport"]=="PASS" and transport["records"]==419105 and transport["missing"]==transport["qos_events"]==0 and set(transport["legs"])==set(COUNTS),"TRANSPORT_RESULT")
    for k,n in COUNTS.items():
        v=transport["legs"][k]
        need(v["records"]==n and all(isinstance(v[x],str) and HEX.fullmatch(v[x]) for x in ("terminal_sha256","trace_sha256")),"LEG")
    need(parity["scope"]=="MVP_I3_OFFLINE_DECODER_STATE_PARITY_ONLY" and parity["source_sha"]==I2 and parity["source_run"]==RUN and parity["archive_sha256"]==ARCHIVE and parity["result_sha256"]==PARITY_RESULT,"PARITY_IDENTITY")
    need(parity["records"]==419105 and parity["projection"]==dict(attempted=238219,decoded=238219,failed=0,complete=True) and parity["all_input_faults_empty"] is True and parity["contact_faults"] is None and {v["leg"]:v["records"] for v in parity["windows"]}==COUNTS and all(v["equal"] is True for v in parity["windows"]),"PARITY_RESULT")
    for z in (transport,parity):
        need(z["product_acceptance"] is False and z["live_safety"]=="NOT_RUN" and z["motion_authorization"]=="NONE","AUTHORITY")
    return dict(scope="MVP_I3_LIVE_QUALIFICATION_PREPARATION_ONLY",profile="MVP_LIGHT_INTEGRATED",target_mppi_batch=1500,approval=a,odom_target="I1_SHARED_ORIGINAL_ODOM",odom_history=profile["odom_boundary"],isolated_depth=16,isolated_binary_sha256=BINARY,isolated_review_sha256=COMBINED,offline_parity_sha256=PARITY_RESULT,records=419105,live_receiver_activation=False,live_safety="NOT_RUN",product_acceptance=False,motion_authorization="NONE")
def prepare(root):
    ledger,ls=read(root,LEDGER);transport,ts=read(root,TRANSPORT);parity,ps=read(root,PARITY)
    result=qualify(ledger,transport,parity)
    result["input_sha256"]={LEDGER:ls,TRANSPORT:ts,PARITY:ps}
    return result
