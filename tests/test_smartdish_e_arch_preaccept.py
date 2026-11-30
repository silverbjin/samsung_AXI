import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from test_smartdish_e_arch_safety_shadow import snapshot,GEOM,NOW
from smartdish_e_arch_preaccept import PreparedGate,prepared_receipt
from smartdish_e_arch_safety_shadow import ROBOT
T=round(NOW*1e9)
ID=dict(source_sha="a"*40,run_id="fixture",request_id="req",leg="TO_TABLE")
def req(loaded=False):return ID|dict(leg="TO_RETURN" if loaded else "TO_TABLE",loaded_ids=[11,12,13] if loaded else [])
def row(loaded=False):
    d=snapshot(loaded);tf=d["tf_exact"]
    d["graph"].update(contact_publishers={"/contact":1},cm_lease=dict(cm_active=True,cm_response=dict(state=3,error=None,received_s=NOW-.1,rtt_s=.01),cm_pending=None))
    d["input_faults"]={};d["loaded_ids"]=None
    p=dict(now_steady_s=NOW,fault_counts={},current=dict(complete=True,query_sim_ns=tf["query_sim_ns"],tf_exact=tf,edges={k:dict(available=True,transform=v) for k,v in tf.items() if k!="query_sim_ns"}))
    return dict(source_sha=ID["source_sha"],run_id=ID["run_id"],identity=None,health_seq=1,steady_s=NOW,inputs=d,pose_tf=p)
def receipt(loaded=False):return prepared_receipt(req(loaded),row(loaded),GEOM)
def gate(loaded=False):
    g=PreparedGate(ID["source_sha"],ID["run_id"]);assert g.prepare(req(loaded),T-1_000_000);return g
def accept(t,loaded=False,**kw):return req(loaded)|dict(kind="accepted",goal_uuid="b"*32,steady_ns=t)|kw
class TestPreaccept(unittest.TestCase):
    def test_loaded_and_empty_exact(self):
        for loaded in (True,False):
            r=receipt(loaded);self.assertEqual(r["faults"],[],r)
            self.assertNotIn("goal_uuid",r["request"]);self.assertEqual(r["motion_authorization"],"NONE")
            g=gate(loaded);self.assertTrue(g.observe(r,T+1,T+2));self.assertTrue(g.dispatched(T+3))
            self.assertTrue(g.accepted(accept(T+4,loaded),T+5));self.assertEqual(g.decision(T+6)["actual_uuid"],"b"*32)
    def test_no_fake_uuid_or_wrong_load(self):
        for v in (req()|{"goal_uuid":"b"*32},req()|{"loaded_ids":[11,12,13]},req(True)|{"loaded_ids":[11,11,13]}):
            self.assertFalse(PreparedGate(ID["source_sha"],ID["run_id"]).prepare(v,T))
    def test_stale_original_odom_not_renewed(self):
        r=receipt();self.assertLess(r["valid_until_ns"],T+300_000_000)
        g=gate();self.assertFalse(g.observe(r,T+1,r["valid_until_ns"]+1))
        self.assertFalse(g.decision(r["valid_until_ns"]+2)["ready_shadow"])
    def test_pending_accept_fault_keeps_real_late_uuid(self):
        r=receipt();g=gate();self.assertTrue(g.observe(r,T+1,T+2));self.assertTrue(g.dispatched(T+3))
        end=r["valid_until_ns"]+1;self.assertTrue(g.decision(end)["cancel_required"])
        self.assertFalse(g.accepted(accept(end+1),end+2))
        d=g.decision(end+3);self.assertTrue(d["cancel_required"]);self.assertEqual(d["actual_uuid"],"b"*32)
        self.assertEqual(d["motion_authorization"],"NONE")
    def test_wrong_accepted_identity(self):
        g=gate();g.observe(receipt(),T+1,T+2);g.dispatched(T+3)
        self.assertFalse(g.accepted(accept(T+4,request_id="other"),T+5))
        self.assertIsNone(g.decision(T+6)["actual_uuid"])
    def test_missing_exact_pair_and_cm_send_lease(self):
        x=row();x["pose_tf"]["current"]["complete"]=False
        self.assertIn("PREPARE_EXACT_TF",prepared_receipt(req(),x,GEOM)["faults"])
        x=row();x["inputs"]["graph"]["cm_lease"]["cm_response"]["received_s"]=NOW-.81
        self.assertIn("PREPARE_FRESHNESS_OR_CM_SEND_LEASE",prepared_receipt(req(),x,GEOM)["faults"])
    def test_original_contact_and_pose_fault(self):
        x=row();x["inputs"]["input_faults"]={"ARCH_ODOM_INVALID":1}
        x["inputs"]["graph"]["contact_publishers"]={}
        faults=prepared_receipt(req(),x,GEOM)["faults"]
        self.assertIn("PREPARE_INPUT_HEALTH",faults);self.assertIn("PREPARE_CONTACT_GRAPH",faults)
    def test_fault_sticky_and_duplicate(self):
        for changed in (dict(faults=["ODOM_FRESHNESS"]),dict(health_seq=0),dict(loaded_ids=[11,12,13])):
            g=gate();self.assertFalse(g.observe(receipt()|changed,T+1,T+2));self.assertFalse(g.observe(receipt(),T+3,T+4))
        g=gate();r=receipt();g.observe(r,T+1,T+2)
        self.assertFalse(g.observe(r|{"health_seq":2},T+3,T+4))
    def test_no_receipt_no_dispatch(self):
        g=gate();self.assertFalse(g.decision(T)["ready_shadow"]);self.assertFalse(g.dispatched(T+1))
if __name__=="__main__":unittest.main()
