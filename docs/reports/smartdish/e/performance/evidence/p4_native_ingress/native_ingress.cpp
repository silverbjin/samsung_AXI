#include <rclcpp/rclcpp.hpp>
#include <sys/socket.h>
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
using U=uint64_t;
U clockns(clockid_t id){timespec t{};if(clock_gettime(id,&t))throw std::runtime_error("clock");return U(t.tv_sec)*1000000000+t.tv_nsec;}
void need(bool v,const char*s){if(!v)throw std::runtime_error(s);}
void sendall(int fd,const void *data,size_t n){const char*p=static_cast<const char*>(data);while(n){auto z=send(fd,p,n,MSG_NOSIGNAL);if(z<0&&errno==EINTR)continue;need(z>0,"socket write");p+=z;n-=z;}}
void le(int fd,U x,int n){unsigned char b[8];for(int j=0;j<n;j++)b[j]=(x>>(8*j))&255;sendall(fd,b,n);}
int main(int argc,char**argv){try{
 need(getuid()!=0&&std::string(std::getenv("ROS_DOMAIN_ID")?:"")=="231"&&std::string(std::getenv("ROS_AUTOMATIC_DISCOVERY_RANGE")?:"")=="LOCALHOST","scope");
 need(argc==77,"args");int fd=std::stoi(argv[1]);U expected=std::stoull(argv[2]);need(expected==4096,"count");
 rclcpp::init(0,nullptr);auto node=std::make_shared<rclcpp::Node>("p4_native_ingress");
 rclcpp::executors::SingleThreadedExecutor ex;ex.add_node(node);
 U n=0,callback_ns=0,send_ns=0,last=0;std::vector<rclcpp::GenericSubscription::SharedPtr> subs;
 for(int i=5;i<argc;i+=2){std::string t=argv[i],typ=argv[i+1];need(t.rfind("/p4_native_cost/",0)==0,"topic");U ix=(i-5)/2;
 subs.push_back(node->create_generic_subscription(t,typ,rclcpp::SensorDataQoS(),[&,ix](std::shared_ptr<rclcpp::SerializedMessage> msg){
  U t0=clockns(CLOCK_THREAD_CPUTIME_ID),at=clockns(CLOCK_MONOTONIC);need(at>=last&&n<expected,"order");last=at;
  const auto&r=msg->get_rcl_serialized_message();need(r.buffer_length>=4&&r.buffer_length<=2000000,"length");
  U s=clockns(CLOCK_THREAD_CPUTIME_ID);
  le(fd,ix,4);le(fd,++n,8);le(fd,at,8);le(fd,r.buffer_length,4);sendall(fd,r.buffer,r.buffer_length);
  if(n==1)std::cerr<<"FIRST_NATIVE_CALLBACK "<<ix<<" "<<r.buffer_length<<"\n"; send_ns+=clockns(CLOCK_THREAD_CPUTIME_ID)-s;callback_ns+=clockns(CLOCK_THREAD_CPUTIME_ID)-t0;
 }));}
 std::ofstream(argv[3]).put('1');char start;need(recv(fd,&start,1,MSG_WAITALL)==1&&start=='S',"start");
 ex.spin_once(std::chrono::milliseconds(0)); sendall(fd,"R",1);
 U c=clockns(CLOCK_THREAD_CPUTIME_ID),p=clockns(CLOCK_PROCESS_CPUTIME_ID),w=clockns(CLOCK_MONOTONIC),spins=0;
 while(rclcpp::ok()&&n<expected){need(clockns(CLOCK_MONOTONIC)-w<60000000000ULL,"timeout");ex.spin_once(std::chrono::milliseconds(20));spins++;}
 need(n==expected,"incomplete"); U cpu=clockns(CLOCK_THREAD_CPUTIME_ID)-c,proc=clockns(CLOCK_PROCESS_CPUTIME_ID)-p,wall=clockns(CLOCK_MONOTONIC)-w;
 ex.remove_node(node);subs.clear();node.reset();rclcpp::shutdown();
 std::ofstream o(argv[4]);o<<"{\"received\":"<<n<<",\"spins\":"<<spins<<",\"thread_cpu_ns\":"<<cpu<<",\"process_cpu_ns\":"<<proc<<",\"wall_ns\":"<<wall<<",\"callback_ns\":"<<callback_ns<<",\"socket_send_ns\":"<<send_ns<<"}\n";o.close();need(bool(o),"receipt");return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";if(rclcpp::ok())rclcpp::shutdown();return 2;}}
