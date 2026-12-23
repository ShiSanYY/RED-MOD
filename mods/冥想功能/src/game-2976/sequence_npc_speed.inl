#include "meditation_controls.hpp"
extern "C" {
void* meditation_npc_original{};
float meditation_npc_scale_thunk(Address);
}
safetyhook::InlineHook* npc_hook{};
std::atomic<bool> npc_enabled{};
std::atomic<std::uint64_t> npc_calls{},npc_scaled{},npc_refused{};
std::atomic<Address> npc_last_actor{};
std::atomic<float> npc_last_original{},npc_last_scaled{};
extern "C" float meditation_npc_adjust(Address actor,float original){
    const auto error=GetLastError();npc_calls.fetch_add(1,std::memory_order_relaxed);
    bool eligible=npc_enabled.load(std::memory_order_acquire)&&world_weather_factor.load(std::memory_order_acquire)>1.f
        &&speed_seated()&&(real_key(meditation::controls::accelerate_key)&0x8000);
    if(eligible){
        Memory m;Address world{},manager{},user{},player{};
        eligible=m.read(image_base+0x6d69190,&world,8)&&m.read(world+0x30,&manager,8)
            &&m.read(manager+0x58,&user,8)&&m.read(user+0xd8,&player,8)
            &&meditation::npc_speed::eligible(m,image_base,actor,player);
        if(!eligible)npc_refused.fetch_add(1,std::memory_order_relaxed);
    }
    const auto result=meditation::npc_speed::scale(original,eligible);
    if(result!=original&&std::isfinite(original)){
        npc_scaled.fetch_add(1,std::memory_order_relaxed);npc_last_actor.store(actor,std::memory_order_relaxed);
        npc_last_original.store(original,std::memory_order_relaxed);npc_last_scaled.store(result,std::memory_order_relaxed);
    }
    SetLastError(error);return result;
}
bool npc_install(){
    if(!code(meditation::npc_speed::getter_rva,meditation::npc_speed::getter_prefix))return false;
    auto hook=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+meditation::npc_speed::getter_rva),
        &meditation_npc_scale_thunk,safetyhook::InlineHook::StartDisabled);
    if(!hook)return false;
    npc_hook=new safetyhook::InlineHook(std::move(*hook));
    meditation_npc_original=reinterpret_cast<void*>(npc_hook->original<float(*)(Address)>());
    return bool(npc_hook->enable());
}
void npc_poll(){
    static ULONGLONG last{};static unsigned baseline{};static std::uint64_t previous{};
    const auto now=GetTickCount64();if(now-last<1000)return;last=now;
    const auto scaled=npc_scaled.load();if(baseline++>=5&&scaled==previous)return;previous=scaled;
    char line[512];std::snprintf(line,sizeof(line),
        "{\"event\":\"npc_speed_sample\",\"tick\":%llu,\"calls\":%llu,\"scaled\":%llu,\"refused\":%llu,\"last_actor\":\"0x%llx\",\"original\":%.9g,\"forwarded\":%.9g,\"factor\":%.9g,\"radius_m\":100}\n",
        static_cast<unsigned long long>(now),static_cast<unsigned long long>(npc_calls.load()),
        static_cast<unsigned long long>(scaled),static_cast<unsigned long long>(npc_refused.load()),
        static_cast<unsigned long long>(npc_last_actor.load()),double(npc_last_original.load()),double(npc_last_scaled.load()),double(meditation::npc_speed::factor));emit(line);
}
