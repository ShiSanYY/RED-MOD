#include "meditation_leaf_filter.hpp"
safetyhook::MidHook* leaf_filter_hook{};
std::atomic<std::uint64_t> leaf_filter_suppressed{};
void leaf_filter_adjust(safetyhook::Context& ctx){
    const auto error=GetLastError();
    const auto csr=_mm_getcsr();
    {
        meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);
        if(lease&&(owned_key.load(std::memory_order_acquire)||(gate.direct()&&gate.meditation_claimed()))&&owned.thread==GetCurrentThreadId()
            &&sit_phase.load(std::memory_order_acquire)==SitPhase::complete){
            Memory memory;
            if(meditation::leaf_filter::matches(memory,image_base,ctx.rdi,ctx.r9,owned.actor)){
                // Native 452F60 has initialized output id to -1. Its next TEST
                // rejects an empty resource before copying any effect references.
                // Alter only this invocation's register, not the shared request.
                ctx.r9=0;
                leaf_filter_suppressed.fetch_add(1,std::memory_order_relaxed);
            }
        }
    }
    _mm_setcsr(csr);SetLastError(error);
}
bool leaf_filter_install(){
    constexpr Address at=0x4c448a;
    if(!code(at,"4d85c90f84fd0900004138190f84f4090000488d4d80e87b1dad02900fb69589"))return false;
    auto hook=safetyhook::MidHook::create(reinterpret_cast<void*>(image_base+at),&leaf_filter_adjust,
                                        safetyhook::MidHook::StartDisabled);
    if(!hook)return false;
    leaf_filter_hook=new safetyhook::MidHook(std::move(*hook));
    return bool(leaf_filter_hook->enable());
}
void leaf_filter_poll(){
    static std::uint64_t previous{};
    const auto count=leaf_filter_suppressed.load(std::memory_order_relaxed);
    if(count==previous)return;
    previous=count;
    char line[160];std::snprintf(line,sizeof(line),"{\"event\":\"meditation_leaf_suppressed\",\"count\":%llu}\n",
                               static_cast<unsigned long long>(count));emit(line);
}
