#include "recorder_core.hpp"
int main(int argc,char** argv){
 try{
  const char* domain=std::getenv("ROS_DOMAIN_ID");const char* local=std::getenv("ROS_AUTOMATIC_DISCOVERY_RANGE");
  require(getuid()!=0&&domain&&std::string(domain)=="227"&&local&&std::string(local)=="LOCALHOST","ISOLATED_SCOPE");
  bool full=argc>2&&std::string(argv[2])=="--manifest51";
  require(full?(argc==156):(argc>=4&&(argc-2)%2==0),"USAGE");fs::path out=argv[1];require(fs::is_directory(out)&&fs::is_empty(out),"NEW_OUTPUT_DIR");
  std::vector<Topic> ts;std::set<std::string> names;
  for(int i=full?3:2;i<argc;i+=full?3:2){Topic t{argv[i],argv[i+1],full?argv[i+2]:"sensor"};require(t.topic.rfind("/rtf80_spool_fixture/",0)==0&&t.topic.size()<=512&&names.insert(t.topic).second,"TOPIC");const std::set<std::string> allowed={"rosgraph_msgs/msg/Clock","ros_gz_interfaces/msg/Contacts","sensor_msgs/msg/LaserScan","nav_msgs/msg/Odometry","geometry_msgs/msg/PoseWithCovarianceStamped","tf2_msgs/msg/TFMessage","std_msgs/msg/String"};
   require(full?allowed.count(t.type)>0:(t.type=="rosgraph_msgs/msg/Clock"||t.type=="ros_gz_interfaces/msg/Contacts"),"TYPE");
   require(t.qos=="sensor"||t.qos=="reliable"||t.qos=="transient","QOS");ts.push_back(t);}
  require(full?ts.size()==51:ts.size()<=8,"TOPICS");
  rclcpp::init(0,nullptr);auto node=std::make_shared<rclcpp::Node>("rtf80_native_spool_receiver");
  rclcpp::executors::SingleThreadedExecutor ex;ex.add_node(node);
  Recorder recorder(ts,out);bool measuring=false;std::set<size_t> warmed;std::vector<rclcpp::GenericSubscription::SharedPtr> subs;
  for(size_t i=0;i<ts.size();i++){
   auto qos=rclcpp::QoS(100);
   if(ts[i].qos=="sensor")qos.best_effort();else qos.reliable();
   if(ts[i].qos=="transient")qos.transient_local();else qos.durability_volatile();
   subs.push_back(node->create_generic_subscription(ts[i].topic,ts[i].type,qos,[&,i](std::shared_ptr<rclcpp::SerializedMessage> msg){
    U at=clock_ns(CLOCK_MONOTONIC);
    if(!measuring){warmed.insert(i);if(warmed.size()==ts.size())std::ofstream(out/"warm").put('1');return;}
    const auto& raw=msg->get_rcl_serialized_message();recorder.offer(i,raw.buffer,raw.buffer_length,at);
   }));
  }
  std::ofstream(out/"ready").put('1');U cpu=0,start=0;
  while(rclcpp::ok()&&!recorder.error){
   if(!measuring&&fs::exists(out/"begin")){require(warmed.size()==ts.size(),"WARMUP");measuring=true;cpu=clock_ns(CLOCK_PROCESS_CPUTIME_ID);start=clock_ns(CLOCK_MONOTONIC);std::ofstream(out/"ack").put('1');}
   ex.spin_once(std::chrono::milliseconds(20));
  }
  ex.remove_node(node);subs.clear();node.reset();recorder.close();if(rclcpp::ok())rclcpp::shutdown();
  bool complete=measuring&&!recorder.error&&recorder.dropped==0&&recorder.received==recorder.written&&recorder.written>0;
  std::ofstream r(out/"receipt.json");r<<"{\"scope\":\"RTF80_ISOLATED_NATIVE_SPOOL_NOT_PRODUCT\",\"received\":"<<recorder.received<<",\"written\":"<<recorder.written<<",\"dropped\":"<<recorder.dropped<<",\"queue_high_water\":"<<recorder.high<<",\"queue_bytes_high_water\":"<<recorder.bytes_high<<",\"complete\":"<<(complete?"true":"false")<<",\"cpu_ns\":"<<(measuring?clock_ns(CLOCK_PROCESS_CPUTIME_ID)-cpu:0)<<",\"elapsed_ns\":"<<(measuring?clock_ns(CLOCK_MONOTONIC)-start:0)<<",\"motion_authorization\":\"NONE\"}\n";r.close();
  return complete?0:3;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";if(rclcpp::ok())rclcpp::shutdown();return 2;}
}
