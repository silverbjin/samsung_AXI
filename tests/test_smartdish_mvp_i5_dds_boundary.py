"""D01 bounded graph snapshot unit tests."""
import sys,unittest,tempfile,json
from pathlib import Path
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_mvp_i5_dds_boundary import ProductDDSBoundary,TOPICS
class TestBoundary(unittest.TestCase):
    def test_graph_snapshot_is_bounded_and_not_authority(self):
        q=NS(history=NS(name="KEEP_LAST"),depth=5,reliability=NS(name="BEST_EFFORT"))
        e=NS(node_name="bridge",node_namespace="/",topic_type="nav_msgs/msg/Odometry",endpoint_gid=[1,2],qos_profile=q)
        class Node:
            def get_publishers_info_by_topic(self,t):return [e]
            def get_subscriptions_info_by_topic(self,t):return [e]
        with tempfile.TemporaryDirectory() as d:
            p=ProductDDSBoundary(Node(),NS(sub=NS(get_publisher_count=lambda:1)),d,"a"*40,"run")
            for i in range(4):p.capture(str(i))
            out=p.close()
            self.assertEqual(len(out["snapshots"]),3);self.assertFalse(out["product_acceptance"])
            self.assertEqual(set(out["snapshots"][0]["topics"]),set(TOPICS))
            self.assertEqual(out["snapshots"][0]["topics"]["/odom"]["publishers"][0]["gid"],"0102")
            self.assertEqual(out["snapshots"][0]["stop_odom_matched_count"],1)
            self.assertEqual(json.loads((Path(d)/"i5_dds_boundary.json").read_text()),out)
    def test_probe_error_is_evidence_not_safety_override(self):
        with tempfile.TemporaryDirectory() as d:
            p=ProductDDSBoundary(object(),None,d,"a"*40,"run")
            p.capture("INIT");self.assertIn("error",p.close()["snapshots"][0])
if __name__=="__main__":unittest.main()
