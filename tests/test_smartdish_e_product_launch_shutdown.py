import sys,signal,subprocess
from pathlib import Path
from unittest.mock import Mock
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_launch_shutdown import audit_children,stop_launch
START="[INFO] [robot_state_publisher-4]: process started with pid [887]"
INT="[INFO] [robot_state_publisher-4]: sending signal 'SIGINT' to process[robot_state_publisher-4]"
def death(code):
    return f"[ERROR] [robot_state_publisher-4]: process has died [pid 887, exit code {code}, cmd 'robot_state_publisher']."
@pytest.mark.parametrize("tail,ok",[
    (INT+"\n"+death(-2),True),
    ("[INFO] [robot_state_publisher-4]: process has finished cleanly [pid 887]",True),
    (death(-2),False),(INT+"\n"+death(-9),False),(INT+"\n"+death(-6),False),
    (INT+"\n"+death(-11),False),(INT,False),
    (INT+"\n"+death(-2)+"\n[gazebo-3] Segmentation fault",False),
    (INT+"\n"+death(-2).replace("pid 887","pid 888"),False)])
def test_child_exit(tail,ok):
    assert audit_children(START+"\n"+tail)["pass"] is ok
def fake_processes(monkeypatch,remaining):
    import smartdish_e_product_launch_shutdown as h
    root=dict(pid=123,ppid=1,start_ticks=1)
    ruby=dict(pid=124,ppid=123,start_ticks=2)
    server=dict(pid=125,ppid=124,start_ticks=3)
    rsp=dict(pid=126,ppid=123,start_ticks=4)
    rows={x["pid"]:x for x in (root,ruby,server,rsp)}
    monkeypatch.setenv("SMARTDISH_E_SESSION_TOKEN","test")
    monkeypatch.setattr(h,"owned_identities",Mock(side_effect=[rows,*remaining]))
    monkeypatch.setattr(h,"process_identity",lambda pid,token:rows.get(pid))
    kill=Mock();group=Mock()
    monkeypatch.setattr(h.os,"kill",kill);monkeypatch.setattr(h.os,"killpg",group)
    return kill,group
GZ="[INFO] [gazebo-3]: process started with pid [124]"
def test_launch_owns_signal(monkeypatch):
    p=Mock(pid=123,returncode=0);p.poll.return_value=None;p.wait.return_value=0
    kill,group=fake_processes(monkeypatch,[{}])
    receipt={}
    assert stop_launch(p,GZ,receipt)=={"exit":0,"forced":False}
    p.send_signal.assert_called_once_with(signal.SIGINT)
    kill.assert_called_once_with(125,signal.SIGINT);group.assert_not_called()
    assert receipt["all_writers_exited"] and receipt["remaining"]==[]
def test_nested_writer_must_exit(monkeypatch):
    p=Mock(pid=123,returncode=0);p.poll.return_value=None;p.wait.return_value=0
    survivor={125:dict(pid=125,ppid=1,start_ticks=3)}
    kill,group=fake_processes(monkeypatch,[survivor])
    times=iter([0.,1.,21.,21.])
    receipt={}
    assert stop_launch(p,GZ,receipt,now=lambda:next(times))=={"exit":0,"forced":True}
    assert not receipt["all_writers_exited"] and receipt["remaining"]==list(survivor.values())
def test_timeout_remains_forced(monkeypatch):
    p=Mock(pid=123,returncode=-9);p.poll.return_value=None;p.wait.side_effect=[subprocess.TimeoutExpired("launch",20),-9]
    kill,group=fake_processes(monkeypatch,[{}])
    receipt={}
    assert stop_launch(p,GZ,receipt)=={"exit":-9,"forced":True}
    group.assert_called_once_with(123,signal.SIGKILL)
    assert not receipt["all_writers_exited"]

def test_wait_bridge_exit_observes_exact_identity(monkeypatch):
    import smartdish_e_product_launch_shutdown as h
    row={"pid":90,"ppid":80,"start_ticks":1}
    monkeypatch.setattr(h,"process_identity",Mock(side_effect=[row,None]))
    times=iter([1.,1.01,1.06])
    result=h.wait_bridge_exit(row,"token",20.,now=lambda:next(times),sleep=lambda _:None)
    assert result["observed_exit"] and result["pid"]==90

def test_wait_bridge_exit_is_bounded(monkeypatch):
    import smartdish_e_product_launch_shutdown as h
    row={"pid":90,"ppid":80,"start_ticks":1}
    monkeypatch.setattr(h,"process_identity",lambda *args:row)
    times=iter([1.,3.])
    result=h.wait_bridge_exit(row,"token",20.,now=lambda:next(times),sleep=lambda _:None)
    assert not result["observed_exit"]
