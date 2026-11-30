"""Focused QA contract tests; no ROS/Gazebo or changed live authority."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from smartdish_e_arch_contact_first_review import audit, load_ids_match

class ContactFirstReviewTests(unittest.TestCase):
    def test_wire_and_physical_ids(self):
        self.assertTrue(load_ids_match(['159','164','169'],[159,164,169]))
        for wire, physical in [([159,164,169],[159,164,169]),(['0159','164','169'],[159,164,169]),(['159','164','169'],[159,164,164]),(['True','164','169'],[True,164,169]),(['159','169','164'],[159,164,169]),(['0','164','169'],[0,164,169])]:
            with self.subTest(wire=wire,physical=physical):
                self.assertFalse(load_ids_match(wire,physical))
    def test_wrong_first_fault_never_passes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'session';p.mkdir()
            for name,data in [('evidence.json',dict(source_sha='a'*40,run_id='1',verdict='FAIL',first_error="RuntimeError('CONTACT_UNEXPECTED')")),('first-fault.json',dict(reason='DISH_RELATIVE_POSE_LIMIT',steady_ns=3)),('dish_negative.json',dict(requested_ns=2,identity={})),('moving_progress.json',{})]:
                (p/name).write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'CONTACT_FIRST_FAULT'):
                audit(d,'a'*40,'1')
if __name__=='__main__': unittest.main()
