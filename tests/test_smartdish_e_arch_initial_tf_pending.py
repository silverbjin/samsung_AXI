import unittest
from copy import deepcopy
from test_smartdish_e_arch_preaccept import row,req,GEOM,T,ID,gate,receipt
from smartdish_e_arch_preaccept import prepared_receipt,initial_tf_pending,INITIAL_TF_PENDING
from smartdish_e_arch_preaccept_channel import RequestObservation,CHANNEL
def missing():
    x=row();c=x["pose_tf"]["current"];c["complete"]=False;c["tf_exact"]=None;x["inputs"]["tf_exact"]=None
    for n in ("odom_to_base","map_to_base"):c["edges"][n]=dict(available=False,transform=None,reason="ExtrapolationException")
    x["inputs"]["odom_twist"]["linear"]=[0.,0.,0.];x["inputs"]["odom_twist"]["angular"]=[0.,0.,0.]
    x["verdict"]=dict(checks=dict(ACTUAL_MOVING_REGISTRATION=dict(status="MISSING")))
    return x
def child():
    c=RequestObservation(ID["source_sha"],ID["run_id"],GEOM,lambda _:None)
    assert c.receive(dict(channel=CHANNEL,kind="prepare",seq=1,steady_ns=T-1_000_000,request=ID,loaded_ids=[]),T-1_000_000)
    return c
class TInitial(unittest.TestCase):
    def test_wait_then_new_exact(self):
        c=child();x=missing();v=c.sample(x);self.assertEqual(v["readiness_pending"],INITIAL_TF_PENDING);self.assertEqual(v["faults"],[])
        g=gate();self.assertFalse(g.observe(v,T+1,T+2));self.assertIsNone(g.fault);self.assertFalse(g.decision(T+3)["ready_shadow"])
        x=row();x["steady_s"]+=.001;x["pose_tf"]["now_steady_s"]=x["steady_s"];x["health_seq"]=2
        v=c.sample(x);self.assertEqual(v["readiness_pending"],[]);self.assertTrue(g.observe(v,T+1_000_001,T+1_000_002));self.assertTrue(g.dispatched(T+1_000_003))
    def test_no_send_from_pending(self):
        c=child();v=c.sample(missing());c.note_sent(v)
        self.assertTrue(c.receive(dict(channel=CHANNEL,kind="dispatched",seq=2,steady_ns=T+1,request=ID,loaded_ids=[],receipt_health_seq=1),T+2))
        self.assertIn("PREACCEPT_CHANNEL_DISPATCH_UNPROVEN",c.faults)
        g=gate();g.observe(v,T+1,T+2);self.assertFalse(g.dispatched(T+3))
    def test_missing_after_valid_sticky(self):
        c=child();c.sample(row());x=missing();x["health_seq"]=2
        v=c.sample(x);self.assertEqual(v["readiness_pending"],[]);self.assertIn("ACTUAL_MOVING_REGISTRATION",v["faults"])
    def test_actual_risk_and_wrong_edge_not_pending(self):
        for change in ("moving","contact","wrong_edge","bad_registration"):
            x=missing()
            if change=="moving":x["inputs"]["odom_twist"]["linear"]=[.1,0.,0.]
            if change=="contact":x["inputs"]["contact"]["fault"]="CONTACT_UNEXPECTED"
            if change=="wrong_edge":x["pose_tf"]["current"]["edges"]["odom_to_base"]["reason"]="EXACT_HEADER_MISMATCH"
            if change=="bad_registration":x["verdict"]["checks"]["ACTUAL_MOVING_REGISTRATION"]["status"]="FAIL"
            self.assertFalse(initial_tf_pending(x,prepared_receipt(req(),x,GEOM)),change)
            self.assertTrue(child().sample(x)["faults"])
    def test_pending_after_dispatch_and_replayed_sample(self):
        c=child();v=c.sample(missing());g=gate();g.observe(v,T+1,T+2);g.observe(v|{"health_seq":2},T+3,T+4);self.assertIsNotNone(g.fault)
        g=gate();g.observe(receipt(),T+1,T+2);g.dispatched(T+3)
        v=v|dict(health_seq=2,steady_ns=T+4)
        self.assertFalse(g.observe(v,T+5,T+6));self.assertTrue(g.decision(T+7)["cancel_required"])
if __name__=="__main__":unittest.main()
