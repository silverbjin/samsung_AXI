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
def test_launch_owns_signal(monkeypatch):
    p=Mock(pid=123);p.poll.return_value=None;p.wait.return_value=0
    kill=Mock();monkeypatch.setattr("os.killpg",kill)
    assert stop_launch(p)=={"exit":0,"forced":False}
    p.send_signal.assert_called_once_with(signal.SIGINT);p.wait.assert_called_once_with(timeout=20);kill.assert_not_called()
def test_timeout_remains_forced(monkeypatch):
    p=Mock(pid=123);p.poll.return_value=None;p.wait.side_effect=[subprocess.TimeoutExpired("launch",20),-9]
    kill=Mock();monkeypatch.setattr("os.killpg",kill)
    assert stop_launch(p)=={"exit":-9,"forced":True}
    kill.assert_called_once_with(123,signal.SIGKILL)
