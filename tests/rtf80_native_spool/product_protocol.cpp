// RTF04 native product-protocol candidate. CI fixture or explicit Owner OFF.
// No publishers, service clients, actions, or control authority.
#include "recorder_core.hpp"
#include <map>
#include <cctype>
#include <regex>
#include <iomanip>
#include <sstream>
#include <openssl/evp.h>
static std::string env(const char* k){const char* v=std::getenv(k);return v?v:"";}
static void atomic_text(const fs::path& path,const std::string& data){
 auto tmp=path;tmp+=".tmp";
 std::ofstream f(tmp,std::ios::out|std::ios::trunc);require(bool(f),"RECEIPT_OPEN");f<<data<<"\n";f.close();require(bool(f),"RECEIPT_WRITE");fs::rename(tmp,path);
}
static std::string hash_file(const fs::path& path){
 std::ifstream f(path,std::ios::binary);require(bool(f),"SPOOL_HASH_OPEN");
 auto ctx=std::unique_ptr<EVP_MD_CTX,decltype(&EVP_MD_CTX_free)>(EVP_MD_CTX_new(),EVP_MD_CTX_free);
 require(ctx&&EVP_DigestInit_ex(ctx.get(),EVP_sha256(),nullptr)==1,"SPOOL_HASH_INIT");
 std::vector<char> buf(1<<20);
 while(f.read(buf.data(),buf.size())||f.gcount())require(EVP_DigestUpdate(ctx.get(),buf.data(),f.gcount())==1,"SPOOL_HASH_UPDATE");
 require(f.eof()&&!f.bad(),"SPOOL_HASH_READ");
 unsigned char h[EVP_MAX_MD_SIZE];unsigned int n=0;require(EVP_DigestFinal_ex(ctx.get(),h,&n)==1&&n==32,"SPOOL_HASH_FINAL");
 std::ostringstream s;for(unsigned i=0;i<n;++i)s<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(h[i]);return s.str();
}
static bool startup_topic(const std::string& t){return t=="/clock"||t=="/scan"||t=="/odom"||t=="/smartdish/product/gz_pose/waffle_pi"||t.rfind("/smartdish/a04/contact/",0)==0;}
static std::map<std::string,std::pair<std::string,std::string>> expected(){
 std::map<std::string,std::pair<std::string,std::string>> m;
 auto a=[&](const std::string& t,const std::string& y,const std::string& q){m.emplace(t,std::make_pair(y,q));};
 a("/scan","sensor_msgs/msg/LaserScan","sensor");a("/odom","nav_msgs/msg/Odometry","sensor");a("/clock","rosgraph_msgs/msg/Clock","sensor");a("/amcl_pose","geometry_msgs/msg/PoseWithCovarianceStamped","sensor");a("/tf","tf2_msgs/msg/TFMessage","sensor");a("/tf_static","tf2_msgs/msg/TFMessage","transient");
 for(auto n:{"waffle_pi","smartdish_product_dish_00","smartdish_product_dish_01","smartdish_product_dish_02"})a(std::string("/smartdish/product/gz_pose/")+n,"tf2_msgs/msg/TFMessage","sensor");
 for(auto n:{"request","status","nav_goal","nav_result","dish_transfer_request","dish_transfer_result","capture_request","capture_result","ai_check_request","stability","staff_confirm","nav_cancel_request","nav_cancel_result"})a(std::string("/collection/")+n,"std_msgs/msg/String","reliable");
 return m;
}
int main(int argc,char** argv){
 try{
  require(env("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","RTF04_LOCAL_SCOPE");
  bool fixture=env("SMARTDISH_RTF04_PROTOCOL_FIXTURE")=="1";
  bool owner=env("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER")=="1";
  bool ci_off=env("SMARTDISH_E_RTF04_CI_NATIVE_RECORDER")=="1";
  require(int(fixture)+int(owner)+int(ci_off)==1&&argc==157,"RTF04_MODE");
  require(ci_off||getuid()!=0,"RTF04_NONROOT_SCOPE");
  fs::path out=argv[1];std::string source=argv[2],run=argv[3];
  require(std::regex_match(source,std::regex("[0-9a-f]{40}")),"RTF04_SOURCE");
  if(fixture){
   require(env("ROS_DOMAIN_ID")=="229"&&env("GITHUB_ACTIONS")=="true"&&env("CI")=="true"&&fs::exists("/.dockerenv")&&env("WSL_DISTRO_NAME").empty()&&env("SMARTDISH_E_OWNER_CONSENT").empty()&&std::regex_match(run,std::regex("[0-9]+"))&&source==env("GITHUB_SHA")&&run==env("GITHUB_RUN_ID"),"RTF04_FIXTURE_SCOPE");
  }else if(ci_off){
   std::string attempt=env("GITHUB_RUN_ATTEMPT");if(attempt.empty())attempt="1";
   require(fs::exists("/.dockerenv")&&env("GITHUB_ACTIONS")=="true"&&env("CI")=="true"&&env("WSL_DISTRO_NAME").empty()&&env("SMARTDISH_E_OWNER_CONSENT").empty()&&env("ROS_DOMAIN_ID")=="198"&&env("SMARTDISH_E_CI_PRODUCT_OFF")=="1"&&env("SMARTDISH_E_CI_SYNTHETIC_L2").empty()&&std::regex_match(run,std::regex("[0-9]+"))&&source==env("GITHUB_SHA")&&run==env("GITHUB_RUN_ID")&&env("GZ_PARTITION")=="smartdish_a04_e_"+run+"_off"&&env("SMARTDISH_E_SESSION_TOKEN")=="smartdish-e-"+run+"-"+attempt&&env("SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE")=="1"&&env("SMARTDISH_E_ARCH_CONTACT_NATIVE")=="1"&&env("SMARTDISH_E_ARCH_LIVE_SHADOW")=="1"&&env("SMARTDISH_E_ARCH_SAFETY_SHADOW")=="1"&&env("SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW")=="1","RTF04_CI_PRODUCT_SCOPE");
   for(auto flag:{"SMARTDISH_E_ARCH_NEGATIVE_L2","SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE","SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE","SMARTDISH_E_ARCH_PREACCEPT_L2","SMARTDISH_E_COLD_SLOT"})require(env(flag).empty(),"RTF04_CI_SCOPE_CONFLICT");
  }else{
   std::ifstream k("/proc/sys/kernel/osrelease");std::string kernel;std::getline(k,kernel);
   std::transform(kernel.begin(),kernel.end(),kernel.begin(),[](unsigned char c){return std::tolower(c);});
   const auto domain=env("ROS_DOMAIN_ID");
   require(!fs::exists("/.dockerenv")&&env("GITHUB_ACTIONS").empty()&&env("CI")!="true"&&!env("WSL_DISTRO_NAME").empty()&&kernel.find("microsoft")!=std::string::npos&&std::regex_match(domain,std::regex("[0-9]{2,3}"))&&std::stoi(domain)>=80&&std::stoi(domain)<=179&&std::regex_match(run,std::regex("[0-9]{8}T[0-9]{6}Z-[0-9]+"))&&env("SMARTDISH_E_MODEL_MODE")=="off"&&env("SMARTDISH_E_OWNER_CONSENT")=="YES-E-OFF-TEST-GO"&&env("SMARTDISH_E_SOURCE_SHA")==source&&env("SMARTDISH_E_OWNER_RELEASE_SHA")==source&&env("SMARTDISH_E_OWNER_PRODUCT_RUN")==run&&env("SMARTDISH_E_SESSION_TOKEN")=="smartdish-e-owner-"+run&&env("GZ_PARTITION")=="smartdish_a04_owner_"+run&&env("SMARTDISH_E_RTF80_MEASURE")=="1"&&env("SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE")=="1"&&env("SMARTDISH_E_ARCH_OWNER_OBSERVATION")=="1"&&env("SMARTDISH_E_CI_PRODUCT_OFF").empty()&&env("SMARTDISH_E_CI_SYNTHETIC_L2").empty(),"RTF04_OWNER_SCOPE");
  }
  require(fs::is_directory(out)&&!fs::is_symlink(out)&&!fs::exists(out/"raw.spool")&&!fs::exists(out/"ready.json")&&!fs::exists(out/"native_receipt.json"),"RTF04_OUTPUT");
  auto want=expected();std::set<std::string> names;std::vector<Topic> ts;size_t contacts=0;
  for(int i=4;i<argc;i+=3){
   Topic t{argv[i],argv[i+1],argv[i+2]};require(names.insert(t.topic).second,"RTF04_DUPLICATE");
   auto it=want.find(t.topic);
   if(it!=want.end()){require(it->second==std::make_pair(t.type,t.qos),"RTF04_TOPIC_QOS");want.erase(it);}
   else{require(std::regex_match(t.topic,std::regex("/smartdish/a04/contact/c[0-9]{3}"))&&t.type=="ros_gz_interfaces/msg/Contacts"&&t.qos=="sensor","RTF04_TOPIC");++contacts;}
   ts.push_back(t);
  }
  require(ts.size()==51&&contacts==28&&want.empty(),"RTF04_MANIFEST");
  const std::string identity="\"source_sha\":\""+source+"\",\"run_id\":\""+run+"\",\"motion_authorization\":\"NONE\"";
  const std::string scope=std::string("\"scope\":\"")+(fixture?"RTF04_ISOLATED_PRODUCT_PROTOCOL":ci_off?"CI_OFF_NATIVE_RAW_SPOOL_CANDIDATE":"OWNER_NATIVE_RAW_SPOOL_CANDIDATE")+"\",";
  rclcpp::init(0,nullptr);auto node=std::make_shared<rclcpp::Node>("smartdish_e_rtf04_native_protocol");
  rclcpp::executors::SingleThreadedExecutor ex;ex.add_node(node);Recorder rec(ts,out);
  std::map<std::string,std::pair<U,U>> seen;std::vector<rclcpp::GenericSubscription::SharedPtr> subs;
  for(size_t i=0;i<ts.size();++i){
   auto qos=rclcpp::QoS(100);
   if(ts[i].qos=="sensor")qos.best_effort();else qos.reliable();
   if(ts[i].qos=="transient")qos.transient_local();else qos.durability_volatile();
   subs.push_back(node->create_generic_subscription(ts[i].topic,ts[i].type,qos,[&,i](std::shared_ptr<rclcpp::SerializedMessage> msg){
    U at=clock_ns(CLOCK_MONOTONIC);const auto& raw=msg->get_rcl_serialized_message();
    if(rec.offer(i,raw.buffer,raw.buffer_length,at)&&startup_topic(ts[i].topic)){auto& x=seen[ts[i].topic];++x.first;x.second=at;}
   }));
  }
  std::ostringstream ready;ready<<"{"<<scope<<identity<<",\"topics\":[";bool first=true;
  for(const auto& t:names){if(!first)ready<<",";first=false;ready<<"\""<<t<<"\"";}ready<<"]}";atomic_text(out/"ready.json",ready.str());
  U last=0;bool startup_done=false;
  while(rclcpp::ok()&&!rec.error){
   ex.spin_once(std::chrono::milliseconds(20));U now=clock_ns(CLOCK_MONOTONIC);
   if(fs::exists(out.parent_path()/"startup_admitted.json"))startup_done=true;
   if(!startup_done&&now-last>=100000000ULL){
    last=now;std::ostringstream s;s<<std::fixed<<std::setprecision(17)<<"{"<<identity<<",\"kind\":\"RAW\",\"steady_s\":"<<double(now)/1e9<<",\"dropped\":"<<rec.dropped<<",\"writer_error\":"<<(rec.error?"\"NATIVE_WRITER\"":"null")<<",\"topics\":{";
    bool f=true;for(const auto& x:seen){if(!f)s<<",";f=false;s<<"\""<<x.first<<"\":{\"count\":"<<x.second.first<<",\"at\":"<<double(x.second.second)/1e9<<"}";}s<<"}}";atomic_text(out/"startup_data.json",s.str());
   }
  }
  ex.remove_node(node);subs.clear();node.reset();rec.close();if(rclcpp::ok())rclcpp::shutdown();
  bool ok=!rec.error&&rec.dropped==0&&rec.received==rec.written&&rec.written>0;
  std::ostringstream receipt;receipt<<"{"<<scope<<identity<<",\"complete\":"<<(ok?"true":"false")<<",\"writer_stopped\":true,\"received\":"<<rec.received<<",\"written\":"<<rec.written<<",\"dropped\":"<<rec.dropped<<",\"queue_high_water\":"<<rec.high<<",\"queue_bytes_high_water\":"<<rec.bytes_high<<",\"spool_sha256\":\""<<hash_file(out/"raw.spool")<<"\"}";
  atomic_text(out/"native_receipt.json",receipt.str());return ok?0:3;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";if(rclcpp::ok())rclcpp::shutdown();return 2;}
}
