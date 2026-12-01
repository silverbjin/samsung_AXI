"""Focused parser boundary checks; full original archive replay is separately reported."""
import base64
import importlib.util
import json
import pathlib
import struct
import tempfile
import unittest
import zipfile

p=pathlib.Path(__file__).resolve().parents[1]/'scripts/smartdish_e_perf_baseline.py'
s=importlib.util.spec_from_file_location('baseline',p)
b=importlib.util.module_from_spec(s);s.loader.exec_module(b)

class TestBaseline(unittest.TestCase):
    def test_little(self):
        self.assertEqual(b.decode_clock({'cdr_base64':base64.b64encode(b'\x00\x01\x00\x00'+struct.pack('<iI',2,3)).decode()}),2000000003)
    def test_big(self):
        self.assertEqual(b.decode_clock({'cdr_base64':base64.b64encode(b'\x00\x00\x00\x00'+struct.pack('>iI',2,3)).decode()}),2000000003)
    def test_short(self):
        with self.assertRaises(ValueError):b.decode_clock({'cdr_base64':base64.b64encode(b'bad').decode()})
    def test_bad_nsec(self):
        with self.assertRaises(ValueError):b.decode_clock({'cdr_base64':base64.b64encode(b'\x00\x01\x00\x00'+struct.pack('<iI',1,10**9)).decode()})
    def test_bad_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'bad.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('DIAGNOSTIC_MANIFEST.json',json.dumps({'scope':'DIAGNOSTIC_BUNDLE_NOT_ACCEPTANCE','files':{'bad':{'bytes':3,'sha256':'0'*64}}}));z.writestr('bad',b'bad')
            with self.assertRaisesRegex(ValueError,'ZIP_HASH'):b.replay(p)

    def test_contact_little(self):
        self.assertEqual(b.decode_contact_header(b'\x00\x01\x00\x00'+struct.pack('<iI',1,123)+b'header and payload'),1000000123)
    def test_contact_big(self):
        self.assertEqual(b.decode_contact_header(b'\x00\x00\x00\x00'+struct.pack('>iI',1,123)+b'header and payload'),1000000123)
    def test_contact_rate(self):
        r=b.observed_contact_rate([(0,0),(1000000,3000000),(2000000,6000000)])
        self.assertEqual(r['observed_sim_hz'],1000);self.assertEqual(r['duplicate_adjacent'],0)
    def test_contact_reverse(self):
        r=b.observed_contact_rate([(2,0),(2,1),(1,2)])
        self.assertEqual(r['duplicate_adjacent'],1);self.assertEqual(r['reversed'],1);self.assertIsNone(r['observed_sim_hz'])

if __name__=='__main__':unittest.main()
