import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_gazebo_teardown import evaluate,gate
class Tests(unittest.TestCase):
    def fixture(self):
        return dict(launch_child_review=dict(**{"pass":False},faults=["CRASH_OR_KILL:[gazebo-3] Segmentation fault (core dumped)"],children={"gazebo-3":dict(exit=-2,signals=["SIGINT"])}),quiescence=dict(paused=True,clock_quiescent=True),launch_writer_shutdown=dict(all_writers_exited=True,remaining=[]),cleanup=dict(exit=0,forced=False),lifecycle_shutdown={str(i):"ACK" for i in range(3)},moving=dict(nav_quiescent=True))
    def test_waive(self):
        e=self.fixture();self.assertTrue(gate(e,True));self.assertFalse(e["launch_child_review"]["pass"])
    def test_legacy(self):self.assertFalse(gate(self.fixture()))
    def test_startup(self):
        e=self.fixture();e["launch_child_review"]["children"]["gazebo-3"]["signals"]=[]
        self.assertFalse(evaluate(e)["pass_gate"])
    def test_residual(self):
        e=self.fixture();e["launch_writer_shutdown"]["remaining"]=[1]
        self.assertFalse(evaluate(e)["pass_gate"])
    def test_force(self):
        e=self.fixture();e["cleanup"]["forced"]=True
        self.assertFalse(evaluate(e)["pass_gate"])
    def test_non_gazebo(self):
        e=self.fixture();e["launch_child_review"]["faults"].append("UNEXPECTED_EXIT:controller_server-13:1")
        self.assertFalse(evaluate(e)["pass_gate"])
    def test_missing_ack(self):
        e=self.fixture();e["lifecycle_shutdown"].pop("1")
        self.assertFalse(evaluate(e)["pass_gate"])
    def test_clean(self):
        e=self.fixture();e["launch_child_review"].update({"pass":True,"faults":[]})
        self.assertTrue(evaluate(e)["pass_gate"])
if __name__=="__main__":unittest.main()
