"""Dedicated read-only diagnostic process; not a product launcher."""
import argparse
import json
import os
from pathlib import Path
import signal
import time
import rclpy
from rclpy.signals import SignalHandlerOptions
from smartdish_e_arch_tf_inputs import LatestPoseTf


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True)
    p.add_argument("--robot",default="waffle_pi")
    p.add_argument("--dish",action="append",default=[])
    p.add_argument("--history",action="store_true")
    p.add_argument("--probe-ns",type=int,action="append",default=[])
    a=p.parse_args()
    out=Path(a.out)
    out.mkdir(parents=True,exist_ok=False)
    stop=False
    def on_signal(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,on_signal)
    signal.signal(signal.SIGTERM,on_signal)
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node("smartdish_e_arch_tf_input_shadow")
    try:
        collector=LatestPoseTf(node,[a.robot,*a.dish])
        history=(out/"history.jsonl").open("x") if a.history else None
        last_history=0.
        (out/"ready.json").write_text(json.dumps(dict(scope="SHADOW",robot=a.robot)))
        last=0.
        while not stop:
            rclpy.spin_once(node,timeout_sec=.02)
            now=time.monotonic()
            if now-last>=.025:
                row=collector.snapshot(a.robot,a.probe_ns)
                tmp=out/"snapshot.tmp"
                tmp.write_text(json.dumps(row,sort_keys=True,allow_nan=False))
                os.replace(tmp,out/"snapshot.json")
                last=now
                if history is not None and now-last_history>=.1:
                    history.write(json.dumps(row,sort_keys=True,allow_nan=False)+"\n")
                    last_history=now
    finally:
        if "history" in locals() and history is not None:history.close()
        node.destroy_node()
        rclpy.shutdown()
    return 0

if __name__=="__main__":
    raise SystemExit(main())
