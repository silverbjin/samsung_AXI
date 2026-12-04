"""Bounded G01 Pose candidate: unchanged safety limits and existing legacy scope."""
import ast,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_product_pose_window import PoseWindow,MAX_GAP_NS,MAX_AGE_S
class TestMvpPoseCandidate(unittest.TestCase):
    def test_existing_guard_limits(self):
        self.assertEqual(MAX_GAP_NS,250_000_000);self.assertEqual(MAX_AGE_S,.5)
        q=PoseWindow("waffle_pi")
        for i in range(7):q.push(dict(name="waffle_pi",sim_ns=(i+1)*50_000_000,steady_s=1.0))
        self.assertEqual(q.capacity,32)
        with self.assertRaisesRegex(RuntimeError,"E_POSE_PENDING_GAP"):q.guard_wait()
        with self.assertRaisesRegex(RuntimeError,"E_PENDING_ROBOT_POSE_STALE"):q.guard_age(1.50001)
    def test_isolated_only_after_mvp_admission(self):
        tree=ast.parse((ROOT/"scripts/smartdish_a04_no_goal.py").read_text())
        matches=[n for n in ast.walk(tree) if isinstance(n,ast.If) and isinstance(n.test,ast.Name) and n.test.id=="mvp_light" and any(isinstance(v,ast.Call) and isinstance(v.func,ast.Name) and v.func.id=="IsolatedTFIngress" for v in ast.walk(n))]
        self.assertEqual(len(matches),1)
        branch=matches[0]
        self.assertEqual(len(branch.orelse),1)
        self.assertIn("TransformListener(buffer, node, spin_thread=False)",ast.unparse(branch.orelse[0]))
        self.assertIn("state['_tf_check'] = lambda: check(tf_ingress)",ast.unparse(branch))
    def test_exact_stamp_path_unchanged(self):
        s=(ROOT/"scripts/smartdish_a04_motion.py").read_text()
        self.assertIn('query=Time(nanoseconds=robot["sim_ns"])',s)
        self.assertIn('self.pending_poses.guard_wait();return',s)
        self.assertIn('self.pending_poses.consume(robot,dishes)',s)
        self.assertIn('self.buffer.can_transform("map","base_footprint",query)',s)
        self.assertIn('self.buffer.lookup_transform("odom","base_footprint",query)',s)
        self.assertIn('self.buffer.lookup_transform("map","odom",query)',s)
if __name__=="__main__":unittest.main()
