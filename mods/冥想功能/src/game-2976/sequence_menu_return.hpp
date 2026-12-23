#pragma once
#include "sequence_lifecycle_observer.hpp"
#include <string_view>

namespace meditation::sequence_menu_return {
using Address=std::uintptr_t;
using Record=sequence_lifecycle::Record;
struct Scope {Record stage{};Address event{};};
enum class ScopeStatus : std::uint32_t {not_checked=0,accepted=1,stage_not_owned=2,flag_unreadable=3,flag_off=4,event_mismatch=5};
inline bool same_name(const std::array<char,48>& left,const std::array<char,48>& right) noexcept {
    const auto a=static_cast<const char*>(std::memchr(left.data(),0,left.size()));
    const auto b=static_cast<const char*>(std::memchr(right.data(),0,right.size()));
    return a&&b&&std::string_view(left.data(),a-left.data())==std::string_view(right.data(),b-right.data());
}

// A foreign/reentrant cleanup must shadow the outer scope, not inherit it.
class ScopeGuard {
    Scope& current;Scope previous;
public:
    ScopeGuard(Scope& storage,const Scope& replacement):current(storage),previous(storage){current=replacement;}
    ~ScopeGuard(){current=previous;}
    ScopeGuard(const ScopeGuard&)=delete;
    ScopeGuard& operator=(const ScopeGuard&)=delete;
};

template<class Memory> bool event_target(Memory& memory,Address base,Address& event) noexcept {
    Address ui_root{},world_root{},service{},other{},value{},listeners{},owner{},function{};
    auto p=[&](Address at,Address& to){return memory.read(at,&to,8);};
    std::uint32_t count{},capacity{};
    if(!p(base+0x6d691e8,ui_root)||!p(ui_root+0xb0,service)
        ||!p(base+0x6d691e0,world_root)||!p(world_root+0x28,other)||other!=service
        ||!p(service+0x8d8,event)||!p(event,value)||value!=base+0x55ab9f0
        ||!p(event+0x40,listeners)||!memory.read(event+0x48,&count,4)||count!=1
        ||!memory.read(event+0x4c,&capacity,4)||capacity<count||capacity>64
        ||!p(listeners,owner)||!p(owner,value)||value!=base+0x5668068
        ||!p(listeners+8,function)||function!=base+0xd871c0)return false;
    return p(base+0x6d691e8,value)&&value==ui_root&&p(ui_root+0xb0,value)&&value==service
        &&p(base+0x6d691e0,value)&&value==world_root&&p(world_root+0x28,value)&&value==service
        &&p(service+0x8d8,value)&&value==event&&p(event+0x40,value)&&value==listeners
        &&p(listeners,value)&&value==owner&&p(listeners+8,value)&&value==function;
}

template<class Memory> bool owned_stage(Memory& memory,Address base,Address stage,
                                       std::uint64_t key,const Record& owned,Record& current) noexcept {
    if(!key||stage<0x10000||stage>0x800000000000ULL-0x290)return false;
    if(!sequence_lifecycle::stage(memory,base,stage+0x290,current,false)
        ||current.stage_key!=key||current.actor!=owned.actor||current.manager!=owned.manager
        ||current.system!=owned.system||!same_name(current.name,owned.name))return false;
    Address again{};
    return memory.read(stage+0x30,&again,8)&&again==key;
}

template<class Memory> bool make_scope(Memory& memory,Address base,Address stage,
                                       std::uint64_t key,const Record& owned,Scope& out,ScopeStatus* status=nullptr) noexcept {
    out={};Scope candidate{};std::uint8_t restore_menu{};
    auto fail=[&](ScopeStatus value){if(status)*status=value;return false;};
    if(!owned_stage(memory,base,stage,key,owned,candidate.stage))return fail(ScopeStatus::stage_not_owned);
    if(!memory.read(stage+0x442,&restore_menu,1))return fail(ScopeStatus::flag_unreadable);
    if(restore_menu!=1)return fail(ScopeStatus::flag_off);
    if(!event_target(memory,base,candidate.event))return fail(ScopeStatus::event_mismatch);
    if(status)*status=ScopeStatus::accepted;
    candidate.stage.serial=owned.serial;out=candidate;return true;
}

template<class Memory> bool suppress(Memory& memory,Address base,const Scope& scope,
                                     std::uint64_t key,const Record& owned,
                                     Address caller,Address event,std::uint8_t show) noexcept {
    // 8EBF050 calls the bool emitter; its return at 8EBF055 is immediately
    // followed by register restores. This particular caller ignores the result.
    if(!scope.event||scope.event!=event||!key||scope.stage.stage_key!=key
        ||caller!=base+0x8f688ef||show!=1)return false;
    Record fresh{};Address current_event{};
    return owned_stage(memory,base,scope.stage.stage,key,owned,fresh)
        &&event_target(memory,base,current_event)&&current_event==event;
}
} // namespace meditation::sequence_menu_return
