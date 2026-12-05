#include "TransportRowWriter.hh"
#include <cassert>
#include <fstream>
#include <iterator>
#include <filesystem>
#include <cstdlib>
#include <sys/wait.h>
using smartdish::TransportRowWriter;
static std::string bytes(const std::filesystem::path &p){
  std::ifstream in(p,std::ios::binary);return std::string(std::istreambuf_iterator<char>(in),{});
}
int main(){
  char dir[]="/tmp/smartdish-transport-row-XXXXXX";assert(mkdtemp(dir));
  const auto p=std::filesystem::path(dir)/"rows.tsv";
  {
    TransportRowWriter w;assert(w.open(p.string()));assert(w.line("header\n"));
    assert(w.line("a\tb\t1\n"));assert(bytes(p)=="header\na\tb\t1\n");
    assert(!w.line("partial"));assert(!w.good());assert(!w.line("not accepted\n"));
  }
  // _exit bypasses C++ destructors: complete rows are visible before shutdown.
  const auto q=std::filesystem::path(dir)/"exit.tsv";
  pid_t pid=fork();assert(pid>=0);
  if(!pid){TransportRowWriter w; if(!w.open(q.string())||!w.line("complete\n"))_exit(1);_exit(0);}
  int status=0;assert(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  assert(bytes(q)=="complete\n");
  {TransportRowWriter w;assert(w.open("/dev/full"));assert(!w.line("disk failure\n"));assert(!w.good());}
  std::filesystem::remove_all(dir);
}
