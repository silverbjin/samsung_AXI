import unittest
from watchdog_trigger import route,PROD
class Contract(unittest.TestCase):
    def setUp(self):self.s={"branch":PROD,"motion_authorization":"NONE"}
    def test_completed(self):
        self.s["goal"]={"result":"GOAL_PASS"}
        self.assertEqual(route(self.s,None,[],False),"GOAL_COMPLETE")
    def test_active(self):self.assertEqual(route(self.s,{"status":"in_progress"},[],False),"OWNER_ACTIVE_OR_ABSENT")
    def test_failed(self):
        o={"status":"completed"}
        self.assertEqual(route(self.s,o,[],False),"DISPATCH")
        self.assertEqual(route(self.s,o,[{"status":"completed","conclusion":"failure"}],False),"DISPATCH")
        self.assertEqual(route(self.s,o,[{"status":"completed","conclusion":"failure"}]*2,False),"WATCHDOG_RETRY_BUDGET_EXHAUSTED")
        self.assertEqual(route(self.s,o,[],True),"ALREADY_CLAIMED")
    def test_no_duplicate(self):
        self.assertEqual(route(self.s,{"status":"completed"},[{"status":"queued"}],False),"WATCHDOG_ACTIVE")
    def test_blocked(self):
        self.s["goal"]={"result":"NO_NEW_ADMISSIBLE_REPAIR"}
        self.assertEqual(route(self.s,None,[],False),"EVIDENCE_BLOCKED")
if __name__=="__main__":unittest.main()
