import ctypes,struct,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/"scripts"),str(Path(__file__).resolve().parents[1]/"src/smartdish_robot")]
from smartdish_e_arch_contact_projection import Projection
from smartdish_e_arch_safety_inputs import SafetyInputState
TOPIC="/fixture/contact"
SOURCE=dict(model="floor",link="body",collision="floor_collision")
GROUND=("floor::body::floor_collision","waffle_pi::wheel_left_link::wheel_left_collision")
WRONG=("obstacle::body::collision",GROUND[1])
def packet(sec,ns,pairs):
    b=bytearray(struct.pack("<iII",sec,ns,len(pairs)))
    for pair in pairs:
        for name in pair:
            a=name.encode("utf-8");b.extend(struct.pack("<I",len(a)));b.extend(a)
    return bytes(b)
def fake(data):
    p=Projection.__new__(Projection);p.buffer=ctypes.create_string_buffer(4096)
    p.attempted=p.decoded=p.failed=0;p.library_sha256="a"*64
    def native(kind,raw,length,buffer,capacity):
        ctypes.memmove(buffer,data,len(data));return len(data)
    p.fn=native;return p
class Tests(unittest.TestCase):
    def test_fields_compatibility_and_order(self):
        pairs=[GROUND,GROUND,GROUND[::-1],("장애물::リンク::collision","")]
        p=fake(packet(8,12,pairs))
        self.assertEqual(p.decode_fields(b"abcd"),(8,12,pairs))
        m=p.decode(b"abcd");self.assertEqual((m.header.stamp.sec,m.header.stamp.nanosec),(8,12))
        self.assertEqual([(h.collision1.name,h.collision2.name) for h in m.contacts],pairs)
        self.assertTrue(p.receipt("a"*40,"1",{TOPIC:2})["complete"])
    def test_invalid_native_payloads_preserve_fault_counts(self):
        valid=packet(8,12,[GROUND])
        for bad in (valid[:-1],valid+b"x",struct.pack("<iII",1,0,999),b""):
            p=fake(bad)
            with self.assertRaises(ValueError):p.decode_fields(b"abcd")
            self.assertEqual((p.attempted,p.decoded,p.failed),(1,0,1))
            self.assertFalse(p.receipt("a"*40,"1",{TOPIC:1})["complete"])
        p=fake(valid)
        with self.assertRaises(ValueError):p.decode_fields(b"")
        self.assertEqual((p.attempted,p.decoded,p.failed),(1,0,1))
    def test_state_equivalence_fault_precedence_source_drift(self):
        for active in (False,True):
            a,b=SafetyInputState(),SafetyInputState();a.active=b.active=active
            for i,(sec,ns,pairs,src) in enumerate([(0,0,[],SOURCE),(8,0,[GROUND,GROUND,GROUND[::-1]],SOURCE),(8,1,[WRONG,("",GROUND[1])],SOURCE),(8,2,[GROUND],dict(SOURCE,collision="changed")),(8,3,[],SOURCE)]):
                p=fake(packet(sec,ns,pairs))
                a.on_contact(p.decode(b"abcd"),TOPIC,src,float(i+1))
                b.on_projected_contact(p.decode_fields(b"abcd"),TOPIC,src,float(i+1))
                self.assertEqual(a.snapshot(),b.snapshot())
    def test_no_payload_drop(self):
        a,b=SafetyInputState(),SafetyInputState();a.active=b.active=True
        for i in range(10):
            p=fake(packet(8,i,[GROUND,GROUND,GROUND[::-1]]))
            a.on_contact(p.decode(b"abcd"),TOPIC,SOURCE,i+1.)
            b.on_projected_contact(p.decode_fields(b"abcd"),TOPIC,SOURCE,i+1.)
        self.assertEqual(a.snapshot(),b.snapshot())
        self.assertEqual(sum(b.contact_categories.values()),30)
        self.assertEqual(b.contact_counts[TOPIC],10)
if __name__=="__main__":unittest.main()
