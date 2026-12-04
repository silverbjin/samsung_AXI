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
#include <openssl/sha.h>
#include <iomanip>
#include <array>
struct Trace {uint64_t topic,seq,at,attempt,committed; std::array<unsigned char,32> hash;};
void trace_dump(const std::string& p,const std::vector<Trace>& rows){std::ofstream o(p+".trace.tsv");for(auto&r:rows){o<<r.topic<<"\t"<<r.seq<<"\t"<<r.at<<"\t"<<r.attempt<<"\t"<<r.committed<<"\t";for(auto c:r.hash)o<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(c);o<<std::dec<<"\n";}}
using U=uint64_t;
U ns(clockid_t id){timespec t{};if(clock_gettime(id,&t))throw std::runtime_error("CLOCK");return U(t.tv_sec)*1000000000+t.tv_nsec;}
void need(bool b,const char*s){if(!b)throw std::runtime_error(s);}
void append(std::vector<unsigned char>&v,U n,int bytes){for(int i=0;i<bytes;i++)v.push_back((n>>(8*i))&255);}
U fnv(const unsigned char*p,size_t n){U h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=p[i];h*=1099511628211ULL;}return h;}
void bounded(int fd,const void *data,size_t len){auto p=static_cast<const unsigned char*>(data);U end=ns(CLOCK_MONOTONIC)+20000000;while(len){auto z=send(fd,p,len,MSG_NOSIGNAL|MSG_DONTWAIT);if(z>0){p+=z;len-=z;continue;}if(z<0&&errno==EINTR)continue;need(z<0&&(errno==EAGAIN||errno==EWOULDBLOCK),"IPC_DISCONNECTED");auto now=ns(CLOCK_MONOTONIC);need(now<end,"IPC_BACKPRESSURE");pollfd f{fd,POLLOUT,0};int ms=std::max(1,int((end-now)/1000000));int rc=poll(&f,1,ms);if(rc<0&&errno==EINTR)continue;need(rc>=0,"IPC_POLL");need(!(f.revents&(POLLERR|POLLHUP|POLLNVAL)),"IPC_DISCONNECTED");}}
int main(int argc,char**argv){U n=0,committed=0,events=0;std::string receipt=argc>4?argv[4]:"";int fd=-1;std::vector<Trace> trace;trace.reserve(4096);
try{
need(getuid()!=0&&std::string(std::getenv("ROS_DOMAIN_ID")?:"")=="231"&&std::string(std::getenv("ROS_AUTOMATIC_DISCOVERY_RANGE")?:"")=="LOCALHOST","SCOPE");
need(argc==78,"ARGS");fd=std::stoi(argv[1]);U expected=std::stoull(argv[2]),session=std::stoull(argv[5]);need(expected>0&&expected<=30000&&session!=0,"COUNT");
rclcpp::init(0,nullptr);auto node=std::make_shared<rclcpp::Node>("p4_contract_ingress");rclcpp::executors::SingleThreadedExecutor ex;ex.add_node(node);
std::vector<rclcpp::GenericSubscription::SharedPtr> subs;std::vector<U> per(36);std::vector<unsigned char> frame;frame.reserve(2000060);U last=0;
for(int i=6;i<argc;i+=2){std::string t=argv[i],typ=argv[i+1];need(t.rfind("/p4_contract/",0)==0,"TOPIC");U ix=(i-6)/2;
rclcpp::SubscriptionOptions opt;
opt.event_callbacks.message_lost_callback=[&](rclcpp::QOSMessageLostInfo &){++events;throw std::runtime_error("DDS_MESSAGE_LOST");};
opt.event_callbacks.incompatible_qos_callback=[&](rclcpp::QOSRequestedIncompatibleQoSInfo &){++events;throw std::runtime_error("DDS_INCOMPATIBLE_QOS");};
subs.push_back(node->create_generic_subscription(t,typ,rclcpp::SensorDataQoS(),[&,ix](std::shared_ptr<rclcpp::SerializedMessage> msg){
 U at=ns(CLOCK_MONOTONIC);need(at>=last&&n<expected,"ORDER");last=at;const auto&r=msg->get_rcl_serialized_message();need(r.buffer_length>=4&&r.buffer_length<=2000000,"LENGTH");
 Trace tr{ix,n+1,at,0,0,{}};SHA256(r.buffer,r.buffer_length,tr.hash.data());trace.push_back(tr);
 frame.clear();append(frame,0x53444931,4);append(frame,session,8);append(frame,ix,4);append(frame,++n,8);append(frame,++per[ix],8);append(frame,at,8);append(frame,r.buffer_length,4);append(frame,fnv(r.buffer,r.buffer_length),8);frame.insert(frame.end(),r.buffer,r.buffer+r.buffer_length);trace.back().attempt=ns(CLOCK_MONOTONIC);bounded(fd,frame.data(),frame.size());++committed;trace.back().committed=ns(CLOCK_MONOTONIC);
},opt));}
std::ofstream(argv[3]).put('1');char start;need(recv(fd,&start,1,MSG_WAITALL)==1&&start=='S',"START");ex.spin_once(std::chrono::milliseconds(0));bounded(fd,"R",1);
U c=ns(CLOCK_PROCESS_CPUTIME_ID),w=ns(CLOCK_MONOTONIC);
while(rclcpp::ok()&&committed<expected){need(ns(CLOCK_MONOTONIC)-w<30000000000ULL,"RECEIVE_TIMEOUT");ex.spin_once(std::chrono::milliseconds(20));}
need(committed==expected,"INCOMPLETE");U cpu=ns(CLOCK_PROCESS_CPUTIME_ID)-c;
ex.remove_node(node);subs.clear();node.reset();rclcpp::shutdown();close(fd);fd=-1;
trace_dump(receipt,trace);std::ofstream o(receipt);o<<"{\"status\":\"COMPLETE\",\"received\":"<<n<<",\"committed\":"<<committed<<",\"qos_events\":"<<events<<",\"process_cpu_ns\":"<<cpu<<"}\n";return 0;
}catch(const std::exception&e){if(fd>=0)close(fd);std::cerr<<e.what()<<"\n";if(rclcpp::ok())rclcpp::shutdown();trace_dump(receipt,trace);std::ofstream o(receipt);o<<"{\"status\":\"FAULT\",\"fault\":\""<<e.what()<<"\",\"received\":"<<n<<",\"committed\":"<<committed<<",\"qos_events\":"<<events<<"}\n";return 2;}}
