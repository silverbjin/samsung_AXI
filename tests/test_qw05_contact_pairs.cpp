#include "ContactPairs.hh"
#include <cassert>
#include <chrono>
#include <iostream>
#include <set>
#include <sstream>
#include <tuple>
using smartdish::ContactPairs;
using Pair=ContactPairs::Pair;
using Names=ContactPairs::Names;
using Hit=std::tuple<uint64_t,uint64_t,std::string,std::string>;
using Identity=std::tuple<uint64_t,uint64_t,std::string,std::string>;
static bool legacy(std::map<Pair,Names>& known,std::set<Pair>& observed,const Hit& hit,std::vector<Identity>& newIds) {
    auto [a,b,na,nb]=hit;
    if(a>b){std::swap(a,b);std::swap(na,nb);}
    if(!a||!b||na.empty()||nb.empty()||na.find_first_of("\t\r\n")!=std::string::npos||nb.find_first_of("\t\r\n")!=std::string::npos)return false;
    Pair key{a,b};Names names{na,nb};auto [it,fresh]=known.emplace(key,names);
    if(fresh)newIds.emplace_back(a,b,na,nb);
    else if(it->second!=names)return false;
    observed.insert(key);return true;
}
int main() {
    ContactPairs current;std::map<Pair,Names> known;std::vector<Identity> a,b;
    auto sink=[&](uint64_t x,uint64_t y,const std::string& nx,const std::string& ny){a.emplace_back(x,y,nx,ny);};
    const std::vector<Hit> hits={{9,3,"robot::tray::collision","dish::base::collision"},{1,4,"floor::body::collision","robot::wheel::collision"},{3,9,"dish::base::collision","robot::tray::collision"},{2,7,"wall::body::collision","robot::base::collision"}};
    for(int step=0;step<10000;++step){
        current.begin();std::set<Pair> expected;
        for(std::size_t j=0;j<hits.size()+(step%5);++j){
            const auto &h=hits[(j+step)%hits.size()];const auto &[x,y,nx,ny]=h;
            assert(current.add(x,y,nx,ny,sink)==legacy(known,expected,h,b));
        }
        const auto &got=current.finish();
        assert(std::vector<Pair>(expected.begin(),expected.end())==got);
        assert(a==b);
    }
    current.begin();std::set<Pair> expected;
    for(const auto& h:std::vector<Hit>{{0,4,"x","y"},{1,4,"","y"},{1,4,"bad\n","y"},{1,4,"floor::body::collision","changed"},{4,1,"changed","floor::body::collision"}}){
        const auto &[x,y,nx,ny]=h;assert(!current.add(x,y,nx,ny,sink));assert(!legacy(known,expected,h,b));
    }
    assert(current.finish().empty()&&a==b&&a.size()==3);
    // Controlled synthetic duplicate-heavy throughput; not whole Gazebo RTF.
    auto bench=[&](bool native){
        ContactPairs candidate;std::map<Pair,Names> old;std::vector<Identity> ids;std::size_t count=0;
        auto begin=std::chrono::steady_clock::now();
        for(int step=0;step<50000;++step){
            std::set<Pair> observed;candidate.begin();
            for(int j=0;j<32;++j){const auto &h=hits[(j+step)%hits.size()];const auto &[x,y,nx,ny]=h;
                if(native){if(!candidate.add(x,y,nx,ny,[&](auto x1,auto y1,const auto& n1,const auto& n2){ids.emplace_back(x1,y1,n1,n2);}))return std::pair<double,std::size_t>{-1,0};}
                else if(!legacy(old,observed,h,ids))return std::pair<double,std::size_t>{-1,0};
            }
            count+=native?candidate.finish().size():observed.size();
        }
        assert(count==150000&&ids.size()==3);
        return std::pair<double,std::size_t>{std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count(),count};
    };
    auto l1=bench(false),n1=bench(true),n2=bench(true),l2=bench(false);
    assert(l1.second==n1.second&&n2.second==l2.second);
    std::cout<<"QW05_EXACT_STEP_PAIR_PARITY_PASS steps=10000 negative=5 benchmark_steps_per_arm=50000 legacy_seconds="<<l1.first<<","<<l2.first<<" candidate_seconds="<<n1.first<<","<<n2.first<<"\n";
}
