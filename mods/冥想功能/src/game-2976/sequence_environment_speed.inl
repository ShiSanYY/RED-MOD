#include "meditation_controls.hpp"
std::atomic<bool> environment_speed_enabled{};
safetyhook::MidHook* environment_speed_hooks[3]{};
struct EnvironmentSpeedStats {std::atomic<std::uint64_t> calls{},scaled{},refused{},eligible{},delta_refused{};std::atomic<double> extra_seconds{};std::atomic<float> last_delta{};};
EnvironmentSpeedStats environment_speed_stats[3];
void environment_adjust(safetyhook::Context& ctx,unsigned kind){
    const auto error=GetLastError();const auto csr=_mm_getcsr();
    auto& stats=environment_speed_stats[kind];stats.calls.fetch_add(1,std::memory_order_relaxed);
    bool active=environment_speed_enabled.load(std::memory_order_acquire)&&world_weather_factor.load(std::memory_order_acquire)>1.f
        &&speed_seated()&&(real_key(meditation::controls::accelerate_key)&0x8000);
    // 2850 effect simulation receives the unmodified frame delta through
    // 3CDC080 -> 2EF8E60 -> 2EEBD90/2EFA430 -> 3012040. It does not
    // derive its delta from env+248. Scale only this scene-clock addition;
    // leave raw frame delta and the fire's own simulation/age unchanged.
    if(active){Memory m;const Address self=kind==0?ctx.rcx:kind==1?ctx.rdi:0;
        active=meditation::environment_speed::receiver(m,image_base,self,kind!=2);
        if(!active)stats.refused.fetch_add(1,std::memory_order_relaxed);
    }
    if(active){stats.eligible.fetch_add(1,std::memory_order_relaxed);
        const float dt=kind==0?ctx.xmm0.f32[0]:kind==1?ctx.xmm1.f32[0]:ctx.xmm2.f32[0];stats.last_delta.store(dt,std::memory_order_relaxed);}
    const auto extra=meditation::environment_speed::adjust(ctx,kind,active);
    if(active&&!(extra>0))stats.delta_refused.fetch_add(1,std::memory_order_relaxed);
    if(extra>0){stats.scaled.fetch_add(1,std::memory_order_relaxed);stats.extra_seconds.fetch_add(extra,std::memory_order_relaxed);}
    _mm_setcsr(csr);SetLastError(error);
}
void environment_clock_step(safetyhook::Context& c){environment_adjust(c,0);}
void environment_wind_step(safetyhook::Context& c){environment_adjust(c,1);}
void environment_water_step(safetyhook::Context& c){environment_adjust(c,2);}
bool environment_speed_install(){
    using namespace meditation::environment_speed;
    void(*callbacks[])(safetyhook::Context&)={&environment_clock_step,&environment_wind_step,&environment_water_step};
    std::optional<safetyhook::MidHook> prepared[3];
    for(unsigned i=0;i<3;++i){
        if(!code(points[i],prefixes[i]))return false;
        auto hook=safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+points[i]),callbacks[i],safetyhook::MidHook::StartDisabled);
        if(!hook)return false;prepared[i].emplace(std::move(*hook));
    }
    for(unsigned i=0;i<3;++i){environment_speed_hooks[i]=new safetyhook::MidHook(std::move(*prepared[i]));
        if(!environment_speed_hooks[i]->enable())return false;}
    return true;
}
void environment_speed_poll(){
    static ULONGLONG last{};static unsigned baseline{};static std::uint64_t previous{};
    const auto now=GetTickCount64();if(now-last<1000)return;last=now;
    std::uint64_t total{};for(auto& s:environment_speed_stats)total+=s.scaled.load();
    // Report active requests even when no scaling succeeds: the old log hid
    // receiver/delta failures by printing only after the scaled count changed.
    if(baseline++>=5&&total==previous&&world_weather_factor.load()<=1.f)return;previous=total;
    for(unsigned i=0;i<3;++i){auto& s=environment_speed_stats[i];char line[384];
        std::snprintf(line,sizeof(line),"{\"event\":\"environment_speed_sample\",\"tick\":%llu,\"kind\":%u,\"calls\":%llu,\"scaled\":%llu,\"refused\":%llu,\"extra_seconds\":%.9g,\"factor\":8,\"eligible\":%llu,\"delta_refused\":%llu,\"last_delta\":%.9g}\n",
            static_cast<unsigned long long>(now),i,static_cast<unsigned long long>(s.calls.load()),
            static_cast<unsigned long long>(s.scaled.load()),static_cast<unsigned long long>(s.refused.load()),s.extra_seconds.load(),
            static_cast<unsigned long long>(s.eligible.load()),static_cast<unsigned long long>(s.delta_refused.load()),double(s.last_delta.load()));emit(line);
    }
}
