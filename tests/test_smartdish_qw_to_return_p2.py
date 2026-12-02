import unittest
from smartdish_qw_to_return_p2 import CONFIG, BLOCKS, compare_block, marker

class TestP2(unittest.TestCase):
    def test_single_variable_per_block(self):
        for label, order in BLOCKS:
            self.assertEqual((len(set(order)),len(order)),(2,4))
            a,b=map(CONFIG.get,order[:2])
            self.assertEqual(sum(x!=y for x,y in zip(a,b)),1)

    def test_hold_on_drift_or_incomplete(self):
        names=BLOCKS[0][1]
        def rows(values):
            return [dict(arm=n,metric_valid=True,rtf={"native_rtf":r}) for n,r in zip(names,values)]
        self.assertEqual(compare_block(names,rows([.8,.8,.8,.8]))["decision"],"SUBTHRESHOLD")
        self.assertEqual(compare_block(names,rows([.6,.8,.8,.6]))["decision"],"DIRECTIONAL_EFFECT")
        self.assertEqual(compare_block(names,rows([.6,.8,.8,.7]))["decision"],"HOLD_REPEAT_DRIFT")
        self.assertEqual(compare_block(names,rows([.6,.8]))["decision"],"HOLD_INCOMPLETE")

    def test_marker_is_diagnostic_only(self):
        r=marker("a"*40,[])
        self.assertIs(r["product_acceptance"],False)
        self.assertEqual(r["motion_authorization"],"NONE")
        self.assertEqual(r["status"],"RUNNING")
