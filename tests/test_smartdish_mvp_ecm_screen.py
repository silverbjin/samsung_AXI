import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_ecm_screen import configure_observer,requested,SCREEN_FLAG

class ECMScreenTest(unittest.TestCase):
    def test_default_exact_xml(self):
        for transport in (False,True):
            a=ET.Element("plugin")
            expected=ET.Element("plugin")
            if transport:
                ET.SubElement(expected,"pose_transport_diagnostics").text="true"
            configure_observer(a,pose_transport_diagnostics=transport)
            self.assertEqual(ET.tostring(a),ET.tostring(expected))
    def test_screen_keeps_transport(self):
        a=ET.Element("plugin")
        configure_observer(a,detailed_ecm=False,pose_transport_diagnostics=True)
        self.assertEqual(a.findtext("detailed_ecm"),"false")
        self.assertEqual(a.findtext("pose_transport_diagnostics"),"true")
    def test_reject_both_off(self):
        a=ET.Element("plugin")
        with self.assertRaisesRegex(ValueError,"TRANSPORT_REQUIRED"):
            configure_observer(a,detailed_ecm=False)
        self.assertEqual(len(a),0)
    def test_reject_bad_types(self):
        for flag in ("false",0,None):
            a=ET.Element("plugin")
            with self.assertRaisesRegex(ValueError,"FLAG_TYPE"):
                configure_observer(a,detailed_ecm=flag)
            self.assertEqual(len(a),0)
    def test_duplicate(self):
        a=ET.Element("plugin")
        configure_observer(a,pose_transport_diagnostics=True)
        with self.assertRaisesRegex(ValueError,"DUPLICATE"):
            configure_observer(a,detailed_ecm=False,pose_transport_diagnostics=True)

class ECMScreenAdmissionTest(unittest.TestCase):
    def test_explicit_off_scope(self):
        e={SCREEN_FLAG:"1","SMARTDISH_E_MVP_OFF_BASELINE":"1","SMARTDISH_E_CI_PRODUCT_OFF":"1","ROS_DOMAIN_ID":"198","ROS_AUTOMATIC_DISCOVERY_RANGE":"LOCALHOST","CI":"true","GITHUB_ACTIONS":"true","GITHUB_REF_NAME":"feat/smartdish-mvp-runtime-lightweight"}
        k=dict(mvp_light=True,ai_off=True,product=True,owner=None,p3=False,fixture=False,container=True)
        self.assertTrue(requested(e,**k))
        self.assertFalse(requested({},**k))
        for change in (dict(ai_off=False),dict(mvp_light=False),dict(owner={}),dict(p3=True),dict(fixture=True),dict(container=False),dict(product=False)):
            with self.assertRaisesRegex(ValueError,"MVP_ECM_SCREEN_SCOPE"):requested(e,**(k|change))
        for change in ({"SMARTDISH_E_ARCH_SAFETY_SHADOW":"1"},{"SMARTDISH_E_PERF_PROFILE":"ACCEPT"},{"SMARTDISH_E_COLD_SLOT":"1"},{SCREEN_FLAG:"0"},{"ROS_DOMAIN_ID":"197"},{"WSL_DISTRO_NAME":"Ubuntu"}):
            with self.assertRaisesRegex(ValueError,"MVP_ECM_SCREEN_SCOPE"):requested(e|change,**k)

if __name__=="__main__":
    unittest.main()
