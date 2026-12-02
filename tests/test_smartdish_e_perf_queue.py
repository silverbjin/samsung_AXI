import gzip,hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_observation import MeasuredQueue,RawBuffer,RawRecorder
from smartdish_e_arch_safety_writer import SafetyWriter
from queue import Full
class T(unittest.TestCase):
    def test_exact_peak_and_overflow(self):
        q=MeasuredQueue(2)
        q.put_nowait(1);q.put_nowait(2)
        with self.assertRaises(Full):q.put_nowait(3)
        self.assertEqual(q.high_water,2)
        self.assertEqual([q.get_nowait(),q.get_nowait()],[1,2])
        q.put_nowait(4);self.assertEqual(q.high_water,2)
    def test_raw_buffer_unchanged(self):
        b=RawBuffer(1)
        self.assertTrue(b.offer("/a","x/y",b"a",1))
        self.assertFalse(b.offer("/a","x/y",b"b",2))
        self.assertEqual((b.received,b.dropped,b.queue.high_water),(2,1,1))
        self.assertEqual(b.queue.get_nowait(),(1,"/a","x/y",b"a",1))
    def test_raw_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            r=RawRecorder(Path(d)/"raw","a"*40,"fixture",16,compressed=True)
            self.assertTrue(r.offer("/a","x/y",b"hello",1))
            z=r.close();self.assertEqual(z["queue_high_water"],1)
            self.assertEqual(z["recorder_integrity"],"COMPLETE")
            self.assertEqual(hashlib.sha256(gzip.decompress((Path(d)/"raw/raw_dds.jsonl.gz").read_bytes())).hexdigest(),z["raw_sha256"])
    def test_safety_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);w=SafetyWriter(root/"tf",root/"safety",capacity=8)
            self.assertTrue(w.offer(dict(steady_s=1.,pose_tf={"x":1})))
            r=w.close();self.assertTrue(r["complete"]);self.assertEqual(r["queue_high_water"],1);self.assertEqual(r["capacity"],8)
            self.assertEqual(hashlib.sha256(gzip.decompress((root/"safety/history.jsonl.gz").read_bytes())).hexdigest(),r["logical_sha256"])
if __name__=="__main__":unittest.main()
