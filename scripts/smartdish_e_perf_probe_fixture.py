#!/usr/bin/env python3
"""Isolated no-robot Gazebo smoke; no product launch, no ROS actions."""
import argparse, hashlib, json, os, signal, subprocess, tempfile, time, uuid
from pathlib import Path
from smartdish_e_perf_probe import ProbeChild
SDF="""<sdf version="1.8"><world name="perf_fixture">
<physics name="p" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>1</real_time_factor></physics>
<plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
<plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>
<model name="floor"><static>true</static><link name="l"><collision name="c"><geometry><box><size>4 4 0.1</size></box></geometry></collision><sensor name="contact" type="contact"><always_on>true</always_on><update_rate>50</update_rate><contact><collision>c</collision><topic>/smartdish/a04/contact/c000</topic></contact></sensor></link></model>
<model name="ball"><pose>0 0 0.2 0 0 0</pose><link name="l"><inertial><mass>1</mass><inertia><ixx>0.004</ixx><iyy>0.004</iyy><izz>0.004</izz></inertia></inertial><collision name="c"><geometry><sphere><radius>0.1</radius></sphere></geometry></collision></link></model>
</world></sdf>"""
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-sha",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    run="fixture_"+uuid.uuid4().hex
    os.environ["GZ_PARTITION"]="smartdish_perf_fixture_"+run
    with tempfile.TemporaryDirectory(prefix="smartdish-perf-") as td:
        root=Path(td);world=root/"fixture.sdf";world.write_text(SDF)
        with (root/"gz.log").open("w+") as log:
            proc=subprocess.Popen(["gz","sim","-s","-r",str(world)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            result=None
            try:
                time.sleep(3)
                if proc.poll() is not None:raise RuntimeError("FIXTURE_EARLY_EXIT")
                child=ProbeChild(root,a.source_sha,run,"perf_fixture",["/smartdish/a04/contact/c000"])
                child.start()
                try:time.sleep(10)
                finally:child_receipt=child.close()
                result=json.loads((root/"perf_native.json").read_text())
                result["probe_child_receipt"]=child_receipt
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGINT)
                    try:proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                if result is not None:
                    result["fixture_only"]=True;result["fixture_server_exit"]=proc.returncode
                    result["fixture_world_sha256"]=hashlib.sha256(world.read_bytes()).hexdigest()
                    result["fixture_contact_seen"]=result["contacts"]["/smartdish/a04/contact/c000"]["count"]>0
                    log.seek(0);result["fixture_log_tail"]=log.read()[-3000:]
                    with a.out.open("x") as f:json.dump(result,f,allow_nan=False,separators=(",",":"))
    print(json.dumps({k:result[k] for k in ("run_id","status","native_stats_received","fixture_contact_seen","fixture_server_exit","contacts","callback_errors")}))
    return 0 if result["status"]=="MEASURED_REVIEW_REQUIRED" and result["fixture_contact_seen"] and result["probe_child_receipt"]["status"]=="MEASURED_REVIEW_REQUIRED" and result["stop_requested"] and proc.returncode in (0,-signal.SIGINT,130) else 3
if __name__=="__main__":raise SystemExit(main())
