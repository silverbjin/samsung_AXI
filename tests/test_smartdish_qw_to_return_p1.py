import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_qw_to_return_p1 as p
class TestP1(unittest.TestCase):
    def test_baab_effect(self):
        rows=[dict(arm=n,loaded=n.endswith("LOADED"),metric_valid=True,rtf={"native_rtf":v}) for n,v in zip(p.ARMS,[.33,.59,.58,.34])]
        self.assertEqual(p.compare(rows)["decision"],"PAYLOAD_COST_REPRODUCED")
        rows[2]["rtf"]["native_rtf"]=.5
        self.assertEqual(p.compare(rows)["decision"],"HOLD_DRIFT_OR_EFFECT")
    def test_incomplete(self):
        self.assertEqual(p.compare([])["decision"],"HOLD_INCOMPLETE")
    def test_up(self):
        self.assertEqual(p.up((0,0,0,1)),(0,0,1))
    def test_empty_physics_and_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"ticks";q=Path(tmp)/"pairs"
            q.write_text("id1\tid2\tname1\tname2\n7\t127\tfloor::body\twaffle_pi::wheel\n")
            robot=["112","1","2",".01","0","0","0","1"]
            absent=["0","0","0","0","0","0","0","1"]
            header="\t".join(["x"]*38)+"\n"
            def row(t,i):return "\t".join([str(t),str(i),"1000000","28","1","7:127"]+robot+absent*3)+"\n"
            f.write_text(header+row(1000000,1)+row(2000000,2)+"3000000\t3")
            self.assertEqual(p.pose_check(f,q,1000000,2000000,False)["steps"],2)
            with self.assertRaises(ValueError):p.pose_check(f,q,1000000,3000000,False)
if __name__=="__main__":unittest.main()
