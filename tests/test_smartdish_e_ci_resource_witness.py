"""CI resource witness format; no ROS dependency and no fabricated live proof."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_ci_gazebo_stress import resource_jsonl,rows

def test_resource_rows_roundtrip():
    a={"steady_ns":1,"cpu_pressure":"some avg10=0.01\nfull avg10=0.00"}
    b={"steady_ns":2,"cpu_pressure":None}
    raw=resource_jsonl(a)+resource_jsonl(b)
    assert raw.count("\n")==2
    assert rows(raw)==[a,b]
