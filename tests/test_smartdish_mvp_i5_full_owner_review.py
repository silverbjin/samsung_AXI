import pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_full_owner_review import review_phase,raw_rows,NS
class Review(unittest.TestCase):
    def inputs(self):
        ph=[];w={};ecm={};sched=[]
        for i in range(100,401):
            ph.append(dict(iteration=i,sim_ns=i*NS,tid=8,world_seq=i,world_calls=1,cpu_ns=600000,cpu_entry_ns=i*900000,raw_entry_ns=i*1500000))
            w[i]=dict(tid=8,solver_calls=1,world_cpu_ns=500000,solver_cpu_ns=400000)
            ecm[i*NS]=i
            if i%100==0:sched.append(dict(iteration=i,sim_ns=i*NS,tid=8,read_ok=1,runtime_ns=i*880000,wait_ns=i*100000,timeslices=i,raw_ns=i*1500000,cpu_ns=i*900000,read_cpu_ns=10000,read_raw_ns=12000))
        return ph,w,sched,ecm,100*NS,400*NS
    def test_partition(self):
        x=review_phase(*self.inputs());self.assertEqual(x["intervals"],300);self.assertEqual(x["main_cpu_us"],900);self.assertEqual(x["physics_cpu_us"],600);self.assertEqual(x["main_outside_physics_cpu_us"],300);self.assertEqual(x["scheduler"]["wait_ns"],100);self.assertAlmostEqual(x["raw_rtf"],2/3)
    def test_missing_ecm(self):
        a=list(self.inputs());del a[3][150*NS]
        with self.assertRaisesRegex(ValueError,"ECM step join"):review_phase(*a)
    def test_missing_world(self):
        a=list(self.inputs());del a[1][150]
        with self.assertRaisesRegex(ValueError,"world nesting"):review_phase(*a)
    def test_missing_sched(self):
        a=list(self.inputs());del a[2][1]
        with self.assertRaisesRegex(ValueError,"noncontinuous"):review_phase(*a)
    def test_tail_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"x.tsv";p.write_text("a\tb\n1\t2\n3")
            rows,t=raw_rows(p,"\t");self.assertEqual(rows,[{"a":1,"b":2}]);self.assertEqual(t,1)
            p.write_text("a\tb\n1\t2\n3\n4\t5\n")
            with self.assertRaisesRegex(ValueError,"interior raw corruption"):raw_rows(p,"\t")
if __name__=="__main__":unittest.main()
