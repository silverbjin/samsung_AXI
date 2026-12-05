"""Opt-in A04 launch overlay. Never edit installed or repository launch files."""
import ast
import difflib
import json
from pathlib import Path
from hashlib import sha256

def patch_docking(source):
    """Only patch the two official docking_server declarations; fail closed on drift."""
    tree=ast.parse(source)
    targets=[]
    for node in ast.walk(tree):
        if not isinstance(node,ast.Call):continue
        kw={k.arg:k.value for k in node.keywords if k.arg}
        name=kw.get("name")
        if not isinstance(name,ast.Constant) or name.value!="docking_server":continue
        v=kw.get("remappings")
        if not isinstance(v,ast.Name) or v.id!="remappings":raise RuntimeError("DOCKING_REMAP_SOURCE_DRIFT")
        targets.append(v)
    if len(targets)!=2:raise RuntimeError("DOCKING_DECLARATION_COUNT:"+str(len(targets)))
    lines=source.splitlines(keepends=True)
    for v in sorted(targets,key=lambda q:q.lineno,reverse=True):
        i=v.lineno-1
        if v.lineno!=v.end_lineno:raise RuntimeError("DOCKING_REMAP_MULTILINE")
        lines[i]=lines[i][:v.col_offset]+"remappings + [('cmd_vel', 'cmd_vel_nav')]"+lines[i][v.end_col_offset:]
    patched="".join(lines);ast.parse(patched)
    return patched

NAV_MANAGED_NODES=['controller_server','smoother_server','planner_server','route_server','behavior_server','velocity_smoother','collision_monitor','bt_navigator','waypoint_follower','docking_server']

def patch_navigation_autostart(source):
    """E-only: let the actual navigation manager own one explicit STARTUP.
    Fail closed if official managed node list or manager declarations drift.
    Localization and clearance managers are not changed.
    """
    tree=ast.parse(source)
    assignments=[n.value for n in ast.walk(tree) if isinstance(n,ast.Assign)
                 and any(isinstance(t,ast.Name) and t.id=="lifecycle_nodes" for t in n.targets)]
    if len(assignments)!=1 or ast.literal_eval(assignments[0])!=NAV_MANAGED_NODES:
        raise RuntimeError("NAV_MANAGER_NODE_LIST_DRIFT")
    targets=[]
    for n in ast.walk(tree):
        if not isinstance(n,ast.Call):continue
        kw={k.arg:k.value for k in n.keywords if k.arg}
        name=kw.get("name")
        if not isinstance(name,ast.Constant) or name.value!="lifecycle_manager_navigation":continue
        params=kw.get("parameters")
        if params is None:raise RuntimeError("NAV_MANAGER_AUTOSTART_DRIFT")
        values=[v for d in ast.walk(params) if isinstance(d,ast.Dict)
                for k,v in zip(d.keys,d.values) if isinstance(k,ast.Constant) and k.value=="autostart"]
        if len(values)!=1 or not isinstance(values[0],ast.Name) or values[0].id!="autostart":
            raise RuntimeError("NAV_MANAGER_AUTOSTART_DRIFT")
        targets.append(values[0])
    if len(targets)!=2:raise RuntimeError("NAV_MANAGER_DECLARATION_COUNT")
    lines=source.splitlines(keepends=True)
    for v in sorted(targets,key=lambda q:q.lineno,reverse=True):
        if v.lineno!=v.end_lineno:raise RuntimeError("NAV_MANAGER_AUTOSTART_MULTILINE")
        i=v.lineno-1;lines[i]=lines[i][:v.col_offset]+"False"+lines[i][v.end_col_offset:]
    result="".join(lines);ast.parse(result)
    return result

