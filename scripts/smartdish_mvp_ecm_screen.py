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
