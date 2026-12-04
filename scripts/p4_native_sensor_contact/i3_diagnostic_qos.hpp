#pragma once
#include <cstddef>
#include <stdexcept>
#include <string_view>
namespace mvp_i3 {
inline std::size_t diagnostic_depth(std::string_view requested,std::string_view domain,bool owner,unsigned long long expected) {
    if(requested.empty()) return 5;
    if(requested!="16" || domain!="231" || owner || expected!=0)
        throw std::runtime_error("MVP_I3_DIAGNOSTIC_DEPTH_SCOPE");
    return 16;
}
inline bool diagnostic_topic(std::string_view topic) {
    constexpr std::string_view prefix="/p4_contract/mvp_i3/";
    return topic.substr(0,prefix.size())==prefix;
}
}
