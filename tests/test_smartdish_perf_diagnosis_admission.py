import unittest,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_perf_diagnosis_admission import decode
class Admission(unittest.TestCase):
    def setUp(self):self.x=dict(status="HOLD",first_fault="x",hypothesis="x",evidence="x",impact="x",verification="x",patch="")
    def test_valid(self):
        s=json.dumps(self.x)
        for raw in (s,"Examining evidence.\n\n"+s,"```json\n"+s+"\n```"):
            self.assertEqual(decode(raw.encode()),self.x)
    def test_invalid(self):
        for k,v in (("patch","diff"),("status","PATCH"),("first_fault",""),("evidence",{})):
            with self.assertRaises(ValueError):decode(json.dumps(self.x|{k:v}).encode())
        for s in ("{}",json.dumps(self.x)+" trailing",json.dumps(self.x|{"extra":1})):
            with self.assertRaises(ValueError):decode(s.encode())
if __name__=="__main__":unittest.main()
