import sys,unittest,tempfile,subprocess,os,io,tarfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_candidate_test import *
from smartdish_ci_agent_patch import FIELDS
class CandidateRunner(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.base='def transfer_identity(req,ack,nav,leg,source,run,receipt):\n    return ack["destination_id"] == nav["destination_id"]\n'
        self.original_test='import unittest\nfrom smartdish_qw_to_return_p3_review import transfer_identity\nclass Fixture(unittest.TestCase):\n    def test_candidate(self):\n        self.assertTrue(transfer_identity({"destination_id":"T03"},{},{"destination_id":"T03"},None,None,None,None))\n'
        for p,b in ((PATH,self.base),(TEST,self.original_test)):
            f=self.root/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(b)
        def call(*a):return subprocess.check_output(["git","-C",str(self.root),*a],stderr=subprocess.PIPE)
        call("init");call("add",".");call("-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","isolated fixture")
        self.pin=call("rev-parse","HEAD").decode().strip()
        self.contract=dict(contract_id="fixture",base_sha=self.pin,first_fault="FIXTURE_SCHEMA_READ",
            target_function="transfer_identity",before='ack["destination_id"]',after='req["destination_id"]',product_acceptance=False)
        self.scope=dict(status="STATIC_SCOPE_ONLY",source_sha=self.pin,paths=[PATH],trusted_tests=[TEST],
            publication_authorized=False,product_acceptance=False)
        self.response={k:"fixture" for k in FIELDS}
        self.response.update(status="PATCH",first_fault=self.contract["first_fault"],patch=self.patch('req["destination_id"]'))
    def patch(self,expr):
        return f'diff --git a/{PATH} b/{PATH}\n--- a/{PATH}\n+++ b/{PATH}\n@@ -1,2 +1,2 @@\n def transfer_identity(req,ack,nav,leg,source,run,receipt):\n-    return ack["destination_id"] == nav["destination_id"]\n+    return {expr} == nav["destination_id"]\n'
    def run_test(self):return run_candidate(self.root,self.pin,self.response,self.contract,self.scope)
    def test_actual_isolated_fixture(self):
        r=self.run_test();self.assertEqual(r["status"],"CANDIDATE_TRUSTED_TESTS_PASS")
        self.assertEqual(r["test_count"],1);self.assertFalse(r["publication_authorized"])
        self.assertEqual((self.root/PATH).read_text(),self.base);self.assertEqual((self.root/TEST).read_text(),self.original_test)
    def test_wrong_fault(self):
        self.response["first_fault"]="OTHER"
        with self.assertRaisesRegex(ValueError,"RESPONSE_FAULT"):self.run_test()
    def test_wrong_scope(self):
        self.scope["paths"]=["tests/a.py"]
        with self.assertRaisesRegex(ValueError,"SCOPE"):self.run_test()
    def test_unapproved_change(self):
        self.response["patch"]=self.patch('leg["destination_id"]')
        with self.assertRaisesRegex(ValueError,"UNAUTHORIZED_SOURCE_CHANGE"):self.run_test()
    def test_source_dirty(self):
        (self.root/TEST).write_text("# modified")
        with self.assertRaisesRegex(ValueError,"SOURCE_DIRTY"):self.run_test()
    def test_hold(self):
        self.response.update(status="HOLD",patch="")
        self.assertEqual(self.run_test()["status"],"HOLD_MODEL_RESPONSE")
    def test_environment_no_credentials(self):
        e=env(self.root)
        for key in ("GH_TOKEN","GITHUB_TOKEN","OPENAI_API_KEY","PYTHONSTARTUP","COPILOT_GITHUB_TOKEN"):
            self.assertNotIn(key,e)
    def test_archive_symlink(self):
        raw=io.BytesIO()
        with tarfile.open(fileobj=raw,mode="w:") as z:
            x=tarfile.TarInfo("scripts/link");x.type=tarfile.SYMTYPE;x.linkname="/etc/passwd";z.addfile(x)
        with self.assertRaisesRegex(ValueError,"ARCHIVE_MEMBER"):extract(raw.getvalue(),self.root)
