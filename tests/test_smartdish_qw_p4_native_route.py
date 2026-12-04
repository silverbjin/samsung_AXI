import unittest
from smartdish_qw_p4_native_owner import route_requested,requested,FACTOR
from smartdish_qw_to_return_p3_runtime import requested as p3_requested
class NativeRoute(unittest.TestCase):
    def test_scopes(self):
        e=dict(SMARTDISH_QW_P4_FACTOR=FACTOR,SMARTDISH_QW_P3_PHASE="ROUTE",SMARTDISH_QW_P3_ARM="B1_LOADED",SMARTDISH_QW_P3_RELEASE_JOIN="a"*40,SMARTDISH_P4_NATIVE_RELEASE="a"*40,SMARTDISH_P4_NATIVE_MODE="B_NATIVE")
        self.assertTrue(route_requested(e));self.assertEqual(p3_requested(e),"ROUTE")
        for k,v in (("SMARTDISH_QW_P3_ARM","B2_LOADED"),("SMARTDISH_QW_P3_PHASE","NO_GOAL"),("SMARTDISH_P4_NATIVE_RELEASE","b"*40),("SMARTDISH_P4_NATIVE_MODE","INVALID")):
            with self.assertRaises(ValueError):requested(e|{k:v})
    def test_stationary(self):
        self.assertEqual(requested(dict(SMARTDISH_QW_P3_PHASE="NO_GOAL",SMARTDISH_P4_NATIVE_MODE="A_PYTHON",SMARTDISH_P4_NATIVE_RELEASE="a"*40)),"A_PYTHON")
        self.assertIsNone(requested({}))
