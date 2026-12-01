import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_additive_cancel_review import good_old
class T(unittest.TestCase):
    def test_old_guard_never_waived(self):
        a=dict(existing_motion_gate_and_witness_returned=True,graph_ok=True,scan_age_s=.1,odom_age_s=.1,
            graph=dict(cm_active=True,cmd_vel=[dict(name="collision_monitor")],cmd_vel_smoothed=[dict(name="velocity_smoother")],clock=[dict(name="clock")]))
        self.assertTrue(good_old(a))
        self.assertFalse(good_old(a|{"odom_age_s":.301}))
        self.assertFalse(good_old(a|{"existing_motion_gate_and_witness_returned":False}))
        self.assertFalse(good_old(a|{"graph":a["graph"]|{"cm_active":False}}))
        self.assertTrue(good_old(a|{"observed_ns":1_000_000_000},1_100_000_000))
        self.assertFalse(good_old(a|{"observed_ns":1_000_000_000},1_201_000_000))
        self.assertFalse(good_old(a|{"observed_ns":1_000_000_000},999_999_999))
    def test_product_session_reuses_one_graph_snapshot(self):
        import ast
        root=Path(__file__).resolve().parents[1]
        code=ast.parse((root/"scripts/smartdish_e_product_session.py").read_text())
        fn=next(x for x in ast.walk(code) if isinstance(x,ast.FunctionDef) and x.name=="session")
        gate=next(x for x in ast.walk(fn) if isinstance(x,ast.FunctionDef) and x.name=="motion_gate")
        self.assertEqual(sum(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=="graph_snapshot" for x in ast.walk(gate)),1)
        branch=next(x for x in ast.walk(fn) if isinstance(x,ast.If) and ast.unparse(x.test)=="witness.active")
        self.assertFalse(any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id in ("graph_snapshot","graph") for x in ast.walk(branch)))
if __name__=="__main__":unittest.main()
