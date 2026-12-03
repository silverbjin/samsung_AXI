import sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_robot")]
import smartdish_qw_to_return_p3_runtime as runtime
from smartdish_e_arch_safety_inputs import LiveSafetyInputs, SafetyInputState
from smartdish_e_arch_identity_channel import IdentityInbox

class Contract(unittest.TestCase):
    def setup_scope(self,arm="A1_EMPTY"):
        env=dict(SMARTDISH_QW_P3_PHASE="ROUTE",SMARTDISH_QW_P3_ARM=arm,SMARTDISH_QW_P3_RELEASE_JOIN="b"*40)
        obs=dict(mode="off",motion_authorization="NONE",source_sha="a"*40,run_id="run")
        release=dict(source_sha="a"*40,run_id="run",arm=arm,claim=dict(id="claim"),release_join="b"*40)
        cfg=dict(source_sha="a"*40,run_id="run",p3_release=release)
        return cfg,env,obs,release
    def verify(self,cfg,env,obs,**kw):
        return runtime.verify_observer_release(cfg,env,obs,owner=kw.get("owner",True),nominal=kw.get("nominal",True),preaccept=kw.get("preaccept",False))
    def test_scope_verified(self):
        for arm in runtime.ARMS:
            c,e,o,r=self.setup_scope(arm)
            with patch.object(runtime,"validate_scope") as validate,patch.object(runtime,"verify_route_release",return_value=r) as verify:
                self.assertEqual(self.verify(c,e,o),arm)
                validate.assert_called_once();verify.assert_called_once()
    def test_no_route_no_override(self):
        self.assertIsNone(self.verify({}, {}, None,owner=False))
        c,e,o,r=self.setup_scope()
        with self.assertRaisesRegex(RuntimeError,"OBSERVER_UNEXPECTED_RELEASE"):self.verify(c,{},o)
    def test_forged_or_mismatched_release(self):
        c,e,o,r=self.setup_scope()
        with patch.object(runtime,"validate_scope"),patch.object(runtime,"verify_route_release",return_value=r):
            for bad in ({},dict(r,arm="A2_EMPTY"),dict(r,source_sha="c"*40),dict(r,run_id="other"),dict(r,claim=dict(id="wrong"))):
                with self.assertRaisesRegex(RuntimeError,"OBSERVER_RELEASE_MISMATCH"):self.verify(dict(c,p3_release=bad),e,o)
            for bad in (dict(o,mode="private"),dict(o,motion_authorization="YES"),dict(o,source_sha="c"*40),dict(o,run_id="other")):
                with self.assertRaises(RuntimeError):self.verify(c,e,bad)
            for kw in (dict(owner=False),dict(nominal=False),dict(preaccept=True)):
                with self.assertRaises(RuntimeError):self.verify(c,e,o,**kw)
    def test_real_admission_rejection_propagates(self):
        c,e,o,r=self.setup_scope()
        with patch.object(runtime,"validate_scope"),patch.object(runtime,"verify_route_release",side_effect=RuntimeError("P3_RUNTIME_ROUTE_CLAIM")):
            with self.assertRaisesRegex(RuntimeError,"ROUTE_CLAIM"):self.verify(c,e,o)
    def inputs(self,arm):
        x=LiveSafetyInputs.__new__(LiveSafetyInputs)
        x.source_sha="a"*40;x.run_id="run";x.identity=None;x.closed=set();x.identity_fault=None
        x.state=SafetyInputState();x.retry_original_pairs=False;x.p3_arm=arm
        return x
    def events(self,counts):
        seq=0
        for i,(leg,ids) in enumerate(zip(("TO_TABLE","TO_RETURN","TO_HOME"),counts)):
            for kind in ("accepted","terminal","stop_verified"):
                seq+=1
                e=dict(source_sha="a"*40,run_id="run",request_id="request",leg=leg,goal_uuid=f"{i+1:032x}",seq=seq,kind=kind,steady_ns=seq)
                if kind=="accepted":e["loaded_ids"]=ids
                else:e["terminal_status"]="SUCCEEDED"
                yield e
    def test_actual_bind_nine_events_per_arm(self):
        for arm in (None,*runtime.ARMS):
            x=self.inputs(arm);inbox=IdentityInbox(x.source_sha,x.run_id,x.bind,x.close_goal)
            counts=[[],[] if arm in ("A1_EMPTY","A2_EMPTY") else [1,2,3],[]]
            for e in self.events(counts):
                self.assertTrue(inbox.receive(e,e["steady_ns"]), (arm,e,inbox.fault))
                if e["kind"]=="accepted":self.assertTrue(x.state.active);self.assertIsNotNone(x.registration)
            self.assertEqual(inbox.seq,9);self.assertIsNone(inbox.fault);self.assertIsNone(inbox.active);self.assertFalse(x.state.active)
    def test_original_failure_and_bad_ids_still_fail(self):
        for arm,ids in ((None,[]),("B1_LOADED",[]),("A1_EMPTY",[1,2,3]),("B2_LOADED",[1,1,2]),("B1_LOADED",[1,2,0]),("B1_LOADED",[1,2]),("A2_EMPTY",[True,2,3])):
            x=self.inputs(arm);inbox=IdentityInbox(x.source_sha,x.run_id,x.bind,x.close_goal)
            events=list(self.events([[],ids,[]]))
            for e in events[:3]:self.assertTrue(inbox.receive(e,e["steady_ns"]))
            self.assertFalse(inbox.receive(events[3],events[3]["steady_ns"]))
            self.assertEqual(inbox.fault,"ARCH_CHANNEL_BIND_REJECTED")
            self.assertFalse(inbox.receive(events[4],events[4]["steady_ns"]))
    def test_wrong_run_pin_and_reused_goal(self):
        for k,val in (("source_sha","c"*40),("run_id","bad")):
            x=self.inputs("A1_EMPTY");e=next(self.events([[],[],[]]));e[k]=val
            self.assertFalse(x.bind(e,[]))
        x=self.inputs("A1_EMPTY");e=next(self.events([[],[],[]]));self.assertTrue(x.bind(e,[]))
        self.assertTrue(x.close_goal(x.identity));self.assertFalse(x.bind(e,[]))
if __name__=="__main__":unittest.main()
