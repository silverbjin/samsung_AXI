"""Explicit, isolated ECM screen configuration. Not runtime admission."""
from xml.etree import ElementTree as ET

def configure_observer(observer, *, detailed_ecm=True, pose_transport_diagnostics=False):
    if type(detailed_ecm) is not bool or type(pose_transport_diagnostics) is not bool:
        raise ValueError("ECM_SCREEN_FLAG_TYPE")
    if observer.find("detailed_ecm") is not None or observer.find("pose_transport_diagnostics") is not None:
        raise ValueError("ECM_SCREEN_DUPLICATE_CONFIG")
    # Default generates exactly the previous XML. A reduced diagnostic retains
    # the original independent transport tap; no changes to physics or sensors.
    if not detailed_ecm and not pose_transport_diagnostics:
        raise ValueError("ECM_SCREEN_TRANSPORT_REQUIRED")
    if not detailed_ecm:
        ET.SubElement(observer,"detailed_ecm").text="false"
    if pose_transport_diagnostics:
        ET.SubElement(observer,"pose_transport_diagnostics").text="true"

SCREEN_FLAG="SMARTDISH_E_MVP_ECM_SCREEN"
SCREEN_VERDICT="E_MVP_OFF_ECM_SCREEN_COMPLETE_NOT_ACCEPTANCE"

def requested(env, *, mvp_light, ai_off, product, owner, p3, fixture, container):
    value=env.get(SCREEN_FLAG)
    if value is None:
        return False
    if not (value=="1" and mvp_light and ai_off and product and owner is None and not p3 and not fixture and container and
            env.get("SMARTDISH_E_MVP_OFF_BASELINE")=="1" and env.get("SMARTDISH_E_CI_PRODUCT_OFF")=="1" and
            env.get("ROS_DOMAIN_ID")=="198" and env.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST" and
            env.get("CI")=="true" and env.get("GITHUB_ACTIONS")=="true" and
            env.get("GITHUB_REF_NAME")=="feat/smartdish-mvp-runtime-lightweight" and
            not env.get("WSL_DISTRO_NAME") and not any(env.get(k) for k in (
                "SMARTDISH_E_ARCH_LIVE_SHADOW","SMARTDISH_E_ARCH_SAFETY_SHADOW","SMARTDISH_E_CI_SYNTHETIC_L2",
                "SMARTDISH_E_COLD_SLOT","SMARTDISH_E_PERF_PROFILE"))):
        raise ValueError("MVP_ECM_SCREEN_SCOPE")
    return True

COMPACT_FLAG="SMARTDISH_E_MVP_QA_COMPACT"

def compact_requested(env, *, ecm_screen):
    value=env.get(COMPACT_FLAG)
    if value is None:return False
    if value!="1" or ecm_screen is not True:raise ValueError("MVP_QA_COMPACT_SCOPE")
    return True
