import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_runtime_binding import RUNTIME, expected, attach, verify
from smartdish_e_perf_runtime_manifest import build

class Manifest(unittest.TestCase):
    def setUp(self):
        self.sha="a"*40
        self.h={k:hashlib.sha256(k.encode()).hexdigest() for k in RUNTIME}
    def args(self,p=None,m="OFF",h=None):
        return (p,m,self.sha,"r1",self.h if h is None else h)
    def evidence(self):
        return dict(self.h,source_sha=self.sha,run_id="r1")
    def test_matrix(self):
        for p in ("DEV","PRODUCT","ACCEPT","FORENSIC",None):
            for m in ("OFF","ON"):
                with self.subTest(p=p,m=m):
                    self.assertEqual(build(*self.args(p,m)),expected(*self.args(p,m)))
                    e=self.evidence();attach(e,p,m=="OFF")
                    self.assertEqual(verify(e,self.sha,"r1",m=="OFF",acceptance=False),expected(*self.args(p,m)))
                    if p not in ("ACCEPT",None):
                        with self.assertRaises(ValueError):verify(e,self.sha,"r1",m=="OFF")
                    else:verify(e,self.sha,"r1",m=="OFF")
    def test_invalid(self):
        for args in [self.args("BAD"),self.args(None,"bad"),self.args(h={}),self.args(h=dict(self.h,extra="a"*64)),self.args(h=dict(self.h,world_sha256="A"*64)),self.args(h=dict(self.h,world_sha256=None)),(None,"OFF","bad","r1",self.h),(None,"OFF",self.sha,"bad/run",self.h)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):build(*args)
    def test_integrity(self):
        e=self.evidence();attach(e,None,True)
        for key,value in (("manifest_sha256","a"*64),("runtime_hashes",{})):
            bad=copy.deepcopy(e);bad["perf_runtime_manifest"][key]=value
            with self.assertRaises(ValueError):verify(bad,self.sha,"r1",True)
        for key,value in (("motion_authorization","YES"),("required",{}),("ai_mode","ON"),("source_sha","b"*40),("profile_eligible",False),("profile_eligible",1)):
            bad=copy.deepcopy(e);bad["perf_runtime_manifest"]["profile_contract"][key]=value
            with self.assertRaises(ValueError):verify(bad,self.sha,"r1",True)
        bad=copy.deepcopy(e);bad["world_sha256"]="b"*64
        with self.assertRaises(ValueError):verify(bad,self.sha,"r1",True)
        with self.assertRaises(ValueError):verify(e,self.sha,"r1",False)
        with self.assertRaises(ValueError):verify(e,self.sha,"r2",True)
        with self.assertRaises(ValueError):attach(e,None,True)
    def test_roundtrip(self):
        original=copy.deepcopy(self.h)
        e=self.evidence();attach(e,None,True)
        self.assertEqual(self.h,original)
        self.assertEqual(verify(json.loads(json.dumps(e)),self.sha,"r1",True),expected(*self.args()))
        self.assertEqual(build(*self.args(h=dict(reversed(list(self.h.items()))))),expected(*self.args()))
if __name__=="__main__":unittest.main()
