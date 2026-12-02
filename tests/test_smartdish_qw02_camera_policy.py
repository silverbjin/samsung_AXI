import sys,unittest,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw02_camera_policy import *
XML='<sdf version="1.9"><model name="turtlebot3_waffle_pi"><link name="base"><inertial/><collision name="base"/><sensor name="hls_lfcd_lds" type="gpu_lidar"><update_rate>10</update_rate></sensor><sensor name="tb3_imu" type="imu"><update_rate>200</update_rate></sensor><sensor name="camera" type="camera"><update_rate>30</update_rate><topic>camera/image_raw</topic><camera><image><width>640</width><height>480</height></image></camera></sensor><sensor name="smartdish_tray_rgb" type="camera"><update_rate>5</update_rate><topic>/smartdish/tray/image_raw</topic><camera><image><width>640</width><height>480</height></image></camera></sensor></link></model></sdf>'
class Tests(unittest.TestCase):
    def test_product_candidate(self):
        base=ET.fromstring(XML);r=prepare(base,"PRODUCT_CANDIDATE")
        self.assertEqual([x.get("name") for _,x in sensors(r)],["hls_lfcd_lds","tb3_imu","smartdish_tray_rgb"])
        t=one(r,TRAY)[1];self.assertEqual(t.findtext("camera/triggered"),"true");self.assertEqual(t.findtext("camera/trigger_topic"),TRIGGER)
        self.assertEqual(t.findtext("update_rate"),"5")
        self.assertEqual((t.findtext("camera/image/width"),t.findtext("camera/image/height")),("320","280"))
        t.find("camera/image/width").text="640";t.find("camera/image/height").text="480"
        t.find("camera").remove(t.find("camera/triggered"));t.find("camera").remove(t.find("camera/trigger_topic"))
        self.assertEqual(ET.tostring(r),ET.tostring(prepare(base,"FRONT_OFF")))
        self.assertEqual(ET.tostring(base),ET.tostring(ET.fromstring(XML)))
    def test_isolated_factors(self):
        b=ET.fromstring(XML)
        self.assertEqual(one(prepare(b,"TRAY_2HZ"),TRAY)[1].findtext("update_rate"),"2")
        self.assertEqual(len(sensors(prepare(b,"TRAY_OFF"))),3)
        self.assertEqual(one(prepare(b,"TRAY_TRIGGERED"),FRONT)[1].findtext("update_rate"),"30")
    def test_trigger_640_only_changes_trigger_fields(self):
        base=ET.fromstring(XML)
        candidate=prepare(base,"TRAY_TRIGGERED")
        tray=one(candidate,TRAY)[1]
        self.assertEqual((tray.findtext("camera/image/width"),tray.findtext("camera/image/height")),("640","480"))
        self.assertEqual(tray.findtext("update_rate"),"5")
        self.assertEqual(tray.findtext("camera/triggered"),"true")
        self.assertEqual(tray.findtext("camera/trigger_topic"),TRIGGER)
        tray.find("camera").remove(tray.find("camera/triggered"))
        tray.find("camera").remove(tray.find("camera/trigger_topic"))
        self.assertEqual(ET.tostring(candidate),ET.tostring(base))
    def test_product_baseline_read_only(self):
        import tempfile,hashlib
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"robot.sdf"
            path.write_text(XML)
            original=path.read_bytes()
            receipt=verify_product_sensor_baseline(path)
            self.assertEqual(receipt["policy"],"FRONT_RGB_30HZ_RETAINED_V2")
            self.assertEqual(receipt["original_sha256"],hashlib.sha256(original).hexdigest())
            self.assertEqual(receipt["original_sha256"],receipt["candidate_sha256"])
            self.assertEqual(receipt["sensor_names"],[s.get("name") for _,s in sensors(ET.fromstring(original))])
            self.assertEqual(path.read_bytes(),original)
            path.write_bytes(ET.tostring(prepare(ET.fromstring(XML),"FRONT_OFF")))
            with self.assertRaisesRegex(ValueError,"CAMERA_IDENTITY"):
                verify_product_sensor_baseline(path)
            path.write_bytes(ET.tostring(prepare(ET.fromstring(XML),"TRAY_TRIGGERED")))
            with self.assertRaisesRegex(ValueError,"ALREADY_TRIGGERED"):
                verify_product_sensor_baseline(path)
    def test_admission(self):
        for p in ("IDLE","TO_TABLE","TO_RETURN","TO_HOME","WAIT_LOADING","UNLOADING"):
            self.assertFalse(permit_trigger(p,True,True,False))
        for p in ("LOADING","CAPTURING"):
            self.assertTrue(permit_trigger(p,True,True,False))
            for args in ((False,True,False),(True,False,False),(True,True,True)):self.assertFalse(permit_trigger(p,*args))
        b=ET.fromstring(XML);one(b,"hls_lfcd_lds")[1].find("update_rate").text="5"
        with self.assertRaisesRegex(ValueError,"LIDAR"):prepare(b,"PRODUCT_CANDIDATE")
if __name__=="__main__":unittest.main()
