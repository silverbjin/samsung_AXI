// Experimental offline projection. No ROS node, no motion or safety authority.
#include <rclcpp/serialization.hpp>
#include <rclcpp/serialized_message.hpp>
#include <ros_gz_interfaces/msg/contacts.hpp>
#include <rosgraph_msgs/msg/clock.hpp>
#include <cstdint>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <string>

namespace {
struct Output {
  uint8_t *p; size_t cap; size_t used=0;
  void u32(uint32_t v) {
    if (cap-used<4) throw std::length_error("OUTPUT_BOUND");
    for (unsigned i=0;i<4;++i) p[used++]=static_cast<uint8_t>(v>>(8*i));
  }
  void u64(uint64_t v) {u32(static_cast<uint32_t>(v));u32(static_cast<uint32_t>(v>>32));}
  void str(const std::string &s) {
    if (s.size()>std::numeric_limits<uint32_t>::max()) throw std::length_error("STRING_BOUND");
    u32(static_cast<uint32_t>(s.size()));
    if (s.size()>cap-used) throw std::length_error("OUTPUT_BOUND");
    std::memcpy(p+used,s.data(),s.size()); used+=s.size();
  }
};
template<class Msg> Msg decode(const uint8_t *data,size_t n) {
  rclcpp::SerializedMessage serialized(n);
  auto &raw=serialized.get_rcl_serialized_message();
  std::memcpy(raw.buffer,data,n);raw.buffer_length=n;
  rclcpp::Serialization<Msg> ser;
  Msg msg;ser.deserialize_message(&serialized,&msg);
  return msg;
}
}
extern "C" uint32_t smartdish_projection_abi() noexcept {return 1;}
extern "C" int smartdish_project(int kind,const uint8_t *data,size_t n,uint8_t *out,size_t cap) noexcept {
  if (!data || !out || n<4 || n>2000000 || cap>2000000 || cap<12) return -1;
  try {
    Output w{out,cap};
    if (kind==0) {
      const auto m=decode<rosgraph_msgs::msg::Clock>(data,n);
      w.u32(static_cast<uint32_t>(m.clock.sec));w.u32(m.clock.nanosec);w.u32(0);
    } else if (kind==1 || kind==2) {
      const auto m=decode<ros_gz_interfaces::msg::Contacts>(data,n);
      w.u32(static_cast<uint32_t>(m.header.stamp.sec));w.u32(m.header.stamp.nanosec);
      if (m.contacts.size()>std::numeric_limits<uint32_t>::max()) return -2;
      w.u32(static_cast<uint32_t>(m.contacts.size()));
      for (const auto &c:m.contacts) {w.str(c.collision1.name);w.str(c.collision2.name);if(kind==2){w.u64(c.collision1.id);w.u64(c.collision2.id);}}
    } else return -1;
    return static_cast<int>(w.used);
  } catch(const std::length_error &) {return -2;}
    catch(...) {return -3;}
}
