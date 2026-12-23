#pragma once
#include <array>
#include <cstdint>
#include <cstddef>
#include "auto_targets.hpp"
namespace jineng {
struct SceneGate {
 std::uintptr_t actor{},field{};std::uint64_t since{};bool tracking{};
 bool update(std::uintptr_t a,std::uintptr_t f,bool valid,std::uint64_t now){
  if(!valid||!a||!f){*this={};return false;}
  if(!tracking||a!=actor||f!=field){actor=a;field=f;since=now;tracking=true;return false;}
  return now>=since&&now-since>=5000;
 }
};
// One request in flight. Only observed game acknowledgements count as success.
struct AutoQueue {
 static constexpr std::uint64_t confirm_ms=250, gap_ms=50;
 static constexpr std::size_t count=std::size(auto_targets);
 std::array<bool,count> failed{};
 std::array<unsigned,count> confirmed{};
 std::array<unsigned char,count> scene_retries{};
 std::uintptr_t actor{};
 std::uint64_t ready{},sent{},stable_since{};
 std::size_t cursor{},pending=count;
 unsigned expected{};
 bool acknowledged{};
 void reset(std::uintptr_t id,std::uint64_t now){*this={};actor=id;ready=now+5000;pending=count;}
 bool defer_scene(std::uint64_t now){
  if(pending>=count||scene_retries[pending]>=3)return false;
  auto i=pending;++scene_retries[i];cursor=i;pending=count;stable_since=0;acknowledged=false;
  ready=now+10000*scene_retries[i];return true;
 }
 template<class Read,class Send> unsigned step(std::uintptr_t id,std::uint64_t now,Read read,Send send){
  if(id!=actor){reset(id,now);return 0;}
  if(!id||now<ready)return 0;
  if(pending<count){
   if(!acknowledged){
    if(now-sent<5000)return 0;
    failed[pending]=true;pending=count;return 2;
   }
   unsigned level{};if(!read(pending,level)){stable_since=0;return 0;}
   if(level>=expected){
    if(!stable_since){stable_since=now;return 0;}
    if(now-stable_since<confirm_ms)return 0;
    confirmed[pending]=level;pending=count;stable_since=0;ready=now+gap_ms;return 1;
   }
   if(stable_since){failed[pending]=true;pending=count;stable_since=0;return 2;}
   if(now-sent<5000)return 0;
   failed[pending]=true;pending=count;return 2;
  }
  bool missing=false;
  for(std::size_t n=0;n<count;++n){
   auto i=cursor++%count;unsigned level{};if(!read(i,level))return 0;
   if(level<confirmed[i]){failed[i]=true;confirmed[i]=0;return 2;}
   if(level>=auto_targets[i].cap)continue;
   missing=true;if(failed[i])continue;
   if(auto_targets[i].parent<count){unsigned parent_level{};auto parent=auto_targets[i].parent;if(!read(parent,parent_level))return 0;if(parent_level<auto_targets[parent].cap)continue;}
   if(!send(i,level+1)){failed[i]=true;return 2;}
   pending=i;expected=level+1;sent=now;acknowledged=false;return 3;
  }
  ready=now+2000;return missing?5:4;
 }
};
}
