"""Preserve exact recorder logical bytes and contact decisions."""
import base64,gzip,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as N
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_observation import RawRecorder
from smartdish_e_arch_safety_inputs import SafetyInputState
from smartdish_a04_motion import contact_category
class T(unittest.TestCase):
    def test_batch_large_small_and_final_tail(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"raw";rec=RawRecorder(root,"a"*40,"test",compressed=True)
            payloads=[b"x",b"z"*100000,*[bytes([i])*128 for i in range(100)]]
            for i,b in enumerate(payloads,1):self.assertTrue(rec.offer("/a","x/y",b,i))
            result=rec.close();self.assertEqual(result["written"],len(payloads));self.assertEqual(result["recorder_integrity"],"COMPLETE")
            expected=b"".join((json.dumps(dict(seq=i,topic="/a",ros_type="x/y",receive_steady_ns=i,cdr_base64=base64.b64encode(b).decode("ascii"),cdr_sha256=hashlib.sha256(b).hexdigest()),sort_keys=True,allow_nan=False)+"\n").encode() for i,b in enumerate(payloads,1))
            self.assertEqual(gzip.decompress((root/"raw_dds.jsonl.gz").read_bytes()),expected)
            self.assertEqual(result["raw_sha256"],hashlib.sha256(expected).hexdigest())
    def test_contact_cache_exact_counts_and_fault(self):
        s=SafetyInputState();s.active=True;src={"model":"floor"};topic="/contacts"
        pairs=[("floor::body::floor_collision","waffle_pi::wheel_left_link::wheel_left_collision"),("","unknown"),("wall","waffle_pi::base_link::collision")]
        # Include reverse order and more keys than cache capacity.
        pairs += [(b,a) for a,b in pairs]+[(f"x{i}",f"y{i}") for i in range(300)]
        expected={}
        for a,b in pairs*3:
            c=contact_category(src,a,b);expected[c]=expected.get(c,0)+1
            m=N(header=N(stamp=N(sec=1,nanosec=0)),contacts=[N(collision1=N(name=a),collision2=N(name=b))])
            s.on_contact(m,topic,src,1.)
        self.assertEqual(dict(s.contact_categories),expected);self.assertEqual(s.contact_counts[topic],len(pairs)*3)
        self.assertEqual(s.contact_fault,"CONTACT_UNIDENTIFIED");self.assertLessEqual(s._category.cache_info().currsize,256)
if __name__=="__main__":unittest.main()
