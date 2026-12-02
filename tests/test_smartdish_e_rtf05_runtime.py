import json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_safety_writer import SafetyWriter
from smartdish_e_rtf05_offline_tf import reconstruct
from smartdish_e_rtf05_runtime import requested,require_scope,FLAG
class RuntimeTest(unittest.TestCase):
    def test_exact_legacy_equivalence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);writers=[SafetyWriter(p/("tf"+str(i)),p/("s"+str(i)),offline_tf=bool(i)) for i in range(2)]
            rows=[dict(steady_s=t,health_seq=i+1,source_sha="a"*40,run_id="123",motion_authorization="NONE",pose_tf=dict(now_steady_s=t,motion_authorization="NONE",n=i)) for i,t in enumerate((1.,1.04,1.11,1.2,1.22))]
            for w in writers:
                for r in rows:self.assertTrue(w.offer(r))
                self.assertTrue(w.close()["complete"])
            self.assertFalse((p/"tf1/history.jsonl").exists());self.assertFalse((p/"tf1/snapshot.json").exists())
            self.assertEqual((p/"s0/history.jsonl.gz").read_bytes(),(p/"s1/history.jsonl.gz").read_bytes())
            r=reconstruct(p/"s1",p/"tf1",source="a"*40,run="123")
            self.assertEqual(r["tf_rows"],3)
            for n in ("history.jsonl","snapshot.json"):self.assertEqual((p/"tf0"/n).read_bytes(),(p/"tf1"/n).read_bytes())
    def test_scope(self):
        self.assertFalse(requested({}))
        with self.assertRaises(ValueError):requested({FLAG:"yes"})
        with self.assertRaises(ValueError):require_scope({FLAG:"1"},"a"*40,"123",owner=False,container=False,session=True)
        with self.assertRaises(ValueError):require_scope({FLAG:"1"},"a"*40,"123",owner=True,container=False,session=True)
if __name__=="__main__":unittest.main()
