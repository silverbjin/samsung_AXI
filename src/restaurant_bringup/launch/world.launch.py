"""S1 baseline: local SDF + unmodified official Jazzy Waffle Pi model.

The bridge YAML intentionally differs from ROBOTIS default: ROS2 Jazzy/Nav2
publishes geometry_msgs/Twist, while the original Waffle Pi YAML says TwistStamped.
"""
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import AppendEnvironmentVariable, DeclareLaunchArgument, IncludeLaunchDescription, GroupAction, SetEnvironmentVariable, SetLaunchConfiguration, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def owner_route_scope():
    if os.environ.get("SMARTDISH_E_MVP_OFF_ACCEPTANCE_PROFILE") is not None:
        return (os.environ.get("SMARTDISH_E_MVP_OFF_ACCEPTANCE_PROFILE")=="MVP_OFF_ACCEPTANCE_V1"
                and os.environ.get("SMARTDISH_E_OWNER_CONSENT")=="YES-E-OFF-TEST-GO"
                and bool(os.environ.get("WSL_DISTRO_NAME")) and not os.environ.get("GITHUB_ACTIONS")
                and os.environ.get("CI","").lower()!="true"
                and not any(k in os.environ for k in ("SMARTDISH_MVP_I3_LIVE_ROUTE","SMARTDISH_E_MVP_OWNER_ECM_DIAG","SMARTDISH_E_SENTINELX_DEV_OFF","SMARTDISH_E_SENTINELX_OFF_PROFILE")))
    return os.environ.get("SMARTDISH_MVP_I3_LIVE_ROUTE")=="1"

def bridge_nodes(context):
    """Validate the exact diagnostic YAML partition before creating either bridge."""
    cfg=LaunchConfiguration("bridge_config").perform(context)
    raw=os.environ.get("SMARTDISH_I5_BRIDGE_SPLIT_MANIFEST")
    if raw is None:
        return [Node(package="ros_gz_bridge",executable="parameter_bridge",parameters=[{"config_file":cfg}],output="screen")]
    import json,hashlib,yaml
    from pathlib import Path
    p=Path(raw)
    if not (p.is_absolute() and p.name=="bridge_split_manifest.json" and not p.is_symlink() and owner_route_scope() and os.environ.get("SMARTDISH_E_MODEL_MODE")=="off" and os.environ.get("SMARTDISH_I5_SERVER_PROBE_SO")):raise RuntimeError("BRIDGE_SPLIT_SCOPE")
    m=json.loads(p.read_text());original=Path(cfg);core=p.parent/"bridge_core.yaml";contact=p.parent/"bridge_contact.yaml"
    if original.resolve()!= (p.parent/"live_bridge.yaml").resolve() or m["source_sha"]!=os.environ.get("SMARTDISH_E_SOURCE_SHA") or m["run_id"]!=os.environ.get("SMARTDISH_E_OWNER_PRODUCT_RUN") or m["scope"]!="CONTACT_ONLY_SEPARATE_BRIDGE_V1" or m["product_acceptance"] is not False:raise RuntimeError("BRIDGE_SPLIT_ID")
    for q,k in ((original,"original_sha256"),(core,"core_sha256"),(contact,"contact_sha256")):
        if q.is_symlink() or hashlib.sha256(q.read_bytes()).hexdigest()!=m[k]:raise RuntimeError("BRIDGE_SPLIT_HASH")
    rows,a,b=[yaml.safe_load(q.read_text()) for q in (original,core,contact)]
    names={f"/smartdish/a04/contact/c{i:03}" for i in range(28)}
    if len(rows)!=46 or len({x["ros_topic_name"] for x in rows})!=46 or a!=[x for x in rows if x["ros_topic_name"] not in names] or b!=[x for x in rows if x["ros_topic_name"] in names] or len(a)!=18 or len(b)!=28 or any(x["direction"]!="GZ_TO_ROS" for x in b):raise RuntimeError("BRIDGE_SPLIT_PARITY")
    return [Node(package="ros_gz_bridge",executable="parameter_bridge",name=n,parameters=[{"config_file":str(q)}],output="screen") for q,n in ((core,"ros_gz_bridge"),(contact,"ros_gz_bridge_contact"))]

