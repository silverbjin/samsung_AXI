import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_perf_goal import select
class Goal(unittest.TestCase):
    def setUp(self):self.p={"recipes":[{"id":"r","when":"e","candidate_sha":"a"*40}]}
    def test_green(self):self.assertEqual(select(self.p,{"pair_pass":True},[]),("GOAL_PASS",None))
    def test_red_to_new_source(self):self.assertEqual(select(self.p,{"eligible_recipe":"e"},[])[0],"DEVELOP")
    def test_no_same_recipe(self):self.assertEqual(select(self.p,{"eligible_recipe":"e"},["r"]),("AUTO_DIAGNOSE",None))
    def test_no_evidence_no_patch(self):self.assertEqual(select(self.p,{},[]),("AUTO_DIAGNOSE",None))
if __name__=="__main__":unittest.main()
