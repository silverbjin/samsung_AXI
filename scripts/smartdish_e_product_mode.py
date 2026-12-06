"""E mode contract. No ROS imports, no new control path or Owner admission."""
from pathlib import Path
OFF_SCOPE = "ACTUAL_E_SINGLE_WORLD_CI_PRODUCT_AI_OFF"
OFF_VERDICT = "E_SINGLE_WORLD_CI_PRODUCT_AI_OFF_L2_PASS"
OFF_MODEL = "NOT_LOADED_PRODUCT_AI_OFF"
OWNER_OFF_SCOPE = "ACTUAL_E_SINGLE_WORLD_OWNER_AI_OFF"
OWNER_OFF_VERDICT = "E_OWNER_WSL2_AI_OFF_CANDIDATE"
OWNER_OFF_QA = "E_INDEPENDENT_WSL2_AI_OFF_PHYSICAL_QA_PASS"
OFF_QA = "E_INDEPENDENT_CI_PRODUCT_AI_OFF_PHYSICAL_QA_PASS"
AI_TOPICS = frozenset(("capture_request","capture_result","ai_check_request","stability","staff_confirm"))
AI_STATES = frozenset(("CAPTURING","AI_CHECK","NEEDS_CONFIRMATION"))
AI_FILES = ("c_predictor_receipt.json","c_input.rgb","c_input_ros_bytes.bin","owner_c_loaded.json","owner_c.log","d_threshold_snapshot.jsonl")

def require(value,code):
    if not value: raise ValueError(code)

def off_ci(env, *, container, owner=False, fixture=False):
    require(not owner and not fixture and container and env.get("GITHUB_ACTIONS")=="true" and env.get("CI")=="true" and not env.get("WSL_DISTRO_NAME") and env.get("SMARTDISH_E_CI_PRODUCT_OFF")=="1" and env.get("ROS_DOMAIN_ID")=="198" and env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and env.get("GZ_PARTITION","").startswith("smartdish_a04_e_"),"E_PRODUCT_OFF_CI_SCOPE")
    require(not any(env.get(k) for k in ("SMARTDISH_E_CI_SYNTHETIC_L2","SMARTDISH_E_COLD_SLOT","SMARTDISH_E_ARCH_NEGATIVE_L2","SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE","SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE","SMARTDISH_E_ARCH_PREACCEPT_L2")),"E_PRODUCT_OFF_SCOPE_CONFLICT")

