import gzip,hashlib,json,tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from smartdish_e_rtf05_offline_tf import reconstruct
class TestReplay(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=self.root/"s";self.t=self.root/"t";self.s.mkdir();self.t.mkdir();self.source="a"*40
        self.rows=[dict(steady_s=x,health_seq=i+1,source_sha=self.source,run_id="1",motion_authorization="NONE",pose_tf=dict(now_steady_s=x,motion_authorization="NONE",value=i)) for i,x in enumerate((1.,1.04,1.11,1.2,1.22))]
        self.seal()
    def tearDown(self):self.tmp.cleanup()
    def seal(self):
        b=b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in self.rows)
        (self.s/"history.jsonl.gz").write_bytes(gzip.compress(b))
        (self.s/"writer_receipt.json").write_text(json.dumps(dict(scope="DERIVED_SHADOW_HISTORY_NOT_RAW_CDR",complete=True,stopped=True,dropped=0,error=None,motion_authorization="NONE",written=len(self.rows),received=len(self.rows),logical_sha256=hashlib.sha256(b).hexdigest())))
    def run_replay(self):return reconstruct(self.s,self.t,source=self.source,run="1")
    def test_exact(self):
        r=self.run_replay();self.assertEqual(r["tf_rows"],3);self.assertEqual(json.loads((self.t/"snapshot.json").read_text()),self.rows[-1]["pose_tf"])
        self.assertFalse(r["goal_pass"])
    def test_wrong_id(self):
        self.rows[1]["run_id"]="2";self.seal()
        with self.assertRaisesRegex(ValueError,"ROW_ID"):self.run_replay()
        self.assertFalse((self.t/"offline_receipt.json").exists())
    def test_tamper(self):
        self.rows[1]["pose_tf"]["value"]=100
        (self.s/"history.jsonl.gz").write_bytes(gzip.compress(b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in self.rows)))
        with self.assertRaisesRegex(ValueError,"LOGICAL_HASH"):self.run_replay()
    def test_reordered(self):
        self.rows[1],self.rows[2]=self.rows[2],self.rows[1];self.seal()
        with self.assertRaisesRegex(ValueError,"ROW_ID"):self.run_replay()
    def test_existing_dest(self):
        (self.t/"snapshot.json").touch()
        with self.assertRaisesRegex(ValueError,"DESTINATION"):self.run_replay()
if __name__=="__main__":unittest.main()
