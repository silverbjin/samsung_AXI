import hashlib,io,json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_rtf04_owner_native import requested,split_spool,join_parts,clean_children,FLAG
class Custody(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.raw=self.root/"raw";self.raw.mkdir()
        self.data=b"SDRTF01\n"+bytes(range(255))*5;self.h=hashlib.sha256(self.data).hexdigest();(self.raw/"raw.spool").write_bytes(self.data)
    def tearDown(self):self.tmp.cleanup()
    def test_split_exact(self):
        m=split_spool(self.raw,self.h,chunk=128);out=io.BytesIO();join_parts(self.raw,self.h,out)
        self.assertEqual(out.getvalue(),self.data);self.assertFalse((self.raw/"raw.spool").exists());self.assertGreater(len(m["pieces"]),1)
    def test_bad_source_preserved(self):
        with self.assertRaises(ValueError):split_spool(self.raw,"a"*64,chunk=128)
        self.assertEqual((self.raw/"raw.spool").read_bytes(),self.data)
    def test_corruption(self):
        split_spool(self.raw,self.h,chunk=128);p=self.raw/"spool_parts/part-0000.bin";p.write_bytes(b"x"*128)
        with self.assertRaisesRegex(ValueError,"PART_HASH"):join_parts(self.raw,self.h,io.BytesIO())
    def test_missing_piece(self):
        split_spool(self.raw,self.h,chunk=128);(self.raw/"spool_parts/part-0000.bin").unlink()
        with self.assertRaisesRegex(ValueError,"PARTS_SET"):join_parts(self.raw,self.h,io.BytesIO())
    def test_flag(self):
        self.assertFalse(requested({}));self.assertTrue(requested({FLAG:"1"}))
        with self.assertRaises(ValueError):requested({FLAG:"yes"})
    def test_unclean_supervisor(self):
        a=self.root/"session/architecture_shadow";a.mkdir(parents=True)
        p=dict(source_sha="a"*40,run_id="r",motion_authorization="NONE",errors=[],children={k:dict(early_exit=None,forced=False,exit=0) for k in ("recorder","tf")})
        (a/"processes.json").write_text(json.dumps(p));s=dict(process_exit=0,reason=None,cleanup=dict(clean=True,remaining=[]))
        (self.root/"supervisor.json").write_text(json.dumps(s));clean_children(self.root,"a"*40,"r")
        s["cleanup"]["clean"]=False;(self.root/"supervisor.json").write_text(json.dumps(s))
        with self.assertRaisesRegex(ValueError,"SUPERVISOR_CLEAN"):clean_children(self.root,"a"*40,"r")
if __name__=="__main__":unittest.main()
