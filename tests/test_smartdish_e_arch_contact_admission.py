import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_contact_admission import *
class Tests(unittest.TestCase):
    def test_scope(self):
        source="a"*40;run="123";env={FLAG:"1","GITHUB_ACTIONS":"true","CI":"true","GITHUB_SHA":source,"GITHUB_RUN_ID":run,
        "SMARTDISH_E_CI_PRODUCT_OFF":"1","ROS_DOMAIN_ID":"198","ROS_AUTOMATIC_DISCOVERY_RANGE":"LOCALHOST",
        "SMARTDISH_E_ARCH_LIVE_SHADOW":"1","SMARTDISH_E_ARCH_SAFETY_SHADOW":"1","SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW":"1"}
        check_scope(env,True,source,run)
        for k in FORBIDDEN:
            with self.assertRaises(ValueError):check_scope(env|{k:"1"},True,source,run)
        for drift in ({"ROS_DOMAIN_ID":"199"},{"GITHUB_SHA":"b"*40},{"SMARTDISH_E_CI_SYNTHETIC_L2":"1"},{"SMARTDISH_E_ARCH_SAFETY_SHADOW":"0"}):
            with self.assertRaises(ValueError):check_scope(env|drift,True,source,run)
        with self.assertRaises(ValueError):check_scope(env,False,source,run)
        self.assertFalse(requested({}))
        with self.assertRaises(ValueError):requested({FLAG:"yes"})
    def test_qw03_registration_policy(self):
        self.assertEqual(registration_policy(owner=True),"DISABLED")
        self.assertEqual(registration_policy(owner=False),"BOUNDED_ORIGINAL_V1")
        self.assertFalse(retry_from_manifest(None))
        self.assertFalse(retry_from_manifest({"registration_retry":registration_policy(owner=True)}))
        self.assertTrue(retry_from_manifest({"registration_retry":registration_policy(owner=False)}))
        for invalid in ({},{"registration_retry":"OTHER"}):
            with self.assertRaisesRegex(ValueError,"REGISTRATION_POLICY"):retry_from_manifest(invalid)
    def test_artifact_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"root";repo=Path(d)/"repo";p=root/"contact_projection";p.mkdir(parents=True)
            for path in FILES:
                f=repo/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(path)
            (root/"ci_fixture_packages.tsv").write_text("packages")
            lib=p/LIBRARY;lib.write_bytes(b"fixture bytes not loaded")
            source="a"*40;run="123";m=expected(root,source,run,repo)
            (p/"manifest.json").write_text(json.dumps(m))
            self.assertEqual(verify(root,source,run,repo),m)
            self.assertEqual(m["registration_retry"],"BOUNDED_ORIGINAL_V1")
            (root/"owner_packages.tsv").write_text("packages")
            own=expected(root,source,run,repo,owner=True)
            self.assertEqual(own["registration_retry"],"DISABLED")
            self.assertFalse(retry_from_manifest(own))
            (p/"manifest.json").write_text(json.dumps(own))
            self.assertEqual(verify(root,source,run,repo,owner=True),own)
            (p/"manifest.json").write_text(json.dumps(own|{"registration_retry":"BOUNDED_ORIGINAL_V1"}))
            with self.assertRaisesRegex(ValueError,"MANIFEST"):verify(root,source,run,repo,owner=True)
            (p/"manifest.json").write_text(json.dumps(m))
            self.assertRaisesRegex(ValueError,"UNDECLARED",verify_receipt,root,source,run,repo,{})
            r=root/"session/architecture_shadow/safety/contact_projection_receipt.json";r.parent.mkdir(parents=True)
            row=dict(scope=SCOPE,abi=ABI,source_sha=source,run_id=run,library_sha256=m["library_sha256"],motion_authorization="NONE",complete=True,failed=0,attempted=1,decoded=1,contact_counts={"/c":1})
            r.write_text(json.dumps(row));self.assertEqual(verify_receipt(root,source,run,repo,{"contact_projection":m}),row)
            r.write_text(json.dumps(row|{"failed":1}))
            with self.assertRaisesRegex(ValueError,"RECEIPT"):verify_receipt(root,source,run,repo,{"contact_projection":m})
            lib.write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError,"MANIFEST"):verify(root,source,run,repo)
if __name__=="__main__":unittest.main()
