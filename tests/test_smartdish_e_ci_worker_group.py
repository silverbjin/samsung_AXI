import subprocess,sys,time
from smartdish_e_ci_worker_group import WorkerGroup

def test_join_before_launch_writer_audit(tmp_path):
    group=WorkerGroup(tmp_path)
    p=group.start("clock",[sys.executable,"-c","import pathlib,sys,time; p=pathlib.Path(sys.argv[1]);\nwhile not p.exists(): time.sleep(.01)",str(tmp_path/"stop")])
    assert p.poll() is None  # RED: live worker would be a residual session process.
    receipt=group.stop("BEFORE_LAUNCH_SHUTDOWN")
    assert p.poll()==0 and receipt["children"]=={"clock":0} and not receipt["forced"]
    assert group.stop("FINALLY") is receipt

def test_worker_nonzero_is_not_clean(tmp_path):
    group=WorkerGroup(tmp_path)
    group.start("load",[sys.executable,"-c","raise SystemExit(7)"])
    receipt=group.stop("BEFORE_LAUNCH_SHUTDOWN")
    assert receipt["children"]=={"load":7}
