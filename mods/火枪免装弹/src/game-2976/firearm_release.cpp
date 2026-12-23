#include "observer_host.hpp"
#include "third_party_notices.hpp"
#include "reload_policy.hpp"
#include "completion_policy.hpp"
#include "native_bridge.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cstdio>
#include <string>

extern "C" {void* firearm_original_entry{};}
namespace {
using Address=std::uintptr_t;
using meditation::observer_host::Memory;
std::atomic<Address> upper_slot{},user_actor{},controlled_actor{};
std::atomic<unsigned> mode{};
std::atomic<std::uint64_t> expiry{},matches{},changed{},last_index{};
std::atomic<std::uint64_t> entry_calls{},eligible_calls{},player_leaf_calls{},flags_pass_calls{},resource_calls{};
std::atomic<float> last_elapsed{},last_delta{},last_speed{},last_duration{};
Address base{};safetyhook::InlineHook* hook{};
template<class T> bool read(Memory& m,Address p,T& v){return m.read(p,&v,sizeof(v));}
bool ptr(Memory& m,Address p,Address& v){return read(m,p,v)&&v>=0x10000;}
bool text(Memory& m,Address package,const char* expected){
    Address wrapper{},chars{};char name[128]{};
    return ptr(m,package+0x18,wrapper)&&ptr(m,wrapper,chars)&&m.read(chars,name,sizeof(name))
        &&std::memchr(name,0,sizeof(name))&&std::strcmp(name,expected)==0;
}
bool current_slot(Address& user,Address& actor,Address& slot){
    Memory m;Address world{},manager{},components{},controller{},control{},holder{};
    return ptr(m,base+0x6d69190,world)&&ptr(m,world+0x30,manager)&&ptr(m,manager+0x58,user)
        &&ptr(m,user+0xd8,actor)&&ptr(m,actor+0x68,components)&&ptr(m,components+8*8,controller)
        &&ptr(m,controller+0xe8,control)&&ptr(m,control+0x88,holder)&&ptr(m,holder+0x88,slot);
}
bool eligible(Address reference,std::uint32_t& index,float& duration,bool& mounted){
    const auto slot=upper_slot.load(std::memory_order_acquire);
    if(!slot||reference!=slot+0x18)return false;
    Memory m;Address user=user_actor.load(),actor=controlled_actor.load(),current{},package{},context{},state{},state_owner{},state_context{},config{},table{},listed{};
    std::uint16_t animation[2]{};
    if(!ptr(m,user+0xd8,current)||current!=actor||!ptr(m,slot,package)||!ptr(m,slot+0x10,context)
       ||!ptr(m,reference,state)||!ptr(m,state+0x10,state_owner)
       ||!ptr(m,state+0x18,state_context)||state_context!=context||!ptr(m,state+0x38,config)
       ||!read(m,context+0x54,index)||!m.read(config+0x90,animation,sizeof(animation))
       ||!read(m,config+4,duration))return false;
    mounted=firearm::mounted_reload_entry(index,animation[0],animation[1]);
    if(mounted){
        Address chart{};
        if(!ptr(m,slot+8,chart)||!text(m,chart,"upperaction/1_pc/1_phm/ride_bow_upper")
           ||!text(m,state_owner,"upperaction/1_pc/1_phm/ride_bow_upper")
           ||!ptr(m,state_owner+0x238,table))return false;
    }else if(state_owner!=package||!firearm::reload_entry(index,animation[0],animation[1])
             ||!text(m,package,"upperaction/1_pc/2_phw/sub_pistol_upper")
             ||!ptr(m,package+0x238,table))return false;
    if(!ptr(m,table+index*8,listed)||listed!=state)return false;
    Address fresh_user{},fresh_actor{},fresh_slot{};
    return current_slot(fresh_user,fresh_actor,fresh_slot)&&fresh_user==user&&fresh_actor==actor&&fresh_slot==slot
        &&ptr(m,reference,current)&&current==state;
}
// Validate the current player's upper animation leaf on the calling game thread.
bool current_leaf(Memory& m,Address wanted){
    Address user{},actor{},slot{},components{},controller{},member{},owner{},state{},ref{},sub{},player{},indirect{},holder{},leaf{},vt{},target{};
    if(!current_slot(user,actor,slot)||slot!=upper_slot.load()||actor!=controlled_actor.load()
       ||!ptr(m,actor+0x68,components)||!ptr(m,components+64,controller)
       ||!ptr(m,controller+0x130,member)||!ptr(m,member,owner)||!ptr(m,owner+8,state)
       ||!ptr(m,state+0x50,ref)||!ptr(m,ref+8,sub))return false;
    std::uint8_t active{};if(!read(m,sub+0x15,active)||active)return false;
    if(!ptr(m,sub-0x28+0x200,player)||!ptr(m,player+0x1c8,indirect)
       ||!ptr(m,indirect+8,holder)||!ptr(m,holder+0x38,leaf))return false;
    for(unsigned depth=0;depth<4;++depth){
        if(!ptr(m,leaf,vt)||!ptr(m,vt+0x38,target))return false;
        if(target==base+0x2e6d1b0)return leaf==wanted;
        if(target!=base+0x2e67300||!ptr(m,leaf+0x98,leaf))return false;
    }
    return false;
}
std::atomic<std::uint32_t> completed_request{UINT32_MAX};
void before_step(firearm::BridgeFrame* frame) noexcept {
    entry_calls.fetch_add(1,std::memory_order_relaxed);
    const auto active=mode.load(std::memory_order_acquire);
    if(!active||GetTickCount64()>=expiry.load(std::memory_order_acquire))return;
    const auto slot=upper_slot.load();if(!slot)return;
    std::uint32_t index{};float config_duration{};bool mounted{};
    if(!eligible(slot+0x18,index,config_duration,mounted))return;
    eligible_calls.fetch_add(1,std::memory_order_relaxed);
    Memory m;if(!current_leaf(m,frame->rcx))return;
    player_leaf_calls.fetch_add(1,std::memory_order_relaxed);
    std::uint8_t block[0xd8]{};
    if(!m.read(frame->rcx+0x50,block,sizeof(block)))return;
    auto value=[&]<class T>(unsigned offset){T v{};std::memcpy(&v,block+offset-0x50,sizeof(T));return v;};
    const auto request=value.operator()<std::uint32_t>(0xe0);
    const auto sync=value.operator()<Address>(0x118);
    const auto channel=block[0],wrap=block[0x91-0x50],selector=block[0x94-0x50];
    if(channel||wrap||selector||sync||!(frame->r9&0xff))return;
    flags_pass_calls.fetch_add(1,std::memory_order_relaxed);
    Address resource=value.operator()<Address>(0x68),wrapper{},chars{};
    char name[192]{};
    if(!ptr(m,resource+0x18,wrapper)||!ptr(m,wrapper,chars)||!m.read(chars,name,sizeof(name))
       ||!std::memchr(name,0,sizeof(name)))return;
    if(mounted){
        if(std::strcmp(name,"character/motion/1_pc/1_phm/00_riding/cd_phm_rd_prh_msk_01_01_nor_aim_std_shot_3_00.paa"))return;
    }else if(!std::strstr(name,"/1_pc/")||!std::strstr(name,"_reload_"))return;
    resource_calls.fetch_add(1,std::memory_order_relaxed);
    const float duration=value.operator()<float>(0xf0),elapsed=value.operator()<float>(0x100),rate=value.operator()<float>(0x108);
    const float delta=frame->scalar(1),adjusted=firearm::completion_delta(active,elapsed,delta,rate,duration);
    std::uint32_t fresh{};if(!read(m,frame->rcx+0xe0,fresh)||fresh!=request)return;
    matches.fetch_add(1,std::memory_order_relaxed);last_index.store(index);last_elapsed.store(elapsed);
    last_delta.store(delta);last_speed.store(rate);last_duration.store(duration);
    if(adjusted!=delta){
        auto previous=completed_request.load();
        if(previous==request||!completed_request.compare_exchange_strong(previous,request))return;
        changed.fetch_add(1,std::memory_order_relaxed);frame->scalar(1,adjusted);
    }
}
std::atomic<unsigned> release_status{};
void emit(const char* event){OutputDebugStringA("CrimsonFirearmReload: ");OutputDebugStringA(event);}
void enable_permanent(){expiry.store(UINT64_MAX,std::memory_order_release);mode.store(2,std::memory_order_release);}
bool code(Address rva,const char* expected){
    std::uint8_t bytes[32]{},actual[32]{};if(std::strlen(expected)!=64)return false;
    for(unsigned i=0;i<32;++i){unsigned v{};if(std::sscanf(expected+i*2,"%2x",&v)!=1)return false;bytes[i]=std::uint8_t(v);}
    Memory m;return m.read(base+rva,actual,32)&&std::memcmp(actual,bytes,32)==0;
}
DWORD WINAPI worker(void*){
    release_status.store(1);
    wchar_t exe[32768]{};
    if(!GetModuleFileNameW(nullptr,exe,32768)){release_status.store(2);return 1;}
    base=Address(GetModuleHandleW(nullptr));std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
       ||!code(0x2e6daa0,"405641574881ec98000000c5fa1099f0000000c57829542440c4412857d2c578")
       ||!code(0x2e6de16,"488b8424d00000004889442420e8a8dfffff488d86120100004c8bb424900000")){
        emit("unsupported_host_or_code");release_status.store(2);return 2;
    }
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x2e6daa0),&firearm_bridge_entry,safetyhook::InlineHook::StartDisabled);
    if(!made){emit("hook_create_failed");release_status.store(4);return 3;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){
        release_status.store(4);return 4;
    }
    hook=new safetyhook::InlineHook(std::move(*made));firearm_original_entry=hook->original<void*>();
    if(!hook->enable()){release_status.store(4);return 5;}
    enable_permanent();release_status.store(3);emit("enabled_permanently");
    for(;;){
        Sleep(50);Address user{},actor{},slot{};
        if(current_slot(user,actor,slot)){user_actor.store(user);controlled_actor.store(actor);upper_slot.store(slot,std::memory_order_release);}
        else upper_slot.store(0,std::memory_order_release);
    }

}
}
extern "C" __declspec(dllexport) unsigned FirearmReloadStatus(){return release_status.load();}
extern "C" void firearm_before_step(firearm::BridgeFrame* frame) noexcept {before_step(frame);}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;
}
