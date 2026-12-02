import unittest
from rtf80_watchdog import route,PRODUCT_BASE,CTRL_PIN,PARENT
class Tests(unittest.TestCase):
 def setUp(self):self.g=dict(id="OWNER_OFF_RTF80",status="ACTIVE",target_native_rtf=.8,motion_authorization="NONE",ai_on="HOLD_UNTIL_GOAL_PASS",next="RTF04_PRODUCT_SPOOL_51_TOPIC_QUALIFICATION_AND_RTF05_06_INTEGRATION")
 def test_develop(self):self.assertEqual(route(self.g,PRODUCT_BASE,False,[],[],None),"DISPATCH_DEVELOP")
 def test_claim(self):self.assertEqual(route(self.g,PRODUCT_BASE,True,[],[],None),"CLAIMED_AWAIT_COMMIT_OR_HOLD")
 def test_dispatched(self):self.assertEqual(route(self.g,PRODUCT_BASE,False,[{}],[],None),"DEVELOP_ALREADY_REQUESTED")
 def test_verify(self):
  self.g["next"]="RTF51_ACTUAL_DDS_QUALIFICATION";r=dict(base=PRODUCT_BASE,controller_source=CTRL_PIN,parent_run=PARENT,controller_run=1);d=[dict(id=1,status="completed",conclusion="success")]
  self.assertEqual(route(self.g,"candidate",True,d,[],r),"DISPATCH_VERIFY")
  self.assertEqual(route(self.g,"candidate",True,d,[{}],r),"VERIFY_ALREADY_REQUESTED")
 def test_no_goal_pass(self):
  self.g["status"]="PASS";self.assertEqual(route(self.g,PRODUCT_BASE,False,[],[],None),"STOP_NOT_ACTIVE")
 def test_unknown(self):self.assertEqual(route(self.g,"other",False,[],[],None),"UNREGISTERED_PRODUCT_ACTIVE_HOLD")
if __name__=="__main__":unittest.main()
