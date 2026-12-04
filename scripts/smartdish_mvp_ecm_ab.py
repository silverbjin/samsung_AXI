"""I1-E explicit two-run ECM detail comparison contract (diagnostic, not acceptance)."""
import hashlib,math,re
from xml.etree import ElementTree as ET
from smartdish_qw_to_return_p3_gate import geometry_match,route_geometry
SCOPE="OWNER_WSL2_GUI_ECM_AB_DIAGNOSTIC_ONLY"
ARMS=("A_ON","B_OFF")
REVERSE_SCHEDSTAT="EXACT_PAIR_B_THEN_A_SCHEDSTAT_ONLY"
SCHEDSTAT_FLAG="SMARTDISH_E_MVP_ECM_SCHEDSTAT"
RUN=r"[0-9]{8}T[0-9]{6}Z-[0-9]+"
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
FINGERPRINT_KEYS=("host","renderer","packages","robot","normalized_world","bridge","params","map","localization","observer","rviz_fps","profile","route_contract")
def need(ok,code):
    if not ok:raise ValueError("MVP_ECM_AB_"+code)
def pair(row):
    value=row.get("ecm_comparison")
    if value is None:return None
    need(isinstance(value,dict) and set(value)=={"scope","arms"} and value["scope"]==SCOPE,"SCOPE")
    arms=value["arms"]
    need(isinstance(arms,dict) and set(arms)==set(ARMS),"ARMS")
    need(all(isinstance(v,str) and re.fullmatch(RUN,v) for v in arms.values()) and len(set(arms.values()))==2,"RUN_IDS")
    need(row.get("sentinelx_profile")=="MVP_LIGHT_INTEGRATED" and row.get("run_id") is None and row.get("product_acceptance") is False,"PROFILE")
    return arms
def arm_for_run(row,run):
    arms=pair(row)
    if arms is None:
        need(row.get("run_id")==run,"LEGACY_RUN")
        return None
    selected=[k for k,v in arms.items() if v==run]
    need(len(selected)==1,"UNREGISTERED_RUN")
    return dict(scope=SCOPE,arm=selected[0],run_id=run,detailed_ecm=selected[0]=="A_ON")
def detail_files_ok(detailed, ticks, pairs):
    need(type(detailed) is bool,"DETAIL_TYPE")
    need(bool(ticks)==detailed and bool(pairs)==detailed,"DETAIL_FILES")
def normalized_world(raw,pin,run,detailed):
    """Only remove the intended detail bit and exact run-specific observer output."""
    root=ET.fromstring(raw)
    observers=[x for x in root.findall("./world/plugin") if x.get("name")=="smartdish::A04Observer"]
    need(len(observers)==1,"WORLD_OBSERVER")
    plugin=observers[0];flags=plugin.findall("detailed_ecm")
    need(len(flags)<=1 and (not flags or flags[0].text in ("true","false")),"WORLD_DETAIL")
    actual=not flags or flags[0].text=="true"
    need(type(detailed) is bool and actual==detailed,"WORLD_ACTIVATION")
    if flags:plugin.remove(flags[0])
    outputs=plugin.findall("output")
    suffix="/"+pin+"/runs/"+run+"/a04_live/session/ecm"
    need(len(outputs)==1 and (outputs[0].text or "").endswith(suffix),"WORLD_OUTPUT")
    outputs[0].text=outputs[0].text[:-len(suffix)]+"/"+pin+"/runs/EXACT_RUN/a04_live/session/ecm"
    need(plugin.findtext("pose_transport_diagnostics")=="true","WORLD_TRANSPORT")
    return hashlib.sha256(ET.tostring(root,encoding="utf-8")).hexdigest()
def previous_run(row,run):
    arm=arm_for_run(row,run)
    if arm is None:return None
    first,second=ARMS[::-1] if row.get("local_runtime")==REVERSE_SCHEDSTAT else ARMS
    return pair(row)[first] if arm["arm"]==second else None

