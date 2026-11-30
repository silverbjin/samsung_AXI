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
