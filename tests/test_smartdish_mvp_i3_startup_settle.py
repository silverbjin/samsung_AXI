import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_replay import startup_settle
class Tests(unittest.TestCase):
    def test_bounded_settle_and_drain(self):
        clock=[0.0];calls=[]
        def sleep(s):
            self.assertGreaterEqual(s,0);self.assertLessEqual(s,.005);clock[0]+=s
        elapsed=startup_settle(lambda:calls.append(clock[0]),lambda:clock[0],sleep)
        self.assertAlmostEqual(elapsed,.25);self.assertGreater(len(calls),1)
    def test_fail_closed(self):
        def fault():raise RuntimeError("ingress fault")
        with self.assertRaisesRegex(RuntimeError,"ingress fault"):startup_settle(fault,lambda:0.,lambda _:None)
if __name__=="__main__":unittest.main()
