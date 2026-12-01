import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_perf_goal_loop import choose_recipe
class Loop(unittest.TestCase):
    def test_goal(self):self.assertEqual(choose_recipe({"pair_pass":True},[]),"GOAL_PASS")
    def test_resource(self):
        e={"original":{"fault":{"reason":"E_MOVING_SENSOR_OR_GRAPH"}},"resource":{"pressure_some_avg10":40,"recorder_cores":.6,"raw_drop":0,"raw_integrity":"COMPLETE","valid_near_fault_samples":2}}
        self.assertEqual(choose_recipe(e,[]),"RECORDER_PRIORITY")
        self.assertEqual(choose_recipe(e,["RECORDER_PRIORITY"]),"NO_NEW_ADMISSIBLE_REPAIR")
        e["resource"]["raw_drop"]=1;self.assertEqual(choose_recipe(e,[]),"NO_NEW_ADMISSIBLE_REPAIR")
    def test_original_pose(self):
        e={"original":{"fault":{"reason":"E_PENDING_ROBOT_POSE_STALE"}},"pose_wait":{"all_original_predecessors_eligible":True,"missing_successor":True,"max_predecessor_skew_ns":25000000,"source_identity_verified":True}}
        self.assertEqual(choose_recipe(e,[]),"POSE_EARLY_NEAREST")
        self.assertEqual(choose_recipe(e,["POSE_EARLY_NEAREST"]),"NO_NEW_ADMISSIBLE_REPAIR")
        e["pose_wait"]["max_predecessor_skew_ns"]=25000001
        self.assertEqual(choose_recipe(e,[]),"NO_NEW_ADMISSIBLE_REPAIR")
    def test_unknown(self):
        self.assertEqual(choose_recipe({"original":{"fault":{"reason":"ACTUAL_MOVING_CLEARANCE"}}},[]),"NO_NEW_ADMISSIBLE_REPAIR")
if __name__=="__main__":unittest.main()
