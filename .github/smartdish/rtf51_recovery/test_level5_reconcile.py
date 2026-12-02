import unittest
from level5_reconcile import decide
def r(status="completed",conclusion="success"):return {"status":status,"conclusion":conclusion}
class Route(unittest.TestCase):
    def test_repair(self):self.assertEqual(decide([],[],[],False,False),"DISPATCH_REPAIR")
    def test_repair_drift(self):self.assertEqual(decide([],[],[],True,False),"ACTIVE_BLOCKED_CONTROLLER_DRIFT")
    def test_running(self):self.assertEqual(decide([r("in_progress",None)],[],[],False,False),"WAIT_REPAIR")
    def test_red(self):self.assertEqual(decide([r(conclusion="failure")],[],[],False,False),"ACTIVE_BLOCKED_REPAIR_RED")
    def test_missing_commit(self):self.assertEqual(decide([r()],[],[],False,False),"ACTIVE_BLOCKED_NO_REPAIR_COMMIT")
    def test_verify(self):self.assertEqual(decide([r()],[],[],True,False),"DISPATCH_VERIFY")
    def test_verify_running(self):self.assertEqual(decide([r()],[r("queued",None)],[],True,False),"WAIT_VERIFY")
    def test_unknown_red(self):self.assertEqual(decide([r()],[r(conclusion="failure")],[],True,False),"ACTIVE_BLOCKED_UNREGISTERED_VERIFY_RED")
    def test_integrate(self):self.assertEqual(decide([r()],[r()],[],True,False),"DISPATCH_INTEGRATE")
    def test_integrate_red(self):self.assertEqual(decide([r()],[r()],[r(conclusion="failure")],True,False),"ACTIVE_BLOCKED_INTEGRATE_RED")
    def test_no_commit(self):self.assertEqual(decide([r()],[r()],[r()],True,False),"ACTIVE_BLOCKED_NO_PRODUCT_COMMIT")
    def test_duplicate(self):self.assertEqual(decide([r(),r()],[],[],True,False),"ACTIVE_BLOCKED_DUPLICATE")
    def test_product(self):self.assertEqual(decide([r()],[r()],[r()],True,True),"CHECK_PRODUCT_RECEIPT")
if __name__=="__main__":unittest.main()
