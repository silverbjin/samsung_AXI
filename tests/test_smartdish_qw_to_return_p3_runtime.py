import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_qw_to_return_p3_runtime as p

class Runtime(unittest.TestCase):
    def test_opt_in(self):
        self.assertIsNone(p.requested({}))
        self.assertEqual(p.requested({"SMARTDISH_QW_P3_PHASE":"NO_GOAL"}),"NO_GOAL")
        with self.assertRaisesRegex(RuntimeError,"MOTION_GATE_NOT_RELEASED"):p.requested({"SMARTDISH_QW_P3_PHASE":"ROUTE"})
    def test_route_request_shape(self):
        env={"SMARTDISH_QW_P3_PHASE":"ROUTE","SMARTDISH_QW_P3_ARM":"A1_EMPTY","SMARTDISH_QW_P3_RELEASE_JOIN":"a"*40}
        self.assertEqual(p.requested(env),"ROUTE")
        with self.assertRaises(RuntimeError):p.requested(env|{"SMARTDISH_QW_P3_RELEASE_JOIN":"bad"})
    def test_route_claim(self):
        pin="a"*40;owner=dict(pin=pin,run_id="run")
        claim=dict(arm="A1_EMPTY",run_id="run",source_sha=pin,scope="ONE_GUI_AI_OFF_DIAGNOSTIC_ARM")
        release=dict(scope="WSL2_GUI_AI_OFF_SIMULATION_DIAGNOSTIC_ONLY",source_sha=pin,
                     ci=dict(conclusion="success",source_sha=pin,artifact_sha_crc="PASS"),
                     reviewer_source_sha=pin,product_acceptance=False,goal_pass=False,owner_acceptance="HOLD")
        ledger=dict(next=dict(task="P3_IDENTICAL_RETURN_ROUTE_EMPTY_LOADED",status="P3_ROUTE_ARM_CLAIMED",claim=claim),
            qw_to_return_payload_physics=dict(p3=dict(route_runtime_release=release,route_admission_v2_local=dict(verdict="DIAGNOSTIC_ROUTE_ENTRY_ELIGIBLE"))))
        self.assertEqual(p.release_claim(ledger,owner,"A1_EMPTY"),claim)
        with self.assertRaisesRegex(RuntimeError,"ROUTE_CLAIM"):p.release_claim(ledger,owner,"B1_LOADED")
        release["ci"]["conclusion"]="failure"
        with self.assertRaisesRegex(RuntimeError,"ROUTE_RELEASE"):p.release_claim(ledger,owner,"A1_EMPTY")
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

    def test_supervisor_lock_fd_policy(self):
        import smartdish_e_product_supervisor as sup
        from unittest.mock import patch
        self.assertEqual(sup.child_pass_fds(False,{}),())
        self.assertEqual(sup.child_pass_fds(True,{}),())
        env={"SMARTDISH_QW_P3_PHASE":"NO_GOAL"}
        with self.assertRaisesRegex(RuntimeError,"P3_SUPERVISOR_OWNER_REQUIRED"):sup.child_pass_fds(False,env)
        with patch.object(p,"verify_lock") as verify:
            self.assertEqual(sup.child_pass_fds(True,env),(7,));verify.assert_called_once()
    @unittest.skipUnless(sys.platform.startswith("linux"),"POSIX flock")
    def test_inherited_lock_and_conflict(self):
        import fcntl,os,subprocess,tempfile
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"lock";path.touch()
            with path.open("rb") as f:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                script="import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);from smartdish_qw_to_return_p3_runtime import verify_lock;verify_lock(Path(sys.argv[2]),int(sys.argv[3]))"
                args=[sys.executable,"-c",script,str(Path(p.__file__).parent),str(path),str(f.fileno())]
                proc=subprocess.run(args,pass_fds=(f.fileno(),),capture_output=True,text=True)
                self.assertEqual(proc.returncode,0,proc.stderr)
                with path.open("rb") as second:
                    with self.assertRaises(BlockingIOError):p.verify_lock(path,second.fileno())

if __name__=="__main__":unittest.main()
