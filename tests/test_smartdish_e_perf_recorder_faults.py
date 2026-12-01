"""Scoped deterministic writer/receipt faults, no OS disk exhaustion."""
import base64,errno,gzip,hashlib,json,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_observation import RawRecorder
class Tests(unittest.TestCase):
    def test_actual_bounded_writer_overflow(self):
        original=Path.open;entered=threading.Event();resume=threading.Event()
        def blocked(p,*args,**kwargs):
            if p.name=="raw_dds.jsonl.gz":
                entered.set()
                if not resume.wait(5):raise RuntimeError("FIXTURE_TIMEOUT")
            return original(p,*args,**kwargs)
        with tempfile.TemporaryDirectory() as d,patch.object(Path,"open",blocked):
            rec=RawRecorder(Path(d)/"raw","a"*40,"fixture",1,compressed=True)
            try:
                self.assertTrue(entered.wait(3));self.assertTrue(rec.offer("/x","x/y",b"one",1))
                self.assertFalse(rec.offer("/x","x/y",b"two",2))
            finally:resume.set();r=rec.close()
            self.assertEqual((r["received"],r["written"],r["dropped"],r["queue_high_water"]),(2,1,1,1))
            self.assertEqual(r["recorder_integrity"],"INCOMPLETE")
            row=json.loads(gzip.decompress((Path(d)/"raw/raw_dds.jsonl.gz").read_bytes()))
            self.assertEqual(base64.b64decode(row["cdr_base64"]),b"one")
    def test_compressed_write_enospc(self):
        with tempfile.TemporaryDirectory() as d,patch.object(gzip.GzipFile,"write",side_effect=OSError(errno.ENOSPC,"targeted fixture")):
            rec=RawRecorder(Path(d)/"raw","a"*40,"fixture",8,compressed=True)
            rec.offer("/x","x/y",b"one",1);r=rec.close()
            self.assertEqual(r["recorder_integrity"],"INCOMPLETE");self.assertIsNotNone(r["writer_error"])
            self.assertEqual(r["release_status"],"HOLD_INDEPENDENT_QA_REQUIRED")
    def test_interrupted_finalize_no_sealed_hash(self):
        original=Path.open;entered=threading.Event();resume=threading.Event()
        def blocked(p,*a,**kw):
            if p.name=="raw_dds.jsonl":
                entered.set()
                if not resume.wait(5):raise RuntimeError("FIXTURE_TIMEOUT")
            return original(p,*a,**kw)
        with tempfile.TemporaryDirectory() as d,patch.object(Path,"open",blocked):
            rec=RawRecorder(Path(d)/"raw","a"*40,"fixture",8)
            try:
                self.assertTrue(entered.wait(3));rec.offer("/x","x/y",b"one",1)
                r=rec.close(timeout_s=0)
                self.assertEqual(r["recorder_integrity"],"INCOMPLETE")
                self.assertFalse(r["writer_stopped"]);self.assertIsNone(r["raw_sha256"]);self.assertIsNone(r["written"])
            finally:resume.set();rec.thread.join(5)
            self.assertFalse(rec.thread.is_alive())
            self.assertEqual(json.loads((Path(d)/"raw/receipt.json").read_text())["recorder_integrity"],"INCOMPLETE")
if __name__=="__main__":unittest.main()
