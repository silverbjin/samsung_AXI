#include <chrono>
#include <filesystem>
#include <iostream>
#include <map>
#include <string>
#include <ctime>
#include <vector>
int main(int argc,char** argv){
 if(argc!=2||!std::filesystem::exists(argv[1]))return 2;
 const std::filesystem::path p=argv[1];constexpr unsigned n=478132;
 for(int arm=0;arm<2;arm++){
  std::map<std::string,std::pair<unsigned,unsigned>> seen;
  const std::string topics[]={"/clock","/smartdish/a04/contact/c000","/smartdish/a04/contact/c025","/tf","/odom"};
  bool startup_done=true;volatile unsigned observed=0;
  const auto w=std::chrono::steady_clock::now();const auto c=std::clock();
  for(unsigned i=0;i<n;i++){
   if(arm==0||!startup_done){
    if(std::filesystem::exists(p))startup_done=true;
    auto& v=seen[topics[i%5]];++v.first;v.second=i;
   }
   if(startup_done)observed++;
  }
  if(observed!=n)return 3;
  std::cout<<"arm="<<arm<<" cpu_s="<<double(std::clock()-c)/CLOCKS_PER_SEC<<" wall_s="<<std::chrono::duration<double>(std::chrono::steady_clock::now()-w).count()<<" records="<<observed<<" startup_done="<<startup_done<<"\n";
 }
}
