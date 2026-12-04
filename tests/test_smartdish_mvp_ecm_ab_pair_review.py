import sys,json,copy,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_ecm_ab_pair_review import normalized_params,digest,STATIC,transfer_scope
PIN="a"*40
def fixture(run,*,batch=2000,other=1):
    original=b"<root/>";safe=b"<root>safe</root>"
    path="/home/owner/"+PIN+"/runs/"+run+"/a04_live/session/static/nav_recovery.safe.xml"
    rec=dict(generated_path=path,generated_sha256=digest(safe),original_sha256=digest(original),
             backup_removed=True,expected_controller_params={"progress_checker.required_movement_radius":.2})
    cfg={"bt_navigator":{"ros__parameters":{"default_nav_to_pose_bt_xml":path}},
         "controller_server":{"ros__parameters":{"FollowPath":{"batch_size":batch,"vx_max":other}}}}
    raw=yaml.safe_dump(cfg).encode()
    e=dict(source_sha=PIN,run_id=run,params_sha256=digest(raw),nav_recovery_policy=rec,
           live_nav_recovery_policy=dict(bt_path=path,bt_sha256=digest(safe),controller=rec["expected_controller_params"]),
           moving=dict(transfers=[dict(operation=k,status="ACK",entity_ids=["1","2","3"]) for k in ("LOAD","UNLOAD")],
                       legs=[dict(leg="TO_RETURN",loaded_entity_ids=[1,2,3])]))
    files={"session/evidence.json":json.dumps(e).encode(),STATIC+"live_nav2.yaml":raw,
           STATIC+"nav_recovery_manifest.json":json.dumps(rec).encode(),STATIC+"nav_recovery.safe.xml":safe,
           STATIC+"nav_recovery.original.xml":original}
    receipt=dict(source_sha=PIN,run_id=run,fingerprint=dict(params=digest(raw)))
    return files,receipt
class PairReview(unittest.TestCase):
    def test_exact_run_path_only(self):
        a,b=fixture("20261204T064200Z-1"),fixture("20261204T064200Z-2")
        self.assertNotEqual(a[1]["fingerprint"]["params"],b[1]["fingerprint"]["params"])
        self.assertEqual(normalized_params(*a),normalized_params(*b))
    def test_real_setting_drift(self):
        a,b=fixture("20261204T064200Z-1"),fixture("20261204T064200Z-2",other=2)
        self.assertNotEqual(normalized_params(*a),normalized_params(*b))
    def test_bt_tamper(self):
        f,r=fixture("20261204T064200Z-1");f[STATIC+"nav_recovery.safe.xml"]+=b"x"
        with self.assertRaisesRegex(ValueError,"BT_CONTENT"):normalized_params(f,r)
    def test_batch_drift(self):
        with self.assertRaisesRegex(ValueError,"MPPI_BASELINE"):normalized_params(*fixture("20261204T064200Z-1",batch=1500))
    def test_missing_unload_does_not_discard_prior_legs(self):
        f,r=fixture("20261204T064200Z-1")
        e=json.loads(f["session/evidence.json"]);e["moving"]["transfers"].pop()
        f["session/evidence.json"]=json.dumps(e).encode()
        self.assertEqual(transfer_scope(f),{"TO_TABLE":"NOT_REQUIRED","TO_RETURN":"PASS","TO_HOME":"HOLD_UNLOAD_ID"})
    def test_bad_load_keeps_table(self):
        f,r=fixture("20261204T064200Z-1")
        e=json.loads(f["session/evidence.json"]);e["moving"]["legs"][0]["loaded_entity_ids"]=[4,5,6]
        f["session/evidence.json"]=json.dumps(e).encode()
        self.assertEqual(transfer_scope(f),{"TO_TABLE":"NOT_REQUIRED","TO_RETURN":"HOLD_LOAD_ID","TO_HOME":"HOLD_UNLOAD_ID"})
if __name__=="__main__":unittest.main()
