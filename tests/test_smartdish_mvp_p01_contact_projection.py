import pathlib,sys,struct,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_contact_projection import witness_fields
def pair(a,b,i,j):
    return struct.pack("<I",len(a))+a+struct.pack("<I",len(b))+b+struct.pack("<QQ",i,j)
class Tests(unittest.TestCase):
    def test_identity_order_and_uint64(self):
        x=struct.pack("<iII",12,34,2)+pair(b"floor",b"wheel",2**63+3,9)+pair(b"wheel",b"floor",9,2**63+3)
        self.assertEqual(witness_fields(x),(12000000034,[("floor","wheel",2**63+3,9),("wheel","floor",9,2**63+3)]))
    def test_empty_and_negative_stamp(self):
        self.assertEqual(witness_fields(struct.pack("<iII",-1,0,0)),(-1000000000,[]))
    def test_reject_truncation_tail_count_utf8(self):
        x=struct.pack("<iII",1,2,1)+pair(b"a",b"b",1,2)
        for bad in (x[:-1],x+b"x",struct.pack("<iII",1,2,999)+x[12:],struct.pack("<iII",1,2,1)+pair(b"\xff",b"b",1,2)):
            with self.assertRaises((ValueError,UnicodeError)):witness_fields(bad)
if __name__=="__main__":unittest.main()
