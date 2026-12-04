import unittest, hashlib, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from smartdish_mvp_i3_trace_attribution import analyze
D=lambda x:hashlib.sha256(x.encode()).hexdigest()
def s(i,o,b,d):return f'S\t/clock\t{i}\t{o}\t{b}\t{b+1}\t{D(d)}\n'
def r(d):return f'R\t/clock\t100\t{D(d)}\n'
class Test(unittest.TestCase):
    def test_compression(self):
        x=analyze([s(0,0,0,'a'),s(1,2000000,10,'b'),s(2,4000000,2000000,'c'),r('a'),r('c')])['topics']['/clock']
        self.assertEqual(x['unique_groups']['compressed'],{'unique_sent':1,'unique_missing':1})
    def test_ambiguity(self):
        x=analyze([s(0,0,0,'a'),s(1,1,1,'a'),r('a')])['topics']['/clock']
        self.assertEqual(x['ambiguous_missing'],1);self.assertEqual(x['examples'],[])
    def test_missing_ordinal(self):
        with self.assertRaises(ValueError):analyze([s(1,0,0,'a')])
    def test_bad_time(self):
        with self.assertRaises(ValueError):analyze([s(0,0,10,'a'),s(1,1,1,'b')])
if __name__=='__main__':unittest.main()
