import pathlib,sys,tempfile,unittest,yaml
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_gui_stationary import bridge_config,probe,RECEIVE
class GuiDiagnostic(unittest.TestCase):
    def rows(self):
        names=sorted(RECEIVE)+["/test/"+str(i) for i in range(44-len(RECEIVE))]
        return [dict(ros_topic_name=t,direction="GZ_TO_ROS") for t in names]+[dict(ros_topic_name=t,direction="ROS_TO_GZ") for t in ("/cmd_vel","/smartdish/tray/trigger")]
    def check(self,rows):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"bridge.yaml";p.write_text(yaml.safe_dump(rows));return bridge_config(p)
    def test_rx_only(self):
        rows,removed=self.check(self.rows());self.assertEqual(len(rows),44);self.assertTrue(all(x["direction"]=="GZ_TO_ROS" for x in rows));self.assertEqual(set(removed),{"/cmd_vel","/smartdish/tray/trigger"})
    def test_unknown_outbound_denied(self):
        rows=self.rows();rows[-1]["ros_topic_name"]="/unexpected"
        with self.assertRaisesRegex(RuntimeError,"bridge contract"):self.check(rows)
    def test_missing_sensor_denied(self):
        rows=self.rows();rows[0]["ros_topic_name"]="/missing"
        with self.assertRaisesRegex(RuntimeError,"receiver scope"):self.check(rows)
    def test_probe_raw_clock_scope(self):
        s=probe();self.assertEqual(s.count("U raw_entry=now(CLOCK_MONOTONIC_RAW)"),1)
        self.assertIn("cpu_entry_ns",s);self.assertIn("raw_elapsed_ns",s)
if __name__=="__main__":unittest.main()
