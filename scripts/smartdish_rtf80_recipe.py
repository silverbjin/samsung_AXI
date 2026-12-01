"""Trusted deterministic RTF51 successor recipe. Only isolated fixture paths."""
import shutil,sys
from pathlib import Path
root=Path(sys.argv[1]);templates=Path(__file__).with_name("rtf80_recipe")
for rel in ("scripts/smartdish_e_rtf80_manifest.py","tests/test_smartdish_e_rtf80_manifest.py"):
    p=root/rel
    if p.exists():raise RuntimeError("ALREADY_EXISTS:"+rel)
    shutil.copyfile(templates/Path(rel).name,p)
p=root/"tests/rtf80_native_spool/recorder.cpp";s=p.read_text()
def one(a,b):
    global s
    if s.count(a)!=1:raise RuntimeError("SOURCE_DRIFT:"+a)
    s=s.replace(a,b)
one("struct Topic{std::string topic,type;};","struct Topic{std::string topic,type,qos;};")
one('require(argc>=4&&(argc-2)%2==0,"USAGE");fs::path out=argv[1];',
'''bool full=argc>2&&std::string(argv[2])=="--manifest51";
  require(full?(argc==156):(argc>=4&&(argc-2)%2==0),"USAGE");fs::path out=argv[1];''')
one('for(int i=2;i<argc;i+=2){Topic t{argv[i],argv[i+1]};',
    'for(int i=full?3:2;i<argc;i+=full?3:2){Topic t{argv[i],argv[i+1],full?argv[i+2]:"sensor"};')
one('require(t.type=="rosgraph_msgs/msg/Clock"||t.type=="ros_gz_interfaces/msg/Contacts","TYPE");',
'''const std::set<std::string> allowed={"rosgraph_msgs/msg/Clock","ros_gz_interfaces/msg/Contacts","sensor_msgs/msg/LaserScan","nav_msgs/msg/Odometry","geometry_msgs/msg/PoseWithCovarianceStamped","tf2_msgs/msg/TFMessage","std_msgs/msg/String"};
   require(full?allowed.count(t.type)>0:(t.type=="rosgraph_msgs/msg/Clock"||t.type=="ros_gz_interfaces/msg/Contacts"),"TYPE");
   require(t.qos=="sensor"||t.qos=="reliable"||t.qos=="transient","QOS");''')
one('require(ts.size()<=8,"TOPICS");','require(full?ts.size()==51:ts.size()<=8,"TOPICS");')
one('auto qos=rclcpp::QoS(100).best_effort().durability_volatile();',
'''auto qos=rclcpp::QoS(100);
   if(ts[i].qos=="sensor")qos.best_effort();else qos.reliable();
   if(ts[i].qos=="transient")qos.transient_local();else qos.durability_volatile();''')
p.write_text(s)
