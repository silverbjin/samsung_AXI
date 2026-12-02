import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_session_shadow import manifest
from smartdish_e_rtf80_spool import MAGIC,encode,sha
from smartdish_e_rtf80_product_spool import finalize
PIN="a"*40;RUN="fixture"
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory();self.root=Path(self.d.name);self.rows=manifest({"/smartdish/a04/contact/c%03d"%i:{} for i in range(28)},False)
        self.p=self.root/"raw.spool";self.receipt=self.root/"native_receipt.json"
    def tearDown(self):self.d.cleanup()
    def make(self,omit=False,wrong=False):
        rows=[x for x in self.rows if x["required"]]
        if omit:rows=rows[1:]
        self.p.write_bytes(MAGIC+b"".join(encode(i+1,"/unknown" if wrong and i==0 else x["topic"],x["type"],b"\x00\x01\x00\x00abc",100+i) for i,x in enumerate(rows)))
        self.r=dict(scope="OWNER_NATIVE_RAW_SPOOL_CANDIDATE",source_sha=PIN,run_id=RUN,motion_authorization="NONE",complete=True,writer_stopped=True,dropped=0,written=len(rows),received=len(rows),queue_high_water=2,spool_sha256=sha(self.p));self.receipt.write_text(json.dumps(self.r))
    def run_final(self,**kw):return finalize(self.root,self.rows,PIN,RUN,child_exit=kw.get("child_exit",0),forced=kw.get("forced",False))
    def test_ok(self):
        self.make();r=self.run_final();self.assertEqual(r["recorder_integrity"],"COMPLETE");self.assertEqual(sha(self.p),self.r["spool_sha256"])
        with self.assertRaises(ValueError):self.run_final()
    def test_missing(self):
        self.make(omit=True)
        with self.assertRaisesRegex(ValueError,"REQUIRED_MISSING"):self.run_final()
    def test_wrong_topic(self):
        self.make(wrong=True)
        with self.assertRaisesRegex(ValueError,"TOPIC_TYPE"):self.run_final()
    def test_child(self):
        self.make()
        with self.assertRaisesRegex(ValueError,"CHILD_EXIT"):self.run_final(forced=True)
    def test_bad_hash(self):
        self.make();self.p.write_bytes(self.p.read_bytes()+b"x")
        with self.assertRaisesRegex(ValueError,"HASH"):self.run_final()
    def test_drop(self):
        self.make();self.r["dropped"]=1;self.receipt.write_text(json.dumps(self.r))
        with self.assertRaisesRegex(ValueError,"INTEGRITY"):self.run_final()
if __name__=="__main__":unittest.main()
