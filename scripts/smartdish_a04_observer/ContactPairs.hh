#pragma once
#include <algorithm>
#include <cstdint>
#include <map>
#include <string>
#include <utility>
#include <vector>

namespace smartdish {
// Exact-step witness: names remain validated on every hit, identity records
// retain first-seen order, output pairs remain sorted unique as std::set.
class ContactPairs {
public:
  using Pair=std::pair<uint64_t,uint64_t>;
  using Names=std::pair<std::string,std::string>;
  void begin() { observed.clear(); }
  template<class OnNew>
  bool add(uint64_t a,uint64_t b,const std::string &an,const std::string &bn,OnNew &&onNew) {
    const auto *na=&an,*nb=&bn;
    if(a>b){std::swap(a,b);std::swap(na,nb);}
    if(!a||!b||na->empty()||nb->empty()||
       na->find_first_of("\t\r\n")!=std::string::npos||
       nb->find_first_of("\t\r\n")!=std::string::npos)return false;
    const Pair key{a,b};
    auto [it,fresh]=known.try_emplace(key,*na,*nb);
    if(fresh)onNew(a,b,*na,*nb);
    else if(it->second.first!=*na||it->second.second!=*nb)return false;
    observed.push_back(key);
    return true;
  }
  const std::vector<Pair>& finish() {
    std::sort(observed.begin(),observed.end());
    observed.erase(std::unique(observed.begin(),observed.end()),observed.end());
    return observed;
  }
private:
  std::map<Pair,Names> known;
  std::vector<Pair> observed;
};
}