def patch_localization_autostart(source):
    """P3-only: defer localization manager STARTUP until discovery is stable."""
    tree=ast.parse(source)
    assignments=[n.value for n in ast.walk(tree) if isinstance(n,ast.Assign)
                 and any(isinstance(t,ast.Name) and t.id=="lifecycle_nodes" for t in n.targets)]
    if len(assignments)!=1 or ast.literal_eval(assignments[0])!=['map_server','amcl']:
        raise RuntimeError("LOCALIZATION_MANAGER_NODE_LIST_DRIFT")
    targets=[]
    for n in ast.walk(tree):
        if not isinstance(n,ast.Call):continue
        kw={k.arg:k.value for k in n.keywords if k.arg}
        name=kw.get("name")
        if not isinstance(name,ast.Constant) or name.value!="lifecycle_manager_localization":continue
        params=kw.get("parameters")
        if params is None:raise RuntimeError("LOCALIZATION_MANAGER_AUTOSTART_DRIFT")
        values=[v for d in ast.walk(params) if isinstance(d,ast.Dict)
                for k,v in zip(d.keys,d.values) if isinstance(k,ast.Constant) and k.value=="autostart"]
        if len(values)!=1 or not isinstance(values[0],ast.Name) or values[0].id!="autostart":
            raise RuntimeError("LOCALIZATION_MANAGER_AUTOSTART_DRIFT")
        targets.append(values[0])
    if len(targets)!=2:raise RuntimeError("LOCALIZATION_MANAGER_DECLARATION_COUNT")
    lines=source.splitlines(keepends=True)
    for v in sorted(targets,key=lambda q:q.lineno,reverse=True):
        if v.lineno!=v.end_lineno:raise RuntimeError("LOCALIZATION_MANAGER_AUTOSTART_MULTILINE")
        i=v.lineno-1;lines[i]=lines[i][:v.col_offset]+"False"+lines[i][v.end_col_offset:]
    result="".join(lines);ast.parse(result)
    return result

def patch_nav_composition(source):
    """Change only the two exact restaurant Nav2 bringup arguments."""
    tree=ast.parse(source);targets=[]
    for n in ast.walk(tree):
        if not isinstance(n,ast.Dict):continue
        for k,v in zip(n.keys,n.values):
            if isinstance(k,ast.Constant) and k.value=="use_composition":
                if not isinstance(v,ast.Constant) or v.value!="False":raise RuntimeError("P03_COMPOSITION_PREIMAGE")
                targets.append(v)
    if len(targets)!=2:raise RuntimeError("P03_COMPOSITION_COUNT")
    lines=source.splitlines(keepends=True)
    for v in sorted(targets,key=lambda z:(z.lineno,z.col_offset),reverse=True):
        if v.lineno!=v.end_lineno:raise RuntimeError("P03_COMPOSITION_MULTILINE")
        i=v.lineno-1;lines[i]=lines[i][:v.col_offset]+repr("True")+lines[i][v.end_col_offset:]
    result="".join(lines);ast.parse(result)
    return result

