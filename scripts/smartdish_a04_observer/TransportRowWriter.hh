#pragma once
// Passive evidence only. One complete record per write, no user-space output buffer.
#include <cerrno>
#include <cstddef>
#include <fcntl.h>
#include <limits>
#include <string>
#include <string_view>
#include <unistd.h>
namespace smartdish {
class TransportRowWriter {
  int fd_=-1;
  bool good_=false;
 public:
  TransportRowWriter()=default;
  TransportRowWriter(const TransportRowWriter&)=delete;
  TransportRowWriter& operator=(const TransportRowWriter&)=delete;
  ~TransportRowWriter(){if(fd_>=0)::close(fd_);}
  bool good() const{return good_;}
  bool open(const std::string &path){
    if(fd_>=0)return false;
    fd_=::open(path.c_str(),O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);
    good_=fd_>=0;return good_;
  }
  bool line(std::string_view row){
    if(!good_||row.empty()||row.back()!='\n'||row.find('\n')!=row.size()-1||
       row.size()>static_cast<size_t>(std::numeric_limits<ssize_t>::max())){
      good_=false;return false;
    }
    ssize_t n;
    do{n=::write(fd_,row.data(),row.size());}while(n<0&&errno==EINTR);
    // Never silently complete or discard a short write. Existing strict parser
    // preserves and rejects partial raw rows. This is not an fsync guarantee.
    if(n<0||static_cast<size_t>(n)!=row.size()){
      good_=false;
      // Caller must fail closed; a complete prefix alone is not proof of success.
      return false;
    }
    return true;
  }
};
}
