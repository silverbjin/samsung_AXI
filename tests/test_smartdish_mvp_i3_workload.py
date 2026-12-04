import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_workload import summarize,CORE,LEGS
class I3WorkloadTests(unittest.TestCase):
    def setUp(self):
        self.schema=CORE|{"/contact":"ros_gz_interfaces/msg/Contacts"}
        self.windows=dict(zip(LEGS,[(1,10),(11,20),(21,30)]))
        self.rows=[(i*4+j+1,t,y,b"test",i*10+j+1) for i in range(3) for j,(t,y) in enumerate(self.schema.items())]
    def test_counts(self):
        x,e,n=summarize(self.rows,self.schema,self.windows)
        self.assertEqual(n,12);self.assertEqual(e,{})
        self.assertEqual(x["TO_RETURN"]["topics"]["/clock"]["count"],1)
    def test_missing_contact(self):
        with self.assertRaisesRegex(ValueError,"MISSING_CONTACT"):summarize([r for r in self.rows if r[1]!="/contact"],self.schema,self.windows)
    def test_type_drift(self):
        r=list(self.rows);seq,t,_,b,at=r[0];r[0]=(seq,t,"wrong",b,at)
        with self.assertRaisesRegex(ValueError,"TOPIC_TYPE"):summarize(r,self.schema,self.windows)
    def test_overlap(self):
        with self.assertRaisesRegex(ValueError,"WINDOW_ORDER"):summarize(self.rows,self.schema,dict(zip(LEGS,[(1,10),(10,20),(21,30)])))
if __name__=="__main__":unittest.main()
