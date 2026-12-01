// RTF80 native serialized recorder: isolated fixture only, no robot interfaces.
#include <rclcpp/rclcpp.hpp>
#include <openssl/sha.h>
#include <atomic>
#include <algorithm>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <mutex>
#include <set>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
namespace fs=std::filesystem;
using U=std::uint64_t;
U clock_ns(clockid_t id){timespec t{};if(clock_gettime(id,&t))throw std::runtime_error("CLOCK");return U(t.tv_sec)*1000000000ULL+U(t.tv_nsec);}
void require(bool v,const char* s){if(!v)throw std::runtime_error(s);}
void write_all(FILE* f,const void* p,size_t n){if(n&&fwrite(p,1,n,f)!=n)throw std::runtime_error("WRITE");}
void le(FILE* f,U n,int len){unsigned char b[8];for(int i=0;i<len;i++)b[i]=static_cast<unsigned char>(n>>(8*i));write_all(f,b,len);}
struct Topic{std::string topic,type,qos;};
struct Row{U seq,at;size_t topic;std::vector<unsigned char> bytes;};
struct Recorder{
 const std::vector<Topic>& topics;fs::path out;std::mutex m;std::condition_variable cv;std::deque<Row> q;
 size_t queued_bytes=0,high=0,bytes_high=0;U received=0,dropped=0,written=0;bool done=false;
 std::atomic<bool> error{false};std::thread worker;
 Recorder(const std::vector<Topic>& ts,fs::path dir):topics(ts),out(std::move(dir)){worker=std::thread([this]{write();});}
 void offer(size_t ix,const unsigned char* b,size_t n,U at){
  std::lock_guard<std::mutex> lk(m);++received;
  if(n<4||n>2000000||q.size()>=4096||queued_bytes+n>64*1024*1024||error){++dropped;error=true;return;}
  q.push_back(Row{received,at,ix,std::vector<unsigned char>(b,b+n)});queued_bytes+=n;high=std::max(high,q.size());bytes_high=std::max(bytes_high,queued_bytes);cv.notify_one();
 }
 void write() noexcept {
  FILE* f=nullptr;std::vector<char> buf;try{
   int fd=::open((out/"raw.spool").c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);require(fd>=0,"OPEN");f=fdopen(fd,"wb");if(!f){::close(fd);throw std::runtime_error("FDOPEN");}
   buf.resize(1<<20);require(setvbuf(f,buf.data(),_IOFBF,buf.size())==0,"BUFFER");
   write_all(f,"SDRTF01\n",8);
   for(;;){
    Row r;{std::unique_lock<std::mutex> lk(m);cv.wait(lk,[&]{return done||!q.empty();});if(q.empty()){if(done)break;continue;}r=std::move(q.front());q.pop_front();queued_bytes-=r.bytes.size();}
    const auto& t=topics.at(r.topic);unsigned char h[SHA256_DIGEST_LENGTH];require(SHA256(r.bytes.data(),r.bytes.size(),h)!=nullptr,"HASH");
    le(f,r.seq,8);le(f,r.at,8);le(f,t.topic.size(),4);le(f,t.type.size(),4);le(f,r.bytes.size(),4);write_all(f,h,sizeof(h));write_all(f,t.topic.data(),t.topic.size());write_all(f,t.type.data(),t.type.size());write_all(f,r.bytes.data(),r.bytes.size());++written;
   }
   require(fflush(f)==0&&fsync(fileno(f))==0,"SYNC");int rc=fclose(f);f=nullptr;require(rc==0,"CLOSE");
  }catch(...){error=true;if(f)fclose(f);}
 }
 void close(){ {std::lock_guard<std::mutex> lk(m);done=true;}cv.notify_all();if(worker.joinable())worker.join(); }
 ~Recorder(){close();}
};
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
