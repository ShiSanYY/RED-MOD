#include "meditation_controls.hpp"
using WeatherTick=void(*)(Address,float);
std::atomic<WeatherTick> weather_original[meditation::weather::tick_count]{};
safetyhook::InlineHook* weather_hooks[meditation::weather::tick_count]{};
std::atomic<bool> weather_enabled{};
struct WeatherStats {
    std::atomic<std::uint64_t> calls{},scaled{},refused{};
    std::atomic<double> input_seconds{},output_seconds{};
    std::atomic<float> last_input{},last_output{};
};
WeatherStats weather_stats[meditation::weather::tick_count];

void weather_forward(Address self,float dt,unsigned kind){
    const auto error=GetLastError();const auto next=weather_original[kind].load(std::memory_order_acquire);
    auto& stats=weather_stats[kind];stats.calls.fetch_add(1,std::memory_order_relaxed);
    const float factor=world_weather_factor.load(std::memory_order_acquire);
    bool eligible=weather_enabled.load(std::memory_order_acquire)&&factor>=1
        &&speed_seated()&&(real_key(meditation::controls::accelerate_key)&0x8000);
    if(eligible){Memory memory;eligible=meditation::weather::receiver(memory,image_base,self,kind);
        if(!eligible)stats.refused.fetch_add(1,std::memory_order_relaxed);}
    const float forwarded=meditation::weather::delta(dt,factor,eligible);
    if(forwarded!=dt&&std::isfinite(dt)){
        stats.scaled.fetch_add(1,std::memory_order_relaxed);
        stats.input_seconds.fetch_add(dt,std::memory_order_relaxed);
        stats.output_seconds.fetch_add(forwarded,std::memory_order_relaxed);
        stats.last_input.store(dt,std::memory_order_relaxed);stats.last_output.store(forwarded,std::memory_order_relaxed);
    }
    SetLastError(error);next(self,forwarded);
}
void weather_manager_tick(Address self,float dt){weather_forward(self,dt,0);}
void weather_cloud_tick(Address self,float dt){weather_forward(self,dt,1);}
void weather_transition_tick(Address self,float dt){weather_forward(self,dt,2);}
#ifdef SEQUENCE_WEATHER_NATIVE
void weather_climate_tick(Address self,float dt){weather_forward(self,dt,3);}
#endif
bool weather_install(){
    WeatherTick replacements[]={&weather_manager_tick,&weather_cloud_tick,&weather_transition_tick
#ifdef SEQUENCE_WEATHER_NATIVE
        ,&weather_climate_tick
#endif
    };
    static_assert(sizeof(replacements)/sizeof(replacements[0])==meditation::weather::tick_count);
    std::optional<safetyhook::InlineHook> prepared[meditation::weather::tick_count];
    for(unsigned i=0;i<meditation::weather::tick_count;++i){
        if(!code(meditation::weather::tick_rvas[i],meditation::weather::prefixes[i]))return false;
        auto hook=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+meditation::weather::tick_rvas[i]),replacements[i],safetyhook::InlineHook::StartDisabled);
        if(!hook)return false;prepared[i].emplace(std::move(*hook));
    }
    for(unsigned i=0;i<meditation::weather::tick_count;++i){
        weather_hooks[i]=new safetyhook::InlineHook(std::move(*prepared[i]));
        weather_original[i].store(weather_hooks[i]->original<WeatherTick>(),std::memory_order_release);
        if(!weather_hooks[i]->enable())return false;
    }
    return true;
}
void weather_poll(){
    static ULONGLONG last{};static unsigned baseline{};static std::uint64_t prior_scaled{};
    const auto now=GetTickCount64();if(now-last<1000)return;last=now;
    std::uint64_t total{};for(const auto& s:weather_stats)total+=s.scaled.load();
    if(baseline>=5&&total==prior_scaled)return;++baseline;prior_scaled=total;
    for(unsigned i=0;i<meditation::weather::tick_count;++i){const auto& s=weather_stats[i];char line[640];
        std::snprintf(line,sizeof(line),"{\"event\":\"weather_tick_sample\",\"tick\":%llu,\"kind\":%u,\"calls\":%llu,\"scaled\":%llu,\"refused\":%llu,\"input_seconds\":%.9g,\"output_seconds\":%.9g,\"last_input\":%.9g,\"last_output\":%.9g,\"factor\":%.9g}\n",
            static_cast<unsigned long long>(now),i,static_cast<unsigned long long>(s.calls.load()),static_cast<unsigned long long>(s.scaled.load()),static_cast<unsigned long long>(s.refused.load()),
            s.input_seconds.load(),s.output_seconds.load(),double(s.last_input.load()),double(s.last_output.load()),double(world_weather_factor.load()));emit(line);
    }
}