def prepare_launch_overlay(out,clearance_map=None,*,explicit_nav_start=False,passive_rviz=False,rviz_fps=30,explicit_localization_start=False,nav_composition=False):
    if rviz_fps!=30 and not passive_rviz:raise ValueError("QW02_RVIZ_REQUIRES_PASSIVE")
    from ament_index_python.packages import get_package_share_directory
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    nav=Path(get_package_share_directory("nav2_bringup"))/"launch"
    restaurant=Path(get_package_share_directory("restaurant_bringup"))/"launch/navigation.launch.py"
    originals={"nav_navigation":nav/"navigation_launch.py","nav_bringup":nav/"bringup_launch.py","restaurant":restaurant}
    if explicit_localization_start:
        if not explicit_nav_start:raise ValueError("P3_LOCALIZATION_REQUIRES_EXPLICIT_NAV")
        originals["nav_localization"]=nav/"localization_launch.py"
    sources={k:v.read_text() for k,v in originals.items()}
    generated={k:out/(k+".launch.py") for k in originals}
    patched={"nav_navigation":patch_docking(sources["nav_navigation"])}
    if explicit_nav_start:patched["nav_navigation"]=patch_navigation_autostart(patched["nav_navigation"])
    old="os.path.join(launch_dir, 'navigation_launch.py')"
    if sources["nav_bringup"].count(old)!=1:raise RuntimeError("NAV_BRINGUP_SOURCE_DRIFT")
    patched["nav_bringup"]=sources["nav_bringup"].replace(old,repr(str(generated["nav_navigation"])))
    if explicit_localization_start:
        patched["nav_localization"]=patch_localization_autostart(sources["nav_localization"])
        old="os.path.join(launch_dir, 'localization_launch.py')"
        if patched["nav_bringup"].count(old)!=1:raise RuntimeError("LOCALIZATION_BRINGUP_SOURCE_DRIFT")
        patched["nav_bringup"]=patched["nav_bringup"].replace(old,repr(str(generated["nav_localization"])))
    old="os.path.join(nav,'launch','bringup_launch.py')"
    if sources["restaurant"].count(old)!=2:raise RuntimeError("RESTAURANT_LAUNCH_SOURCE_DRIFT")
    patched["restaurant"]=sources["restaurant"].replace(old,repr(str(generated["nav_bringup"])))
    if nav_composition:
        if not explicit_nav_start or not explicit_localization_start:raise ValueError("P03_REQUIRES_EXPLICIT_LIFECYCLE")
        patched["restaurant"]=patch_nav_composition(patched["restaurant"])
    if clearance_map is not None:
        # AMCL stays on /map. A dedicated lifecycle-managed static map supplies
        # global costmap only; never publish two maps to the same ROS topic.
        anchor="return LaunchDescription(["
        if patched["restaurant"].count(anchor)!=1:raise RuntimeError("RESTAURANT_LAUNCH_LIST_DRIFT")
        extra=(
            anchor+"\n"
            "        Node(package='nav2_map_server',executable='map_server',name='a04_clearance_map_server',\n"
            "             parameters=[{'yaml_filename':"+repr(str(Path(clearance_map).resolve()))+
            ", 'topic_name':'/a04/clearance_map','frame_id':'map','use_sim_time':True}],output='screen'),\n"
            "        Node(package='nav2_lifecycle_manager',executable='lifecycle_manager',name='a04_clearance_lifecycle',\n"
            "             parameters=[{'use_sim_time':False,'autostart':True,'node_names':['a04_clearance_map_server']}],output='screen'),\n")
        patched["restaurant"]="from launch_ros.actions import Node\n"+patched["restaurant"].replace(anchor,extra)
    rviz_receipt=None
    if passive_rviz:
        from smartdish_e_rtf07_passive_rviz import prepare
        rviz_receipt=prepare(nav.parent/"rviz/nav2_default_view.rviz",out,fps=rviz_fps)
        anchor="launch_arguments={'use_sim_time':'true'}.items()"
        if patched["restaurant"].count(anchor)!=1:raise RuntimeError("RTF07_RVIZ_LAUNCH_DRIFT")
        patched["restaurant"]=patched["restaurant"].replace(anchor,"launch_arguments={'use_sim_time':'true','rviz_config':"+repr(str(out/"passive.rviz"))+"}.items()")
    manifest={}
    for k in originals:
        ast.parse(patched[k])
        (out/(k+".original.py")).write_text(sources[k])
        generated[k].write_text(patched[k])
        (out/(k+".diff")).write_text("".join(difflib.unified_diff(sources[k].splitlines(True),patched[k].splitlines(True),fromfile=str(originals[k]),tofile=str(generated[k]))))
        manifest[k]={"installed_path":str(originals[k]),"source_sha256":sha256(sources[k].encode()).hexdigest(),"generated_sha256":sha256(patched[k].encode()).hexdigest()}
        if originals[k].read_text()!=sources[k]:raise RuntimeError("INSTALLED_SOURCE_MUTATED")
    if nav_composition:manifest["nav_composition"]=dict(scope="OFFICIAL_NAV2_CONTAINER_ONLY",use_composition=True,intra_process_override=False,explicit_nav_start=True,explicit_localization_start=True,product_acceptance=False)
    if rviz_receipt is not None:manifest["passive_rviz"]=rviz_receipt
    (out/"launch_overlay_manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    return generated["restaurant"],manifest