def require_previous_terminal(row,pin,run,terminal,archive_exists):
    first=previous_run(row,run)
    if first is None:return
    need(isinstance(terminal,dict) and terminal.get("source_sha")==pin and terminal.get("run_id")==first
         and type(terminal.get("exit_code")) is int and terminal.get("consent_entered") is True
         and archive_exists is True,"PREVIOUS_TERMINAL_REQUIRED")
def compare(a,b):
    """Compare independently joined receipts, preserving partial/invalid legs.
    Caller must derive fingerprints and path from actual archived raw data.
    """
    for x,k in ((a,"A_ON"),(b,"B_OFF")):
        need(x.get("scope")==SCOPE and x.get("arm")==k and x.get("product_acceptance") is False
             and x.get("owner_acceptance")=="HOLD" and x.get("motion_authorization")=="NONE"
             and x.get("ai_enabled") is False and x.get("direct_velocity_commands")==0,"RECEIPT_SCOPE")
        need(x.get("archive_index_verified") is True and re.fullmatch(r"[a-f0-9]{64}",x["archive_sha256"]),"ARCHIVE")
        need(re.fullmatch(r"[a-f0-9]{40}",x["source_sha"]) and re.fullmatch(RUN,x["run_id"]),"IDENTITY")
        need(type(x.get("detailed_ecm")) is bool and x["detailed_ecm"]==(k=="A_ON"),"ACTIVATION")
        need(set(x["fingerprint"])==set(FINGERPRINT_KEYS) and x["fingerprint"]["profile"]=="MVP_LIGHT_INTEGRATED"
             and x["fingerprint"]["rviz_fps"]==10,"FINGERPRINT")
        need(set(x["legs"])==set(LEGS),"LEGS")
    need(a["source_sha"]==b["source_sha"] and a["run_id"]!=b["run_id"]
         and a["archive_sha256"]!=b["archive_sha256"],"PAIR_ID")
    need(a["fingerprint"]==b["fingerprint"],"CONFIG_DRIFT")
    ids=[z["goal_uuid"] for x in (a,b) for z in x["legs"].values() if z.get("terminal")=="SUCCEEDED"]
    need(len(set(ids))==len(ids) and all(re.fullmatch(r"[a-f0-9]{32}",v) and v!="0"*32 for v in ids),"GOAL_UUID")
    out={}
    def metric(x):
        m=x["rtf"];v=m["native_rtf"];s=m["steady_rtf"]
        need(type(m["samples"]) is int and m["samples"]>=80 and math.isfinite(v) and v>0
             and math.isfinite(s) and s>0 and .95<=s/v<=1.05,"RTF")
        return v
    for leg in LEGS:
        x,y=a["legs"][leg],b["legs"][leg]
        if not all(z.get("terminal")=="SUCCEEDED" and z.get("stop_review")=="RAW_STOP_DWELL_REPLAY_PASS"
                   and z.get("safety_review")=="DIAGNOSTIC_LIVE_GUARDS_PASS" for z in (x,y)):
            out[leg]={"decision":"HOLD_INCOMPLETE_OR_UNQUALIFIED_LEG"};continue
        need(x["goal_uuid"]!=y["goal_uuid"] and all(re.fullmatch(r"[a-f0-9]{32}",z["goal_uuid"]) for z in (x,y)),"GOAL_UUID")
        route=geometry_match(route_geometry(x["points"]),route_geometry(y["points"]))
        u,v=metric(x),metric(y)
        out[leg]={"decision":"MATCHED_DIAGNOSTIC" if route["matched"] else "HOLD_ROUTE_MISMATCH",
                  "route":route,"on":u,"off":v,"effect_pp":(v-u)*100 if route["matched"] else None}
    full=all(x["decision"]=="MATCHED_DIAGNOSTIC" for x in out.values())
    all_active=None
    if full:
        u,v=metric(a["all_active"]),metric(b["all_active"])
        all_active={"on":u,"off":v,"effect_pp":(v-u)*100}
    return dict(scope=SCOPE,legs=out,all_active=all_active,decision="MATCHED_AB_DIAGNOSTIC" if full else "HOLD_PARTIAL_COMPARISON",
                product_acceptance=False,owner_acceptance="HOLD",goal_pass=False,strict_b="NOT_RUN")