def no_ai_session(p, evidence, dds, d_events, ui, ui_result, request_id, *, owner_off=False):
    p=Path(p)
    require(evidence.get("ai_enabled") is False and evidence.get("model_scope")==OFF_MODEL and all(evidence.get(k) is False for k in ("private_model_loaded","synthetic_model_loaded","model_performance_pass")),"E_OFF_MODEL_SCOPE")
    require("checkpoint_sha256" not in evidence and not any((p/f).exists() for f in AI_FILES) and not any(x.is_file() for x in (p/"product_receipts/captures").rglob("*")),"E_OFF_MODEL_ARTIFACT")
    require(not any(x["topic"] in AI_TOPICS for x in dds) and not any(x["topic"].rsplit("/",1)[-1] in AI_TOPICS for x in d_events),"E_OFF_AI_DDS")
    req=[x["body"] for x in dds if x["topic"]=="request"]
    sent=[x["body"] for x in ui if x["event"]=="request"]
    require(len(req)==len(sent)==1 and req[0]==sent[0] and req[0]["request_id"]==request_id and req[0].get("ai_enabled") is False and "ui_threshold_receipt" not in req[0],"E_OFF_REQUEST_MODE")
    require(not any(x["event"] in AI_TOPICS or x["event"].startswith("threshold_") or x["event"]=="preview_ready" for x in ui),"E_OFF_UI_AI_EVENT")
    states=[x["body"]["state"] for x in d_events if x["topic"]=="/collection/status" and x["body"].get("request_id")==request_id]
    require(bool(states) and states[-1]=="COMPLETED" and not AI_STATES.intersection(states),"E_OFF_FSM_MODE")
    require(ui_result.get("completed") is True and ui_result.get("started") is True and ui_result.get("ai_enabled") is False and ui_result.get("staff_test_click") is False and ui_result.get("preview") is False,"E_OFF_UI_RESULT")
    if owner_off:
        from smartdish_e_product_owner_scope import owner_request
        require(owner_request(req[0],ai_enabled=False) and ui_result.get("staff_operator_click") is False and ui_result.get("threshold_set_get") is False,"E_OWNER_OFF_UI_SCOPE")
        delegation=[x for x in ui if x["event"]=="sentinelx_dev_off_start"]
        formal_marks=[x for x in ui if x["event"]=="sentinelx_a03_off_start"]
        if ui_result.get("operator_scope")=="SENTINELX_A03_OWNER_AUTHORIZED":
            from smartdish_mvp_off_acceptance_profile import PROFILE,DELEGATED_SCOPE
            require(ui_result.get("automatic_click") is True and ui_result.get("owner_acceptance")=="REVIEW_REQUIRED"
                    and evidence.get("mvp_off_acceptance_profile")==PROFILE and len(formal_marks)==1 and not delegation,
                    "E_A03_DELEGATED_UI_SCOPE")
            mark=formal_marks[0];body=mark["body"]
            require(body.get("scope")==DELEGATED_SCOPE and body.get("source_sha")==evidence["source_sha"]
                    and body.get("run_id")==evidence["run_id"] and body.get("table_id")=="T03"
                    and body.get("ai_enabled") is False and body.get("owner_acceptance")=="HOLD"
                    and body.get("execution_profile")==PROFILE and body.get("transport",{}).get("ready") is True,
                    "E_A03_DELEGATED_IDENTITY")
            publish=[x for x in ui if x["event"]=="request_transport_at_publish"]
            request=next(x for x in ui if x["event"]=="request")
            require(len(publish)==1 and publish[0]["body"].get("ready") is True and mark["steady_s"]<=publish[0]["steady_s"]<=request["steady_s"],"E_A03_DELEGATED_TRANSPORT")
        elif ui_result.get("automatic_click") is True:
            require(not formal_marks,"E_A03_DELEGATION_CONFLICT")
            require(ui_result.get("operator_scope")=="SENTINELX_DEV_OFF" and ui_result.get("owner_acceptance")=="REVIEW_REQUIRED" and len(delegation)==1,"E_SENTINELX_DEV_OFF_RECEIPT")
            mark=delegation[0];body=mark["body"]
            require(body.get("scope")=="SENTINELX_DEV_OFF" and body.get("source_sha")==evidence.get("source_sha") and body.get("run_id")==evidence.get("run_id") and body.get("table_id")=="T03" and body.get("ai_enabled") is False and body.get("owner_acceptance")=="HOLD" and body.get("transport",{}).get("ready") is True,"E_SENTINELX_DEV_OFF_IDENTITY")
            from smartdish_e_sentinelx_off_profile import D,QW,MVP,MVP_INTEGRATED
            from smartdish_mvp_owner_ecm_diag import SCOPE
            chosen=body.get("execution_profile",D)
            require(chosen in (D,QW) or (chosen in (MVP,MVP_INTEGRATED) and evidence.get("scope")==SCOPE and evidence.get("product_acceptance") is False and chosen==evidence.get("mvp_owner_execution_profile",MVP)),"E_SENTINELX_OFF_PROFILE_RECEIPT")
            publish=[x for x in ui if x["event"]=="request_transport_at_publish"]
            request=[x for x in ui if x["event"]=="request"][0]
            require(len(publish)==1 and publish[0]["body"].get("ready") is True and mark["steady_s"]<=publish[0]["steady_s"]<=request["steady_s"],"E_SENTINELX_DEV_OFF_TRANSPORT")
        else:
            require(ui_result.get("automatic_click") is False and not delegation and not formal_marks and ui_result.get("operator_scope","MANUAL_OWNER")=="MANUAL_OWNER","E_OWNER_OFF_UI_SCOPE")
    result=dict(scope=OFF_MODEL,ai_enabled=False,requests=1,ai_dds_events=0,ai_artifacts=0)
    if owner_off:
        result["owner_off"]=True
        if ui_result.get("automatic_click") is True:
            result["operator_scope"]=ui_result["operator_scope"]
            result["owner_acceptance"]="REVIEW_REQUIRED"
    return result

def audit_mode(e,ai_off,*,owner_off=False):
    require(type(ai_off) is bool and type(owner_off) is bool and (not owner_off or ai_off),"E_MODE_TYPE")
    # Historical ON archives do not contain ai_enabled. They are never OFF.
    require(e.get("ai_enabled",True) is (not ai_off),"E_QA_MODE_MISMATCH")
    if ai_off:
        require(e.get("scope")== (OWNER_OFF_SCOPE if owner_off else OFF_SCOPE) and e.get("verdict")== (OWNER_OFF_VERDICT if owner_off else OFF_VERDICT),"E_OFF_VERDICT_SCOPE")
    else:require(e.get("scope") not in (OFF_SCOPE,OWNER_OFF_SCOPE) and e.get("verdict") not in (OFF_VERDICT,OWNER_OFF_VERDICT),"E_ON_SCOPE_MISMATCH")
