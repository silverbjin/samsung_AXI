import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_startup_data import evaluate,TOPICS,CHECKS
class Startup(unittest.TestCase):
    def setUp(self):
        self.source="a"*40;self.run="r";self.now=10.
        self.raw=dict(kind="RAW",source_sha=self.source,run_id=self.run,steady_s=9.99,motion_authorization="NONE",dropped=0,writer_error=None,
            topics={k:dict(count=c,at=9.95) for k,(_,c) in TOPICS.items()})
        self.raw["topics"]["/smartdish/a04/contact/c000"]=dict(count=1,at=9.95)
        self.safe=dict(kind="SAFETY",source_sha=self.source,run_id=self.run,steady_s=9.99,motion_authorization="NONE",identity=None,
            checks={k:"PASS" for k in CHECKS},scan_at=9.95,odom_at=9.95,robot_at=9.95,clock=dict(unique=3,at=9.95),
            contact_seen=True,contact_fault=None,input_faults={},writer_dropped=0,writer_error=None)
    def ok(self,r=None,s=None):
        return evaluate(self.raw if r is None else r,self.safe if s is None else s,self.source,self.run,self.now)
    def test_ready(self):self.assertTrue(self.ok())
    def test_raw_negative(self):
        for k,v in (("dropped",1),("writer_error","IO"),("source_sha","b"*40),("run_id","bad"),("steady_s",9.6),("motion_authorization","YES")):
            x=copy.deepcopy(self.raw);x[k]=v;self.assertFalse(self.ok(r=x),k)
        for topic in list(self.raw["topics"]):
            x=copy.deepcopy(self.raw);del x["topics"][topic];self.assertFalse(self.ok(r=x),topic)
        x=copy.deepcopy(self.raw);x["topics"]["/odom"]["at"]=9.699;self.assertFalse(self.ok(r=x))
        x=copy.deepcopy(self.raw);x["topics"]["/clock"]["count"]=2;self.assertFalse(self.ok(r=x))
    def test_safety_negative(self):
        for k,v in (("identity",{}),("writer_dropped",1),("writer_error","IO"),("contact_seen",False),("contact_fault","FAIL"),("input_faults",{"BAD":1}),("odom_at",9.699),("scan_at",9.199),("robot_at",9.499),("clock",None),("steady_s",10.001)):
            x=copy.deepcopy(self.safe);x[k]=v;self.assertFalse(self.ok(s=x),k)
        for k in CHECKS:
            x=copy.deepcopy(self.safe);x["checks"][k]="MISSING";self.assertFalse(self.ok(s=x),k)
    def test_missing_and_type(self):
        self.assertFalse(evaluate(None,None,self.source,self.run,self.now))
        x=copy.deepcopy(self.raw);x["topics"]["/odom"]["at"]=True;self.assertFalse(self.ok(r=x))
if __name__=="__main__":unittest.main()
