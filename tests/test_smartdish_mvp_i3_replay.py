import sys,unittest,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_replay import Ledger,select
class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.raw=b"abcd";h=hashlib.sha256(hashlib.sha256(self.raw).digest()).hexdigest()
        self.t={"/clock":{"count":1,"ordered_payload_digest":h,"type":"rosgraph_msgs/msg/Clock"}}
        self.w={"topics":self.t,"start_ns":1,"end_ns":10}
    def test_exact(self):
        l=Ledger(self.t);l.accept("/clock",self.raw,2)
        self.assertTrue(l.result()["/clock"]["exact"])
        self.assertEqual(select([(1,"/clock",self.t["/clock"]["type"],self.raw,2)],self.w),[("/clock",self.raw,2)])
    def test_missing(self):
        self.assertFalse(Ledger(self.t).result()["/clock"]["exact"])
        with self.assertRaisesRegex(ValueError,"SOURCE_COUNTS_DIGEST"):select([],self.w)
    def test_corrupt(self):
        l=Ledger(self.t);l.accept("/clock",b"bad!",2)
        self.assertFalse(l.result()["/clock"]["exact"])
    def test_extra_and_wrong_topic(self):
        l=Ledger(self.t);l.accept("/clock",self.raw,2)
        with self.assertRaisesRegex(ValueError,"EXTRA"):l.accept("/clock",self.raw,3)
        with self.assertRaisesRegex(ValueError,"TOPIC"):l.accept("/cmd_vel",self.raw,3)
    def test_time_order(self):
        l=Ledger(self.t);l.accept("/clock",self.raw,2)
        with self.assertRaisesRegex(ValueError,"RECEIPT_ORDER"):l.accept("/clock",self.raw,1)
    def test_type(self):
        with self.assertRaisesRegex(ValueError,"REPLAY_TYPE"):select([(1,"/clock","bad",self.raw,2)],self.w)
if __name__=="__main__":unittest.main()
