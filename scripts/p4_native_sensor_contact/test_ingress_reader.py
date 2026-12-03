import unittest
import zlib
from ingress_reader import Reader, HEADER, MAGIC, IngressFault

class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.accepted=[];self.faults=[]
        self.r=Reader(7,["/scan","/odom"],lambda *x:self.accepted.append(x),self.faults.append)
    def packet(self, n=1,p=1,ix=0,at=10,session=7,crc=None):
        b=b"test";return HEADER.pack(MAGIC,session,ix,n,p,at,len(b),zlib.crc32(b) if crc is None else crc)+b
    def test_fragment_and_multiple(self):
        a=self.packet();b=self.packet(n=2,ix=1,at=11)
        self.r.feed(a[:20],20);self.assertEqual(self.accepted,[])
        self.r.feed(a[20:]+b,20);self.r.finish(2,0)
        self.assertEqual(self.accepted,[("/scan",b"test",10),("/odom",b"test",11)])
    def test_fault_latched(self):
        for bad in (self.packet(n=2), self.packet(session=8),self.packet(crc=0),self.packet(at=21)):
            self.setUp()
            with self.assertRaises(IngressFault):self.r.feed(bad,20)
            with self.assertRaises(IngressFault):self.r.feed(self.packet(),20)
            self.assertEqual(len(self.faults),1);self.assertEqual(self.accepted,[])
    def test_partial_exit(self):
        self.r.feed(self.packet()[:20],20)
        with self.assertRaises(IngressFault):self.r.finish(1,0)
    def test_child_exit(self):
        self.r.feed(self.packet(),20)
        with self.assertRaises(IngressFault):self.r.finish(1,2)
    def test_consumer_fault(self):
        def reject(*_):raise ValueError("bad CDR")
        self.r.accept=reject
        with self.assertRaises(IngressFault):self.r.feed(self.packet(),20)
        self.assertEqual(self.r.sequence,0)
if __name__=="__main__":unittest.main()