def generate_launch_description():
    robotis = get_package_share_directory('turtlebot3_gazebo')
    here = get_package_share_directory('restaurant_bringup')
    world_pkg = get_package_share_directory('restaurant_world')
    gz_sim = get_package_share_directory('ros_gz_sim')
    world_file = os.path.join(world_pkg, 'worlds', 'restaurant.sdf')
    robot_default = os.path.join(robotis, 'models', 'turtlebot3_waffle_pi', 'model.sdf')
    robot_urdf = os.path.join(robotis, 'urdf', 'turtlebot3_waffle_pi.urdf')
    with open(robot_urdf, encoding='utf-8') as f:
        description = f.read()
    robot_sdf = LaunchConfiguration('robot_sdf')
    gui = LaunchConfiguration('gui')
    server=IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(gz_sim, 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': ['-r -s -v2 ', LaunchConfiguration('world_file')], 'on_exit_shutdown': 'true'}.items())
    probe=os.environ.get('SMARTDISH_I5_SERVER_PROBE_SO')
    if probe is not None:
        trace=os.environ.get('SMARTDISH_I5_SERVER_PROBE_TRACE','')
        dart=os.environ.get('SMARTDISH_I5_SERVER_PROBE_DART','')
        if not owner_route_scope() or os.environ.get('SMARTDISH_E_MODEL_MODE')!='off' or not os.path.isabs(trace) or not os.path.isfile(probe) or not os.path.isfile(dart) or os.environ.get('LD_PRELOAD'):
            raise RuntimeError('I5_SERVER_PROBE_SCOPE')
        server_actions=[SetEnvironmentVariable('LD_PRELOAD',probe),SetEnvironmentVariable('I5_TRACE',trace),SetEnvironmentVariable('I5_DART',dart)]
        partition=os.environ.get("SMARTDISH_I5_P04_LAUNCH_PARTITION")
        if partition is not None:
            if partition!="1":raise RuntimeError("P04_LAUNCH_PARTITION_SCOPE")
            server_actions.append(SetLaunchConfiguration("launch-prefix","/usr/bin/taskset -c 0-15"))
        server=GroupAction(scoped=True,actions=server_actions+[server])
    elif os.environ.get("SMARTDISH_I5_P04_LAUNCH_PARTITION") is not None:
        raise RuntimeError("P04_SERVER_PROBE_REQUIRED")
    return LaunchDescription([
        DeclareLaunchArgument('robot_sdf', default_value=robot_default),
        DeclareLaunchArgument('gui', default_value='true'),
        # S7 explicit startup scene; default is the original immutable S5/S6 world.
        DeclareLaunchArgument('world_file', default_value=world_file),
        # Optional S6 RGB-on-demand mode; default preserves accepted S5.
        DeclareLaunchArgument('bridge_config',default_value=os.path.join(here,'config','bridge.yaml')),
        # Separate S6 viewpoint-only smoke, not a navigation Goal.
        DeclareLaunchArgument('spawn_x',default_value='-2.60'),
        DeclareLaunchArgument('spawn_y',default_value='-2.20'),
        DeclareLaunchArgument('spawn_yaw',default_value='0'),
        DeclareLaunchArgument('vision_camera_offset_z',default_value='0'),
        # S6/WSLg opt-in only. S5 original GUI behavior is the default.
        DeclareLaunchArgument('s6_gui_xcb',default_value='false'),
        DeclareLaunchArgument('s6_gui_exit_shutdown',default_value='true'),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(robotis, 'models')),
        server,
        GroupAction(
            scoped=True,
            condition=IfCondition(gui),
            actions=[
                # Keep Qt workaround local to the Gazebo GUI launch scope.
                SetEnvironmentVariable(name='QT_QPA_PLATFORM',value='xcb',
                    condition=IfCondition(LaunchConfiguration('s6_gui_xcb'))),
                IncludeLaunchDescription(
                    PythonLaunchDescriptionSource(os.path.join(gz_sim,'launch','gz_sim.launch.py')),
                    launch_arguments={'gz_args':'-g -v2',
                        'on_exit_shutdown':LaunchConfiguration('s6_gui_exit_shutdown')}.items()),
            ]),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': description, 'use_sim_time': True}], output='screen'),
        Node(package='ros_gz_sim', executable='create', name='waffle_pi_spawner',
             arguments=['-name', 'waffle_pi', '-file', robot_sdf,
                        '-x', LaunchConfiguration('spawn_x'),
                        '-y', LaunchConfiguration('spawn_y'),
                        '-Y', LaunchConfiguration('spawn_yaw'), '-z', '0.02'], output='screen'),
        OpaqueFunction(function=bridge_nodes),
        # S2 RGB-D optical TF. Harmless in S1 even if RGB-D sensor not generated yet.
        Node(package='tf2_ros', executable='static_transform_publisher',
             arguments=['--x', '0', '--y', '0', '--z', LaunchConfiguration('vision_camera_offset_z'),
                        '--roll', '-1.57079632679', '--pitch', '0', '--yaw', '-1.57079632679',
                        '--frame-id', 'camera_link', '--child-frame-id', 'restaurant_rgbd_optical'],
             output='screen'),
    ])
