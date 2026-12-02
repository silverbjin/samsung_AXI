import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_qw_to_return_p3_runtime as p

class Runtime(unittest.TestCase):
    def test_opt_in(self):
        self.assertIsNone(p.requested({}))
        self.assertEqual(p.requested({"SMARTDISH_QW_P3_PHASE":"NO_GOAL"}),"NO_GOAL")
        with self.assertRaisesRegex(RuntimeError,"MOTION_GATE_NOT_RELEASED"):p.requested({"SMARTDISH_QW_P3_PHASE":"ROUTE"})
    def test_no_goal_arm_conflict(self):
        with self.assertRaisesRegex(RuntimeError,"NO_GOAL_ARM_CONFLICT"):p.requested({"SMARTDISH_QW_P3_PHASE":"NO_GOAL","SMARTDISH_QW_P3_ARM":"B1_LOADED"})
    def test_scope(self):
        env={"SMARTDISH_QW_P3_PHASE":"NO_GOAL","SMARTDISH_E_MODEL_MODE":"off","SMARTDISH_E_QW02_RVIZ_FPS":"10","SMARTDISH_E_PERF_PROFILE":"ACCEPT"}
        env.update(dict.fromkeys(("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER","SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT","SMARTDISH_E_RTF05_OFFLINE_TF","SMARTDISH_E_RTF06_TF_INGRESS","SMARTDISH_E_RTF07_PASSIVE_RVIZ","SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE"),"1"))
        owner=dict(off=True,fixture=False,checkpoint=None)
        self.assertTrue(p.validate_scope(env,owner,True))
        with self.assertRaisesRegex(RuntimeError,"OFF_ONLY"):p.validate_scope(env,owner,False)
        env["SMARTDISH_E_RTF06_TF_INGRESS"]="0"
        with self.assertRaisesRegex(RuntimeError,"OBSERVATION_CONTRACT"):p.validate_scope(env,owner,True)
    def test_live_guard(self):
        graph=dict(cmd_vel=["collision_monitor"],cmd_vel_smoothed=["velocity_smoother"],clock_count=1)
        cm=dict(cm_active=True,cm_age_s=.4);ages=dict(scan=.2,odom=.1,clock=.1)
        self.assertTrue(p.guard_inputs(graph,cm,ages,send=True,stopped=True))
        for k in ages:
            bad=ages|{k:9}
            with self.assertRaisesRegex(RuntimeError,"SENSOR_STALE"):p.guard_inputs(graph,cm,bad)
        with self.assertRaisesRegex(RuntimeError,"SAFETY_CHAIN"):p.guard_inputs(graph|{"cmd_vel":["bypass"]},cm,ages)
        with self.assertRaisesRegex(RuntimeError,"SEND_STOP_OR_CM"):p.guard_inputs(graph,cm,ages,send=True,stopped=False)
    def leg(self,s,i):
        leg,dest=p.LEGS[i];uid=f"{i+1:032x}";s.authorize(leg,dest);s.accepted(leg,uid)
        s.terminal(dict(leg=leg,goal_uuid=uid,result="SUCCEEDED",terminal_status="SUCCEEDED",stop_verified=True))
    def test_empty_route(self):
        s=p.RouteSequence("A1_EMPTY")
        for i in range(3):self.leg(s,i)
        self.assertTrue(s.complete())
    def test_loaded_route(self):
        s=p.RouteSequence("B1_LOADED");self.leg(s,0)
        with self.assertRaisesRegex(RuntimeError,"PAYLOAD_BEFORE_RETURN"):s.authorize(*p.LEGS[1])
        s.transfer("LOAD",dict(status="ACK",entity_ids=[1,2,3],tray_count=3));self.leg(s,1)
        s.transfer("UNLOAD",dict(status="ACK",entity_ids=[1,2,3],tray_count=0));self.leg(s,2)
        self.assertTrue(s.complete())
    def test_order_uuid_stop_and_fail(self):
        s=p.RouteSequence("B2_LOADED")
        with self.assertRaisesRegex(RuntimeError,"LEG_ORDER"):s.authorize(*p.LEGS[1])
        s.authorize(*p.LEGS[0]);uid="a"*32;s.accepted("TO_TABLE",uid)
        with self.assertRaisesRegex(RuntimeError,"TERMINAL_STOP"):s.terminal(dict(leg="TO_TABLE",goal_uuid="b"*32,result="SUCCEEDED",terminal_status="SUCCEEDED",stop_verified=True))
        s.fail();self.assertFalse(s.complete())
    def test_empty_no_transfer(self):
        s=p.RouteSequence("A2_EMPTY");self.leg(s,0)
        with self.assertRaisesRegex(RuntimeError,"TRANSFER_ACK"):s.transfer("LOAD",dict(status="ACK",entity_ids=[1,2,3],tray_count=3))

if __name__=="__main__":unittest.main()
