#pragma once
// Shared bounded raw recorder; read-only serialized subscriptions.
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
 bool offer(size_t ix,const unsigned char* b,size_t n,U at){
  std::lock_guard<std::mutex> lk(m);++received;
  if(n<4||n>2000000||q.size()>=4096||queued_bytes+n>64*1024*1024||error){++dropped;error=true;return false;}
  q.push_back(Row{received,at,ix,std::vector<unsigned char>(b,b+n)});queued_bytes+=n;high=std::max(high,q.size());bytes_high=std::max(bytes_high,queued_bytes);cv.notify_one();return true;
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
