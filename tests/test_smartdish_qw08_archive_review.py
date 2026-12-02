import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw08_archive_review import compare,camera_trace,LEGS
class Tests(unittest.TestCase):
    def arms(self):
        return [dict(source_sha="a"*40,run_id=str(i),mode=mode,fingerprint={"same":True},rtf={k:{"native_rtf":v} for k in (*LEGS,"ALL_ACTIVE")}) for i,(mode,v) in enumerate((("TRIGGERED",.82),("BASELINE",.70),("BASELINE",.71),("TRIGGERED",.83)))]
    def test_pair_not_pass(self):
        self.assertEqual(compare(self.arms()[:2])["result"],"PAIR_ONLY_REPEAT_REQUIRED")
    def test_replicated(self):
        r=compare(self.arms());self.assertEqual(r["result"],"REPLICATED_EFFECT_DIAGNOSTIC");self.assertTrue(r["rtf80_diagnostic"]);self.assertFalse(r["goal_pass"])
    def test_unmatched(self):
        a=self.arms();a[1]["fingerprint"]={"same":False}
        with self.assertRaisesRegex(ValueError,"NOT_MATCHED"):compare(a)
    def test_drift(self):
        a=self.arms();a[2]["rtf"]["ALL_ACTIVE"]["native_rtf"]=.75
        self.assertEqual(compare(a)["result"],"HOLD_DRIFT_OR_EFFECT")
    def trace(self):
        n=1_000_000_000
        nav=[dict(steady_ns=x*n) for x in (2,3,4,6,7,8,9,10,11)]
        legs=[dict(leg=k,start_sim_ns=a,end_sim_ns=b) for k,a,b in zip(LEGS,(20,60,90),(40,80,110))]
        c=dict(request_id="r",transfer_id="t",stack_id="s",arrival_uuid="g",load_event_ns=45,load_receipt_sha256="a"*64,stamp_ns=51,rgb_sha256="b"*64)
        t={k:c[k] for k in ("request_id","transfer_id","stack_id","arrival_uuid","load_event_ns","load_receipt_sha256")}|dict(phase="POST_LOAD",destination="T03",sim_ns=50,steady_ns=5*n)
        rows=[dict(kind="heartbeat",steady_ns=i*n,sim_ns=i*10,image_publishers=1,clock_publishers=1,lost=0) for i in range(1,13)]
        rows.append(dict(kind="frame",steady_ns=5*n+10,sim_ns=51,width=640,height=480,bytes=921600,frame_id="smartdish_tray_optical",rgb_sha256="b"*64))
        rows.sort(key=lambda x:x["steady_ns"])
        for i,r in enumerate(rows,1):r["seq"]=i
        receipt=dict(scope="INDEPENDENT_DDS_RECEIVE_ONLY",joined=True,error=None,reported_lost=0,rows=len(rows),frames=1)
        return rows,receipt,c,t,legs,nav,"TRIGGERED"
    def test_camera(self):
        self.assertEqual(camera_trace(*self.trace())["frames"],1)
    def test_camera_loss_and_unexpected(self):
        rows,r,c,t,l,n,k=self.trace();r["reported_lost"]=1
        with self.assertRaisesRegex(ValueError,"OBSERVER"):camera_trace(rows,r,c,t,l,n,k)
        rows,r,c,t,l,n,k=self.trace();t["sim_ns"]=52
        with self.assertRaisesRegex(ValueError,"TRIGGER_CAUSALITY"):camera_trace(rows,r,c,t,l,n,k)
    def test_scoped_intake_integrity(self):
        import tempfile,tarfile,hashlib,io
        from smartdish_qw08_archive_review import intake_qw08
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/"x.tar.gz";raw=b"original evidence"
            def make(index,extra=None):
                with tarfile.open(a,"w:gz") as t:
                    for n,data in [("a04_live/session/architecture_shadow/raw/raw.spool",raw),("a04_live/SHA256SUMS",index)]+([extra] if extra else []):
                        m=tarfile.TarInfo(n);m.size=len(data);t.addfile(m,io.BytesIO(data))
                (p/"side").write_text(hashlib.sha256(a.read_bytes()).hexdigest())
            index=(hashlib.sha256(raw).hexdigest()+"  ./session/architecture_shadow/raw/raw.spool\n").encode()
            make(index);r,receipt=intake_qw08(a,p/"side",p/"ok")
            self.assertEqual(receipt["raw_spool_bytes"],len(raw))
            make(index,("a04_live/../escape",b"bad"))
            with self.assertRaisesRegex(ValueError,"TAR_MEMBER"):intake_qw08(a,p/"side",p/"bad")
            make(b"0"*64+b"  ./session/architecture_shadow/raw/raw.spool\n")
            with self.assertRaisesRegex(ValueError,"INTERNAL_SHA"):intake_qw08(a,p/"side",p/"bad_hash")
    def test_params_normalize_only_verified_bt(self):
        import tempfile,hashlib,yaml
        from smartdish_qw08_archive_review import normalized_params
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);pin="a"*40;run="20261202T000000Z-1"
            original=p/"nav_recovery.original.xml";original.write_text("original")
            bt=p/"nav_recovery.safe.xml";bt.write_text("safe")
            sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
            dest=Path.home()/".local/state/smartdish-e-product"/pin/"runs"/run/"a04_live/session/static/nav_recovery.safe.xml"
            f=p/"live_nav2.yaml";f.write_text(yaml.safe_dump({"bt_navigator":{"ros__parameters":{"default_nav_to_pose_bt_xml":str(dest),"other":1}}}))
            e={"params_sha256":sha(f),"nav_recovery_policy":{"generated_path":str(dest),"generated_sha256":sha(bt),"original_sha256":sha(original)}}
            self.assertEqual(len(normalized_params(p,e,pin,run)),64)
            bt.write_text("tampered")
            with self.assertRaisesRegex(ValueError,"BT_SHA"):normalized_params(p,e,pin,run)
    def test_terminal_scope_exact_shutdown_red(self):
        from smartdish_qw08_archive_review import terminal_scope
        e=dict(verdict="FAIL",first_error="RuntimeError('E_LAUNCH_CHILD_EXIT_UNPROVEN')",
            moving=dict(nav_quiescent=True,ecm_review=dict(pass_=True,completed_leg_count=3)),
            quiescence=dict(paused=True,clock_quiescent=True,exit=0),cleanup=dict(exit=0,forced=False),
            lifecycle_shutdown={k:"ACK" for k in ("a04_clearance_lifecycle","lifecycle_manager_localization","lifecycle_manager_navigation")},
            launch_child_review={"pass":False,"faults":["CRASH_OR_KILL:[gazebo-3] Segmentation fault (core dumped)"]})
        e["moving"]["ecm_review"]["pass"]=True
        self.assertEqual(terminal_scope(e),"POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY")
        for key,value in [("first_error","RuntimeError('UNRELATED')"),("cleanup",dict(exit=0,forced=True)),("launch_child_review",{"pass":False,"faults":["UNKNOWN"]})]:
            bad=copy.deepcopy(e);bad[key]=value
            with self.assertRaises(ValueError):terminal_scope(bad)
        e["moving"]["ecm_review"]["pass"]=False
        with self.assertRaisesRegex(ValueError,"ECM_MOTION"):terminal_scope(e)
if __name__=="__main__":unittest.main()
