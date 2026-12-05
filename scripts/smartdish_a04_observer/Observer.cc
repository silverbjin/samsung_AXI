// A04 actual per-physics-step witness. Read-only ECM, no component mutation.
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <locale>
#include "TransportRowWriter.hh"
#include <functional>
#include <memory>
#include <mutex>
#include <gz/transport/Node.hh>
#include <gz/msgs/pose_v.pb.h>
#include <iomanip>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <gz/plugin/Register.hh>
#include <gz/sim/System.hh>
#include <gz/sim/Util.hh>
#include <gz/sim/EntityComponentManager.hh>
#include <gz/sim/components/Model.hh>
#include <gz/sim/components/Name.hh>
#include <gz/sim/components/Pose.hh>
#include <gz/sim/components/Collision.hh>
#include <gz/sim/components/ContactSensorData.hh>
#include <sdf/Element.hh>
#include "ContactPairs.hh"
#ifdef SMARTDISH_A04_DETAIL_PROFILE
#include "DetailProfile.hh"
#define DETAIL_COST(name, stage, sparse) \
  const auto name=detailProfile.Measure(DetailProfile::Stage::stage, sparse)
#else
#define DETAIL_COST(name, stage, sparse)
#endif
namespace smartdish {
class A04Observer final : public gz::sim::System,
 public gz::sim::ISystemConfigure, public gz::sim::ISystemPostUpdate {
  using Entity=gz::sim::Entity;
  using ECM=gz::sim::EntityComponentManager;
  std::ofstream ticks, identities;
  ContactPairs contactPairs;
  std::array<std::string,4> models{{"waffle_pi","smartdish_product_dish_00","smartdish_product_dish_01","smartdish_product_dish_02"}};
  uint64_t rows=0;
  bool invalid=false;
  bool detailedEcm=true;
#ifdef SMARTDISH_A04_DETAIL_PROFILE
  DetailProfile detailProfile;
#endif
  TransportRowWriter transportRows;
  std::mutex transportMutex;
  uint64_t transportCount=0;
  bool transportInvalid=false;
  // Destroy subscriptions before the stream and mutex.
  std::unique_ptr<gz::transport::Node> transportNode;
  void ObserveTransport(const std::string &model,const gz::msgs::Pose_V &msg) {
    const auto at=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
    std::lock_guard<std::mutex> lock(transportMutex);
    if(transportInvalid||!transportRows.good())return;
    const auto &vs=msg.header().stamp();
    const auto vectorStamp=vs.sec()*1000000000LL+vs.nsec();
    for(const auto &pose:msg.pose()){
      if(++transportCount>200000){if(!transportRows.line("OVERFLOW\n"))std::abort();transportInvalid=true;return;}
      if(pose.name().find_first_of("\t\r\n")!=std::string::npos){if(!transportRows.line("INVALID_NAME\n"))std::abort();transportInvalid=true;return;}
      const auto &ps=pose.header().stamp();const auto poseStamp=ps.sec()*1000000000LL+ps.nsec();
      const auto &p=pose.position();const auto &q=pose.orientation();
      // Serialize complete rows before issuing a single unbuffered write.
      // No stream flush/destructor is required to finish a partially formatted row.
      std::ostringstream row;row.imbue(std::locale::classic());row<<std::setprecision(17);
      row<<model<<'\t'<<pose.name()<<'\t'<<poseStamp<<'\t'<<vectorStamp<<'\t'<<at<<'\t'<<p.x()<<'\t'<<p.y()<<'\t'<<p.z()<<'\t'<<q.x()<<'\t'<<q.y()<<'\t'<<q.z()<<'\t'<<q.w()<<'\n';
      if(!row||!transportRows.line(row.str())){transportInvalid=true;std::abort();}
    }
  }
 public:
  void Configure(const Entity &,const std::shared_ptr<const sdf::Element>&s,ECM &,gz::sim::EventManager &)override {
    if(!s||!s->HasElement("output"))return;
    auto prefix=s->Get<std::string>("output");
    // Explicit diagnostic opt-out only. Default remains the strict full witness.
    detailedEcm=!s->HasElement("detailed_ecm")||s->Get<bool>("detailed_ecm");
#ifdef SMARTDISH_A04_DETAIL_PROFILE
    if(s->HasElement("detail_profile")&&s->Get<bool>("detail_profile"))
      detailProfile.Open(prefix+"_detail_profile.tsv");
#endif
    if(detailedEcm){
    ticks.open(prefix+"_ticks.tsv",std::ios::out|std::ios::trunc);
    identities.open(prefix+"_pairs.tsv",std::ios::out|std::ios::trunc);
    ticks<<"sim_ns\titeration\tdt_ns\tcontact_components\tpair_count\tpairs";
    for(const auto &n:models)for(const auto *k:{"id","x","y","z","qx","qy","qz","qw"})ticks<<'\t'<<n<<'_'<<k;
    ticks<<'\n'<<std::setprecision(17);
    identities<<"id1\tid2\tname1\tname2\n";
    }
    if(s->HasElement("pose_transport_diagnostics")&&s->Get<bool>("pose_transport_diagnostics")){
      if(!transportRows.open(prefix+"_pose_transport.tsv")||
         !transportRows.line("topic_model\tpose_name\tpose_stamp_ns\tvector_stamp_ns\treceive_steady_ns\tx\ty\tz\tqx\tqy\tqz\tqw\n")){
        transportInvalid=true;std::abort();
      }
      transportNode=std::make_unique<gz::transport::Node>();
      for(const auto &model:models){
        const auto topic="/smartdish/product/gz_pose/"+model;
        std::function<void(const gz::msgs::Pose_V&)> cb=[this,model](const gz::msgs::Pose_V&msg){ObserveTransport(model,msg);};
        if(!transportNode->Subscribe<gz::msgs::Pose_V>(topic,cb)){
          std::lock_guard<std::mutex> lock(transportMutex);if(!transportRows.line("SUBSCRIBE_FAIL\t"+model+"\n"))std::abort();transportInvalid=true;
        }
      }
    }
  }
  void PostUpdate(const gz::sim::UpdateInfo &info,const ECM &ecm)override {
#ifdef SMARTDISH_A04_DETAIL_PROFILE
    if(!info.paused&&info.dt>decltype(info.dt)::zero())detailProfile.Step(info.iterations);
#endif
    if(!detailedEcm||info.paused||!ticks||!identities||invalid)return;
    auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(info.simTime).count();
    auto dt=std::chrono::duration_cast<std::chrono::nanoseconds>(info.dt).count();
    if(dt<=0)return;
    DETAIL_COST(detailCost, Detail, true);
    if(++rows>2000000){ticks<<"OVERFLOW\n";ticks.flush();invalid=true;return;}
    using namespace gz::sim::components;
    std::array<Entity,4> ids{};
    std::array<gz::math::Pose3d,4> poses{};
    {
      DETAIL_COST(traversal, ModelTraversal, true);
      ecm.Each<Model,Name,Pose>([&](const Entity &id,const Model*,const Name *n,const Pose*){
        for(size_t i=0;i<models.size();++i)if(n->Data()==models[i]){
          if(ids[i]!=0){invalid=true;return false;}
          ids[i]=id;
          DETAIL_COST(worldPoseCost, WorldPose, true);
          poses[i]=gz::sim::worldPose(id,ecm);
        }
        return true;
      });
    }
    uint64_t components=0;contactPairs.begin();
    {
      DETAIL_COST(traversal, ContactTraversal, true);
      ecm.Each<Collision,ContactSensorData>([&](const Entity &,const Collision*,const ContactSensorData *d){
        ++components;
        for(const auto &c:d->Data().contact()){
          DETAIL_COST(pairCost, PairAdd, true);
          if(!contactPairs.add(c.collision1().id(),c.collision2().id(),c.collision1().name(),c.collision2().name(),
            [&](uint64_t a,uint64_t b,const std::string &na,const std::string &nb){
              {
                DETAIL_COST(streamCost, IdentityStream, false);
                identities<<a<<'\t'<<b<<'\t'<<na<<'\t'<<nb<<'\n';
              }
              DETAIL_COST(flushCost, Flush, false);
              identities.flush();
            })){invalid=true;return false;}
        }
        return true;
      });
    }
    if(invalid){ticks<<"INVALID_IDENTITY\n";ticks.flush();return;}
#ifdef SMARTDISH_A04_DETAIL_PROFILE
    const auto &observed=[&]() -> const auto & {
      DETAIL_COST(pairCost, PairFinish, true);
      return contactPairs.finish();
    }();
#else
    const auto &observed=contactPairs.finish();
#endif
    {
      DETAIL_COST(streamCost, TickStream, true);
      ticks<<ns<<'\t'<<info.iterations<<'\t'<<dt<<'\t'<<components<<'\t'<<observed.size()<<'\t';
      bool first=true;for(auto [a,b]:observed){if(!first)ticks<<';';first=false;ticks<<a<<':'<<b;}
      if(first)ticks<<'-';
      for(size_t i=0;i<models.size();++i){auto p=poses[i].Pos();auto q=poses[i].Rot();ticks<<'\t'<<ids[i]<<'\t'<<p.X()<<'\t'<<p.Y()<<'\t'<<p.Z()<<'\t'<<q.X()<<'\t'<<q.Y()<<'\t'<<q.Z()<<'\t'<<q.W();}
      ticks<<'\n';
    }
    if(rows%100==0){
      DETAIL_COST(flushCost, Flush, false);
      ticks.flush();
    }
  }
};}
#undef DETAIL_COST
GZ_ADD_PLUGIN(smartdish::A04Observer,gz::sim::System,gz::sim::ISystemConfigure,gz::sim::ISystemPostUpdate)
GZ_ADD_PLUGIN_ALIAS(smartdish::A04Observer,"smartdish::A04Observer")
