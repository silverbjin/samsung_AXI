"""Owner OFF-only passive RViz candidate; preserve Gazebo GUI and strict shutdown."""
import hashlib,json,os
from pathlib import Path
FLAG="SMARTDISH_E_RTF07_PASSIVE_RVIZ"
POLICY="OWNER_OFF_PASSIVE_RVIZ_V1"
FPS_FLAG="SMARTDISH_E_QW02_RVIZ_FPS"
FPS_POLICY="OWNER_OFF_PASSIVE_RVIZ_10FPS_V1"
TOOLS=("rviz_default_plugins/MoveCamera","rviz_default_plugins/Select","rviz_default_plugins/FocusCamera","rviz_default_plugins/Measure")
def need(v,m):
    if not v:raise ValueError(m)
def requested(env):
    v=env.get(FLAG,"0");need(v in ("0","1"),"RTF07_RVIZ_FLAG")
    fps=frame_rate(env);need(fps==30 or v=="1","QW02_RVIZ_REQUIRES_PASSIVE")
    return v=="1"
def frame_rate(env):
    v=env.get(FPS_FLAG,"30");need(v in ("30","10"),"QW02_RVIZ_FPS_FLAG");return int(v)
def admit(owner,*,product,ai_off):
    need(owner is not None and product and ai_off and requested(os.environ),"RTF07_RVIZ_OWNER_OFF_ONLY")
    from smartdish_e_perf_owner_admission import require_candidate
    require_candidate(owner,product=True)
def digest(b):return hashlib.sha256(b).hexdigest()
def render(raw,*,fps=30):
    need(type(fps) is int and fps in (30,10),"QW02_RVIZ_FPS")
    import yaml
    cfg=yaml.safe_load(raw)
    need(isinstance(cfg,dict) and isinstance(cfg["Panels"],list) and isinstance(cfg["Visualization Manager"],dict),"RTF07_RVIZ_SCHEMA")
    old=cfg["Panels"];cfg["Panels"]=[x for x in old if x["Class"].startswith("rviz_common/")]
    removed=[x["Class"] for x in old if x not in cfg["Panels"]]
    vm=cfg["Visualization Manager"]
    def passive(rows):
        return [dict(x,Displays=passive(x["Displays"])) if "Displays" in x else x for x in rows if x["Class"].startswith(("rviz_default_plugins/","rviz_common/"))]
    vm["Displays"]=passive(vm["Displays"])
    vm["Tools"]=[x for x in vm["Tools"] if x["Class"] in TOOLS]
    need("nav2_rviz_plugins/Selector" in removed and all(x["Class"] in TOOLS for x in vm["Tools"]),"RTF07_RVIZ_SOURCE_DRIFT")
    need(any(x["Class"]=="rviz_default_plugins/RobotModel" for x in vm["Displays"]) and any(x["Class"]=="rviz_default_plugins/Map" for x in vm["Displays"]) and any(x["Class"]=="rviz_default_plugins/TF" for x in vm["Displays"]),"RTF07_RVIZ_DISPLAY_CONTRACT")
    if fps==10:
        opt=vm.get("Global Options");need(isinstance(opt,dict) and opt.get("Frame Rate")==30,"QW02_RVIZ_SOURCE_RATE_DRIFT")
        opt["Frame Rate"]=10
    return yaml.safe_dump(cfg,sort_keys=False).encode(),removed
def receipt(raw,generated,removed,fps):
    r=dict(policy=POLICY,source_sha256=digest(raw),generated_sha256=digest(generated),removed_panels=removed,motion_authorization="NONE")
    if fps==10:r.update(policy=FPS_POLICY,frame_rate=10)
    return r
def prepare(installed,out,*,fps=30):
    installed=Path(installed);out=Path(out)
    raw=installed.read_bytes();generated,removed=render(raw,fps=fps)
    (out/"rviz.original.rviz").write_bytes(raw);(out/"passive.rviz").write_bytes(generated)
    r=receipt(raw,generated,removed,fps)
    (out/"passive_rviz_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    need(installed.read_bytes()==raw,"RTF07_RVIZ_INSTALLED_MUTATED")
    return r
def verify(session,e,mode):
    p=Path(session)/"static/launch_overlay"
    r=p/"passive_rviz_receipt.json"
    if not e.get("passive_rviz_requested"):
        need(not r.exists() and "passive_rviz" not in e["launch_overlay"] and "qw02_rviz_fps" not in e,"RTF07_RVIZ_UNDECLARED")
        return None
    need(mode=="off" and "gui:=true" in e["launch_argv"],"RTF07_RVIZ_ARCHIVE_SCOPE")
    fps=e.get("qw02_rviz_fps",30);need("qw02_rviz_fps" not in e or (type(fps) is int and fps==10),"QW02_RVIZ_EVIDENCE_FPS")
    raw=(p/"rviz.original.rviz").read_bytes();generated,removed=render(raw,fps=fps)
    expected=receipt(raw,generated,removed,fps)
    need(json.loads(r.read_text())==expected==e["launch_overlay"]["passive_rviz"] and (p/"passive.rviz").read_bytes()==generated,"RTF07_RVIZ_RECEIPT")
    launch=(p/"restaurant.launch.py").read_text()
    need(digest(launch.encode())==e["launch_overlay"]["restaurant"]["generated_sha256"] and launch.count("'rviz_config':")==1 and "/passive.rviz" in launch,"RTF07_RVIZ_LAUNCH_BINDING")
    return expected
