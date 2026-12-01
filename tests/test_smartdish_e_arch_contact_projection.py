#!/usr/bin/env python3
import hashlib,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_contact_projection import Projection,sha
class Tests(unittest.TestCase):
    def test_hash_refusal_before_load(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"wrong.so";p.write_bytes(b"not a library")
            with self.assertRaisesRegex(ValueError,"BINARY"):Projection(p,"0"*64)
            link=Path(d)/"link.so";link.symlink_to(p)
            with self.assertRaisesRegex(ValueError,"FILE"):sha(link)
    def test_actual_library_decode_and_receipt(self):
        from rclpy.serialization import serialize_message
        from ros_gz_interfaces.msg import Contacts,Contact
        p=Path(os.environ["SMARTDISH_E_TEST_CONTACT_NATIVE"])
        c=Projection(p,os.environ["SMARTDISH_E_TEST_CONTACT_SHA256"])
        m=Contacts();m.header.stamp.sec=8;m.header.stamp.nanosec=23
        h=Contact();h.collision1.name="floor::body::floor_collision";h.collision2.name="waffle_pi::wheel_left_link::wheel_left_collision"
        m.contacts=[h,h]
        result=c.decode(serialize_message(m))
        self.assertEqual((result.header.stamp.sec,result.header.stamp.nanosec),(8,23))
        self.assertEqual([(v.collision1.name,v.collision2.name) for v in result.contacts],[(h.collision1.name,h.collision2.name)]*2)
        self.assertTrue(c.receipt("a"*40,"1",{"/contact":1})["complete"])
        for payload in (b"",b"\0\1\0\0"):
            with self.assertRaises(ValueError):c.decode(payload)
        self.assertFalse(c.receipt("a"*40,"1",{"/contact":1})["complete"])
        self.assertEqual((c.attempted,c.decoded,c.failed),(3,1,2))
if __name__=="__main__":unittest.main()
