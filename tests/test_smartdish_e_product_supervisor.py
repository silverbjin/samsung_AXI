import json,os,signal,subprocess,sys,time,uuid
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_supervisor import ENV,phase_timeout,owned,cleanup,token

def test_startup_phase_budget(tmp_path):
    p=tmp_path/"phase.json"
    assert phase_timeout(p,100.) is None
    p.write_text(json.dumps(dict(stage="CAPTURE_NODE_BEGIN",initializing=True,steady_s=10.)))
    assert phase_timeout(p,54.99) is None
    assert phase_timeout(p,55.)=="CAPTURE_NODE_BEGIN"
    p.write_text(json.dumps(dict(stage="INIT_COMPLETE",initializing=False,steady_s=10.)))
    assert phase_timeout(p,999.) is None

def test_scoped_cleanup_does_not_touch_unrelated():
    value="test-"+uuid.uuid4().hex
    env=os.environ|{ENV:value}
    # An inherited token survives start_new_session; the old outer timeout missed that group.
    owned_proc=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"],env=env,start_new_session=True,stderr=subprocess.DEVNULL)
    other=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"],start_new_session=True)
    try:
        until=time.monotonic()+2
        while owned_proc.pid not in owned(value) and time.monotonic()<until:time.sleep(.02)
        assert owned_proc.pid in owned(value) and other.pid not in owned(value)
        r=cleanup(value)
        assert owned_proc.pid in r["before"] and not r["remaining"] and not r["clean"]
        owned_proc.wait(timeout=3)
        assert other.poll() is None
        assert cleanup(value)["clean"]
    finally:
        for p in (owned_proc,other):
            if p.poll() is None:p.kill()
            p.wait(timeout=3)

def test_ci_scope(monkeypatch):
    monkeypatch.setenv("CI","true")
    monkeypatch.setenv("GITHUB_ACTIONS","true")
    monkeypatch.setenv("GZ_PARTITION","smartdish_a04_e_test")
    monkeypatch.setenv("GITHUB_RUN_ID","1")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT","2")
    monkeypatch.delenv("WSL_DISTRO_NAME",raising=False)
    monkeypatch.delenv("SMARTDISH_E_COLD_SLOT",raising=False)
    assert token()=="smartdish-e-1-2"
    monkeypatch.setenv("SMARTDISH_E_COLD_SLOT","3")
    assert token()=="smartdish-e-1-2-cold-3"
    monkeypatch.setenv("WSL_DISTRO_NAME","Ubuntu")
    with pytest.raises(RuntimeError,match="CI_ONLY"):token()


@pytest.mark.parametrize("sig",[signal.SIGINT,signal.SIGTERM])
def test_targeted_supervisor_signal_preserves_child_cleanup(tmp_path,sig):
    run=uuid.uuid4().hex;phase=tmp_path/"phase.json";report=tmp_path/"report.json";ready=tmp_path/"ready";receipt=tmp_path/"receipt"
    env=os.environ|{"CI":"true","GITHUB_ACTIONS":"true","GZ_PARTITION":"smartdish_a04_e_test","GITHUB_RUN_ID":run,"GITHUB_RUN_ATTEMPT":"1"}
    env.pop("WSL_DISTRO_NAME",None);env.pop("SMARTDISH_E_COLD_SLOT",None)
    child="import signal,time,sys; from pathlib import Path; signal.signal(signal.SIGINT,lambda *_:(Path(sys.argv[2]).write_text('clean'),sys.exit(0))); Path(sys.argv[1]).touch(); time.sleep(60)"
    p=subprocess.Popen([sys.executable,str(Path(__file__).resolve().parents[1]/"scripts/smartdish_e_product_supervisor.py"),"--phase",str(phase),"--report",str(report),"--",sys.executable,"-c",child,str(ready),str(receipt)],env=env)
    try:
        until=time.monotonic()+5
        while not ready.exists() and time.monotonic()<until:time.sleep(.02)
        assert ready.exists()
        p.send_signal(sig)
        assert p.wait(timeout=10)==128+sig
        assert receipt.read_text()=="clean"
        r=json.loads(report.read_text())
        assert r["reason"]=="E_SUPERVISOR_SIGNAL" and r["signal"]==sig and r["process_exit"]==0 and r["cleanup"]["clean"] and not r["cleanup"]["remaining"]
    finally:
        if p.poll() is None:p.kill();p.wait()
        cleanup("smartdish-e-"+run+"-1")
