import itertools,json,unittest,os
from smartdish_perf_fault_classifier import classify
class TestClassifier(unittest.TestCase):
    def test_matrix(self):
        for graph,scan,odom,sl,ol in itertools.product((True,False),(0.,.299,.3,.301,.8,.801,1.),(0.,.299,.3,.301,.8,1.),(.3,.8),(.3,.8)):
            result=classify(graph,scan,odom,sl,ol)
            expect={"graph_failed":not graph,"scan_stale":scan>sl,"odom_stale":odom>ol}
            self.assertEqual(result,expect)
            self.assertTrue(all(type(v) is bool for v in result.values()))
    def test_original(self):
        with open(os.environ["FAULT_INPUT"]) as f:r=json.load(f)
        x=r["gate_input"]
        result=classify(**x)
        self.assertEqual(result,{"graph_failed":not x["graph_ok"],"scan_stale":x["scan_age_s"]>x["scan_limit_s"],"odom_stale":x["odom_age_s"]>x["odom_limit_s"]})
        self.assertTrue(any(result.values()))
        print("ACTUAL_RED_CLASSIFICATION",json.dumps(result))
if __name__=="__main__":unittest.main()
