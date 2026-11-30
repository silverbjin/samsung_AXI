import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_preaccept_channel import RequestObservation,CHANNEL
ID=dict(source_sha="a"*40,run_id="1",request_id="r",leg="TO_TABLE")
def ev(kind,seq,t,**kw):return dict(channel=CHANNEL,kind=kind,seq=seq,steady_ns=t,request=ID,loaded_ids=[],**kw)
def receipt(seq,t,end):
    return dict(request=ID,loaded_ids=[],health_seq=seq,steady_ns=t,valid_until_ns=end,faults=[],motion_authorization="NONE")
class T(unittest.TestCase):
    def setup(self):
        p=RequestObservation(ID["source_sha"],ID["run_id"],{},lambda _:None)
        self.assertTrue(p.receive(ev("prepare",1,10),10))
        r=receipt(1,20,100);p.note_sent(r);p.last=r
        newer=receipt(2,40,120);p.note_sent(newer);p.last=newer
        return p,r
    def test_parent_used_older_original_before_child_receives_dispatch(self):
        p,r=self.setup();self.assertTrue(p.receive(ev("dispatched",2,30,receipt_health_seq=1),50))
        self.assertEqual(p.dispatch_receipt,r);self.assertEqual(p.faults,[])
    def test_missing_unknown_or_future_sample_never_valid(self):
        for n in (None,0,2,9):
            p,r=self.setup();self.assertTrue(p.receive(ev("dispatched",2,30,receipt_health_seq=n),50))
            self.assertIn("PREACCEPT_CHANNEL_DISPATCH_UNPROVEN",p.faults);self.assertIsNone(p.dispatch_receipt)
    def test_expired_original_not_replaced_by_newer(self):
        p,r=self.setup();self.assertTrue(p.receive(ev("dispatched",2,101,receipt_health_seq=1),102))
        self.assertIn("PREACCEPT_CHANNEL_DISPATCH_UNPROVEN",p.faults)
    def test_bounded_sent_history(self):
        p,_=self.setup()
        for i in range(3,100):p.note_sent(receipt(i,20+i,100+i))
        self.assertEqual(len(p.sent_receipts),64);self.assertNotIn(1,p.sent_receipts)
if __name__=="__main__":unittest.main()
