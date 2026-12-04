import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_ecm_screen import configure_observer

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

if __name__=="__main__":
    unittest.main()
