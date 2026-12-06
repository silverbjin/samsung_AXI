#include <rclcpp/rclcpp.hpp>
#include <sys/socket.h>
#include <poll.h>
#include <unistd.h>
#include <time.h>
#include <fstream>
#include <iostream>
#include <vector>
#include <string>
#include <stdexcept>
#include <cstdlib>
#include <cstdint>
#include <cerrno>
#include <algorithm>
#include <zlib.h>
#include <iomanip>
#include <array>
#include <regex>
#include "i3_diagnostic_qos.hpp"
using U=uint64_t;
U ns(clockid_t id){timespec t{};if(clock_gettime(id,&t))throw std::runtime_error("CLOCK");return U(t.tv_sec)*1000000000+t.tv_nsec;}
void need(bool b,const char*s){if(!b)throw std::runtime_error(s);}
void append(std::vector<unsigned char>&v,U n,int bytes){for(int i=0;i<bytes;i++)v.push_back((n>>(8*i))&255);}
void bounded(int fd,const void *data,size_t len){auto p=static_cast<const unsigned char*>(data);U end=ns(CLOCK_MONOTONIC)+20000000;while(len){auto z=send(fd,p,len,MSG_NOSIGNAL|MSG_DONTWAIT);if(z>0){p+=z;len-=z;continue;}if(z<0&&errno==EINTR)continue;need(z<0&&(errno==EAGAIN||errno==EWOULDBLOCK),"IPC_DISCONNECTED");auto now=ns(CLOCK_MONOTONIC);need(now<end,"IPC_BACKPRESSURE");pollfd f{fd,POLLOUT,0};int ms=std::max(1,int((end-now)/1000000));int rc=poll(&f,1,ms);if(rc<0&&errno==EINTR)continue;need(rc>=0,"IPC_POLL");need(!(f.revents&(POLLERR|POLLHUP|POLLNVAL)),"IPC_DISCONNECTED");}}
int main(int argc,char**argv){U n=0,committed=0,events=0;std::string receipt=argc>4?argv[4]:"";int fd=-1;
try{
std::string domain=std::getenv("ROS_DOMAIN_ID")?:""; bool legacy_owner=std::string(std::getenv("SMARTDISH_P4_NATIVE_MODE")?:"")=="B_NATIVE" && (std::string(std::getenv("SMARTDISH_QW_P3_PHASE")?:"")=="NO_GOAL" || (std::string(std::getenv("SMARTDISH_QW_P3_PHASE")?:"")=="ROUTE" && std::string(std::getenv("SMARTDISH_QW_P4_FACTOR")?:"")=="NATIVE_SENSOR_CONTACT" && std::string(std::getenv("SMARTDISH_QW_P3_ARM")?:"")=="B1_LOADED")) && std::string(std::getenv("SMARTDISH_E_MODEL_MODE")?:"")=="off" && std::regex_match(domain,std::regex("[0-9]+")) && std::stoi(domain)>=80 && std::stoi(domain)<=179;
const auto flag=std::string(std::getenv("SMARTDISH_MVP_I3_LIVE_NO_GOAL")?:"");
const auto routeflag=std::string(std::getenv("SMARTDISH_MVP_I3_LIVE_ROUTE")?:"");
const bool stationary=flag=="1" && routeflag.empty() && std::string(std::getenv("SMARTDISH_QW_P3_PHASE")?:"")=="NO_GOAL";
const bool route=routeflag=="1" && flag.empty() && std::string(std::getenv("SMARTDISH_QW_P3_PHASE")?:"").empty() && std::string(std::getenv("SMARTDISH_E_MVP_OWNER_ECM_DIAG")?:"")=="1" && std::string(std::getenv("SMARTDISH_E_SENTINELX_OFF_PROFILE")?:"")=="MVP_LIGHT_INTEGRATED" && std::string(std::getenv("SMARTDISH_E_SENTINELX_DEV_OFF")?:"")=="1" && std::string(std::getenv("SMARTDISH_E_OWNER_CONSENT")?:"")=="YES-E-OFF-TEST-GO";
const bool mvp=(stationary||route) && !legacy_owner && std::string(std::getenv("SMARTDISH_E_MODEL_MODE")?:"")=="off" && std::regex_match(domain,std::regex("[0-9]+")) && std::stoi(domain)>=80 && std::stoi(domain)<=179 && std::string(std::getenv("SMARTDISH_P4_NATIVE_MODE")?:"").empty() && std::string(std::getenv("SMARTDISH_MVP_I3_DIAGNOSTIC_DEPTH")?:"").empty();
need((flag.empty()&&routeflag.empty())||mvp,"MVP_I3_LIVE_SCOPE");const bool owner=legacy_owner||mvp;
need(getuid()!=0&&(domain=="231"||owner)&&std::string(std::getenv("ROS_AUTOMATIC_DISCOVERY_RANGE")?:"")=="LOCALHOST","SCOPE");
need(argc>=8 && argc<=78 && argc%2==0,"ARGS");fd=std::stoi(argv[1]);U expected=std::stoull(argv[2]),session=std::stoull(argv[5]);need(expected<=30000&&session!=0,"COUNT");
need(!mvp||expected==0,"MVP_I3_LIVE_CONTINUOUS");
const auto depth=mvp?16:mvp_i3::diagnostic_depth(std::getenv("SMARTDISH_MVP_I3_DIAGNOSTIC_DEPTH")?:"",domain,owner,expected);
auto qos=rclcpp::SensorDataQoS();if(depth!=5)qos.keep_last(depth);
// D07: only the MVP clock reader changes; isolated replay has no product authority.
const auto d07_component=std::string(std::getenv("SMARTDISH_MVP_D07_CLOCK_COMPONENT")?:"");
need(d07_component.empty()||(d07_component=="1"&&domain=="231"&&!owner&&depth==16&&expected==0),"D07_COMPONENT_SCOPE");
if(depth!=5)std::cerr<<(mvp?"MVP_I3_LIVE_DEPTH=":"MVP_I3_DIAGNOSTIC_DEPTH=")<<depth<<std::endl;
rclcpp::init(0,nullptr);auto node=std::make_shared<rclcpp::Node>("p4_contract_ingress");rclcpp::executors::SingleThreadedExecutor ex;ex.add_node(node);
std::vector<rclcpp::GenericSubscription::SharedPtr> subs;std::vector<U> per((argc-6)/2);std::vector<unsigned char> frame;frame.reserve(2000060);U last=0;
for(int i=6;i<argc;i+=2){std::string t=argv[i],typ=argv[i+1];need(owner ? ((t=="/scan"&&typ=="sensor_msgs/msg/LaserScan")||(t=="/odom"&&typ=="nav_msgs/msg/Odometry")||(t=="/clock"&&typ=="rosgraph_msgs/msg/Clock")||(std::regex_match(t,std::regex("/smartdish/a04/contact/c[0-9]{3}"))&&typ=="ros_gz_interfaces/msg/Contacts")) : (t.rfind("/p4_contract/",0)==0 && t.find("/tf")==std::string::npos && t.find("/gz_pose/")==std::string::npos),"TOPIC");U ix=(i-6)/2;need(depth==5||mvp||mvp_i3::diagnostic_topic(t),"MVP_I3_DIAGNOSTIC_DEPTH_TOPIC");
rclcpp::SubscriptionOptions opt;
opt.event_callbacks.message_lost_callback=[&,t,ix](rclcpp::QOSMessageLostInfo &info){++events;std::cerr<<"DDS_EVENT topic="<<t<<" kind=message_lost total_count="<<info.total_count<<" total_count_change="<<info.total_count_change<<" callback_count="<<per[ix]<<" received="<<n<<" committed="<<committed<<" steady_ns="<<ns(CLOCK_MONOTONIC)<<std::endl;throw std::runtime_error("DDS_MESSAGE_LOST");};
opt.event_callbacks.incompatible_qos_callback=[&,t,ix](rclcpp::QOSRequestedIncompatibleQoSInfo &info){++events;std::cerr<<"DDS_EVENT topic="<<t<<" kind=incompatible_qos total_count="<<info.total_count<<" total_count_change="<<info.total_count_change<<" last_policy_kind="<<info.last_policy_kind<<" callback_count="<<per[ix]<<" steady_ns="<<ns(CLOCK_MONOTONIC)<<std::endl;throw std::runtime_error("DDS_INCOMPATIBLE_QOS");};
auto topic_qos=qos;
const bool d07_clock=(mvp&&t=="/clock")||(d07_component=="1"&&t=="/p4_contract/mvp_i3/d07/clock");
if(d07_clock){need(typ=="rosgraph_msgs/msg/Clock","D07_CLOCK_TYPE");topic_qos.reliable();}
subs.push_back(node->create_generic_subscription(t,typ,topic_qos,[&,ix](std::shared_ptr<rclcpp::SerializedMessage> msg){
 U at=ns(CLOCK_MONOTONIC);need(at>=last&&(expected==0||n<expected),"ORDER");last=at;const auto&r=msg->get_rcl_serialized_message();need(r.buffer_length>=4&&r.buffer_length<=2000000,"LENGTH");
 frame.clear();append(frame,0x53444932,4);append(frame,session,8);append(frame,ix,4);append(frame,++n,8);append(frame,++per[ix],8);append(frame,at,8);append(frame,r.buffer_length,4);append(frame,crc32(0,r.buffer,r.buffer_length),8);frame.insert(frame.end(),r.buffer,r.buffer+r.buffer_length);bounded(fd,frame.data(),frame.size());++committed;
},opt));
if(d07_clock){const auto actual=subs.back()->get_actual_qos().get_rmw_qos_profile();need(actual.reliability==RMW_QOS_POLICY_RELIABILITY_RELIABLE&&actual.history==RMW_QOS_POLICY_HISTORY_KEEP_LAST&&actual.depth==16,"D07_CLOCK_EFFECTIVE_QOS");std::cerr<<"D07_CLOCK_QOS RELIABLE KEEP_LAST "<<actual.depth<<std::endl;}
}
std::ofstream(argv[3]).put('1');char start;need(recv(fd,&start,1,MSG_WAITALL)==1&&start=='S',"START");ex.spin_once(std::chrono::milliseconds(0));bounded(fd,"R",1);
U c=ns(CLOCK_PROCESS_CPUTIME_ID),w=ns(CLOCK_MONOTONIC);
const bool diagnostic_batch=domain=="231"&&expected==0&&std::string(std::getenv("SMARTDISH_P4_DIAGNOSTIC_BATCH")?:"")=="1";
bool quit=false;while(rclcpp::ok()&&(expected==0||committed<expected)){if(expected!=0)need(ns(CLOCK_MONOTONIC)-w<30000000000ULL,"RECEIVE_TIMEOUT");ex.spin_once(std::chrono::milliseconds(20));if(diagnostic_batch)ex.spin_some(std::chrono::milliseconds(1));if(expected==0){char q;auto k=recv(fd,&q,1,MSG_DONTWAIT);if(k==1){need(q=='Q',"CONTROL");quit=true;break;}need(k<0&&(errno==EAGAIN||errno==EWOULDBLOCK||errno==EINTR),"CONTROL_EOF");}}
need(expected==0?quit:committed==expected,"INCOMPLETE");U cpu=ns(CLOCK_PROCESS_CPUTIME_ID)-c;
ex.remove_node(node);subs.clear();node.reset();rclcpp::shutdown();close(fd);fd=-1;
std::ofstream o(receipt);o<<"{\"status\":\"COMPLETE\",\"received\":"<<n<<",\"committed\":"<<committed<<",\"qos_events\":"<<events<<",\"process_cpu_ns\":"<<cpu<<"}\n";return 0;
}catch(const std::exception&e){if(fd>=0)close(fd);std::cerr<<e.what()<<"\n";if(rclcpp::ok())rclcpp::shutdown();std::ofstream o(receipt);o<<"{\"status\":\"FAULT\",\"fault\":\""<<e.what()<<"\",\"received\":"<<n<<",\"committed\":"<<committed<<",\"qos_events\":"<<events<<"}\n";return 2;}}
