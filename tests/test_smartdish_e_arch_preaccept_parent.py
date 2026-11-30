import json,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_preaccept_parent import PreacceptParent,CHANNEL
from smartdish_e_arch_identity_channel import pair,send,HeartbeatReceiver
SRC="a"*40;RUN="1";REQ=dict(request_id="r",leg="TO_TABLE");T=1_000_000_000
class TParent(unittest.TestCase):
    def setup(self,cap=64):
        t=[T];events=[];p=PreacceptParent(SRC,RUN,events.append,clock=lambda:t[0],capacity=cap)
        self.assertTrue(p.begin(REQ,[]));return p,t,events
    def row(self,seq=1,t=T+1,**kw):
        return dict(channel=CHANNEL,request=dict(source_sha=SRC,run_id=RUN,**REQ),loaded_ids=[],health_seq=seq,
            steady_ns=t,valid_until_ns=t+200_000_000,faults=[],motion_authorization="NONE",existing_live_guard="UNCHANGED")|kw
    def offer(self,p,t,row=None):
        r=row or self.row();t[0]=max(t[0],r["steady_ns"]+2);p.offer(dict(row=r,received_ns=r["steady_ns"]+1))
    def test_dispatch_exact_original(self):
        p,t,events=self.setup();self.offer(p,t);self.assertTrue(p.dispatch());self.assertTrue(p.sent())
        self.assertEqual(events[-1]["receipt_health_seq"],1);self.assertEqual(p.dispatches[0]["selected"]["steady_ns"],T+1)
    def test_expiry_after_send_keeps_late_actual_uuid(self):
        p,t,_=self.setup();self.offer(p,t);p.dispatch();t[0]=T+250_000_000
        self.assertTrue(p.poll()["cancel_required"])
        e=dict(source_sha=SRC,run_id=RUN,**REQ,goal_uuid="b"*32,kind="accepted",loaded_ids=[],steady_ns=t[0])
        self.assertFalse(p.nav_event(e));self.assertEqual(p.gate.actual["goal_uuid"],e["goal_uuid"])
    def test_overflow_and_wrong_request(self):
        p,t,_=self.setup(1);self.offer(p,t);self.offer(p,t,self.row(2,T+2))
        self.assertEqual(p.poll()["fault"]["reason"],"PREPARE_PARENT_QUEUE_OVERFLOW")
        p,t,_=self.setup();self.offer(p,t,self.row(request=dict(source_sha=SRC,run_id=RUN,request_id="other",leg="TO_TABLE")))
        self.assertIsNotNone(p.poll()["fault"])
    def test_trailing_fault_not_ignored(self):
        p,t,_=self.setup();self.offer(p,t);p.dispatch()
        e=dict(source_sha=SRC,run_id=RUN,**REQ,goal_uuid="b"*32,kind="accepted",loaded_ids=[],steady_ns=t[0])
        self.assertTrue(p.nav_event(e));self.offer(p,t,self.row(2,T+10,faults=["CONTACT_OBSERVATION"]))
        self.assertEqual(p.poll()["fault"]["reason"],"PREPARE_PARENT_TRAILING_FAULT")
    def test_actual_dispatch_identity_checked(self):
        p,t,_=self.setup();self.offer(p,t)
        self.assertFalse(p.dispatch(REQ|{"request_id":"other"},[]))
        self.assertEqual(p.gate.fault["reason"],"PREPARE_PARENT_DISPATCH_ID")
    def test_post_accept_queued_receipt_never_renews_expired_original(self):
        p,t,_=self.setup();self.offer(p,t);self.assertTrue(p.dispatch(REQ,[]))
        t[0]=T+250_000_000
        self.offer(p,t,self.row(2,T+240_000_000))
        e=dict(source_sha=SRC,run_id=RUN,**REQ,goal_uuid="b"*32,kind="accepted",loaded_ids=[],steady_ns=t[0])
        self.assertFalse(p.nav_event(e))
        self.assertEqual(p.handoffs[0]["selected_at_accept"]["row"]["health_seq"],1)
        self.assertEqual(p.gate.fault["reason"],"PREPARE_PENDING_ACCEPT_OBSERVATION_EXPIRED")
        self.assertEqual(p.gate.actual["goal_uuid"],e["goal_uuid"])
    def failure(self,p,**kw):
        return p.withdraw_failed("CONTACT_OBSERVATION",**(dict(nav_active=False,nav_locked=True,transfer_locked=True,
            deferred_pending=False,nav_quiescent=True,goal_count=2)|kw))
    def test_failed_undispatched_withdraw_preserves_first_fault(self):
        p,t,events=self.setup();self.offer(p,t,self.row(faults=["CONTACT_OBSERVATION"]))
        first=p.poll()["fault"];self.assertTrue(self.failure(p))
        self.assertEqual(p.gate.phase,"IDLE");self.assertEqual(p.gate.fault,first);self.assertIsNone(p.gate.actual)
        self.assertEqual(events[-1]["kind"],"withdraw");self.assertNotIn("goal_uuid",events[-1])
        self.assertEqual(events[-1]["failure_closure"]["first_parent_fault"],first)
        self.assertTrue(p.withdrawals[-1]["transport_sent"]);self.assertFalse(p.begin(REQ,[]))
    def test_failed_withdraw_requires_no_send_and_locks(self):
        for change in (dict(nav_active=True),dict(nav_locked=False),dict(transfer_locked=False),dict(deferred_pending=True)):
            p,t,events=self.setup();self.assertFalse(self.failure(p,**change));self.assertEqual(len(events),1)
            self.assertEqual(p.gate.phase,"PREPARED")
        p,t,events=self.setup();self.offer(p,t);self.assertTrue(p.dispatch())
        self.assertFalse(self.failure(p));self.assertEqual(p.gate.phase,"DISPATCHED");self.assertEqual(len(events),2)
    def test_withdraw_transport_failure_stays_open(self):
        p,t,events=self.setup()
        def fail(_):raise OSError("fixture send loss")
        p.send=fail;self.assertFalse(self.failure(p));self.assertEqual(p.gate.phase,"PREPARED")
        self.assertFalse(p.withdrawals[-1]["transport_sent"]);self.assertFalse(p.closed)
    def test_unverified_stop_not_fabricated(self):
        p,t,events=self.setup();self.assertTrue(self.failure(p,nav_quiescent=False))
        self.assertFalse(events[-1]["failure_closure"]["nav_quiescent"])
        self.assertEqual(events[-1]["failure_closure"]["scope"],"ABORTED_UNDISPATCHED_REQUEST_NOT_STOP_ACK")
    def test_receiver_demux_actual_socket(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=pair();pre=[];health=[];r=HeartbeatReceiver(a,d,SRC,RUN,offer=health.append,prepare_offer=pre.append)
            try:
                send(b,self.row(t=time.monotonic_ns()))
                send(b,dict(source_sha=SRC,run_id=RUN,identity=dict(source_sha=SRC,run_id=RUN,**REQ,goal_uuid="b"*32),
                    health_seq=2,steady_ns=time.monotonic_ns(),motion_authorization="NONE"))
                end=time.monotonic()+2
                while time.monotonic()<end and (len(pre)!=1 or len(health)!=1):time.sleep(.01)
                result=r.close();self.assertIsNone(result["error"]);self.assertEqual(result["prepare_count"],1);self.assertEqual(result["count"],1)
                self.assertEqual(len(pre),1);self.assertEqual(len(health),1)
            finally:a.close();b.close()
if __name__=="__main__":unittest.main()
