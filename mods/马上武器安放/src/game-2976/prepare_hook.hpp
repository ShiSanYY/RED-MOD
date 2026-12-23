#pragma once
#include "safetyhook.hpp"
#include "startup_retry.hpp"
#include <atomic>
#include <cstring>
#include <windows.h>
namespace survival {
struct PreparationStatus {std::atomic<unsigned> stage{},attempt{},error{};};
inline unsigned hook_error(const safetyhook::InlineHook::Error& e){
 return 3000+static_cast<unsigned>(e.type)*100+(e.type==safetyhook::InlineHook::Error::BAD_ALLOCATION?static_cast<unsigned>(e.allocator_error):0);
}
inline unsigned hook_error(const safetyhook::MidHook::Error& e){
 return e.type==safetyhook::MidHook::Error::BAD_ALLOCATION?2000+static_cast<unsigned>(e.allocator_error):hook_error(e.inline_hook_error);
}
template<class Hook,class Create>
std::optional<Hook> prepare_exact(void* target,const unsigned char* original,unsigned size,Create create,PreparationStatus& status,unsigned stage){
 if(size>16){status.stage=stage;status.error=90000;return std::nullopt;}
 return prepare_retry<Hook>([&]{
  unsigned char now[16]{};SIZE_T n{};
  return ReadProcessMemory(GetCurrentProcess(),target,now,size,&n)&&n==size&&!std::memcmp(now,original,size);
 },[&]{
  auto h=create();
  if(!h)return std::pair<std::optional<Hook>,unsigned>{std::nullopt,hook_error(h.error())};
  unsigned error=h->original_bytes().size()==size?0:1000+static_cast<unsigned>(h->original_bytes().size());
  return std::pair<std::optional<Hook>,unsigned>{std::move(*h),error};
 },[&](unsigned attempt,unsigned error){status.stage=stage;status.attempt=attempt;status.error=error;},[]{Sleep(1000);});
}
}
