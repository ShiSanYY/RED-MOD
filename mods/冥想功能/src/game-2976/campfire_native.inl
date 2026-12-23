// 07: exclude only our pinned campfire from the observed reason-9 cleanup selection.
#include "observer_host.hpp"
#include "safetyhook.hpp"
#include "campfire_native_descriptor.hpp"
#include "campfire_player_context.hpp"
#include "campfire_save_guard.hpp"
#include "campfire_detached.hpp"
#include "campfire_wait_filter.hpp"
#include "entity_guards.hpp"
#include "campfire_calendar.hpp"
#include "campfire_standing_clock.hpp"
#include "campfire_job_context.hpp"
#include <atomic>
#include <cstdio>
#include <cwchar>
#include <string>
#include <xmmintrin.h>
namespace campfire_native {
using A=std::uintptr_t;
namespace cf=meditation::campfire;
namespace prep=cf::prepare;
struct Span {void* const* data;std::uint32_t count,pad{};};
struct Output {void** data;std::uint32_t count,capacity;};
static_assert(sizeof(Span)==16 && sizeof(Output)==16);
using Batch=std::uint32_t*(*)(void*,std::uint32_t*,const Span*,Output*);
using Apply=std::uint32_t*(*)(void*,std::uint32_t*,void*,void*);
using SelectCleanup=bool(*)(void*,void*,void*);
std::atomic<SelectCleanup> next_select{};
using Job=std::uint32_t*(*)(std::uint32_t*,void*,void*);
std::atomic<Job> next_job{};
std::atomic<unsigned> native_jobs{},matching_jobs{};
ULONGLONG request_started_at{},last_wait_report{};
using Save=void(*)(void*,void*,void*,std::uint8_t,std::uint8_t,void*);
std::atomic<Batch> next_batch{};std::atomic<Apply> next_apply{};std::atomic<Save> next_save{};
std::atomic<DWORD> result{0xffffffffu};
std::atomic<bool> executed{};std::atomic<bool> ready{};std::uint64_t last_attempt{},last_pending_notice{};std::atomic<bool> safe_to_cleanup{};std::atomic<ULONGLONG> safety_sampled_at{};
cf::StandingClock lifetime;
std::atomic<std::uint64_t> command{};std::atomic<A> observed_actor{};std::uint64_t generation{};
bool published{};std::uint32_t owned_entity{};
std::atomic<A> creating{};std::atomic<unsigned> blocked_saves{};
A base{};FILE* file{};HMODULE pinned{};
prep::Api api;prep::Descriptor* descriptor{};
cf::SaveGuard saves;cf::Identity owned{};
bool read(A p,void* out,std::size_t n){meditation::observer_host::Memory memory;return memory.read(p,out,n);}
void phase(const char* name){std::fprintf(file,"{\"event\":\"%s\",\"tick\":%llu,\"thread\":%lu}\n",
    name,GetTickCount64(),GetCurrentThreadId());std::fflush(file);}
void save_replacement(void* self,void* field,void* actor,std::uint8_t reason,std::uint8_t flag,void* output){
    std::uint32_t entity{};
    if(read(reinterpret_cast<A>(actor)+0x60,&entity,4)&&saves.suppress(reinterpret_cast<A>(actor),entity)){
        const auto count=blocked_saves.fetch_add(1);
        if(count<32){std::fprintf(file,"{\"event\":\"own_save_capture_suppressed\",\"reason\":%u,\"flag\":%u,\"tick\":%llu}\n",reason,flag,GetTickCount64());std::fflush(file);}return;
    }
    next_save.load(std::memory_order_acquire)(self,field,actor,reason,flag,output);
}
__attribute__((noinline)) bool cleanup_selection(void* status,void* first,void* second){
    // Only the observed selector call in the reason-9 native sweep. Other
    // callers, identities and field unload/removal routes retain native logic.
    const auto caller=reinterpret_cast<A>(__builtin_return_address(0));
    if(cf::exclude_wait_cleanup(read,base,caller,reinterpret_cast<A>(status),saves)){
        phase("own_campfire_excluded_from_reason9_selection");return false;
    }
    return next_select.load(std::memory_order_acquire)(status,first,second);
}
std::uint32_t* apply_replacement(void* desc,std::uint32_t* error,void* field,void* actor){
    if(reinterpret_cast<A>(desc)==creating.load(std::memory_order_acquire)){
        std::uint32_t entity{};A vt{};
        owned={reinterpret_cast<A>(actor),reinterpret_cast<A>(field),++generation};
        if(!read(owned.reference,&vt,8)||vt!=base+0x5b1de20||!read(owned.reference+0x60,&entity,4)||
           !saves.protect(owned,entity)){*error=0xffffffffu;phase("ownership_refused");return error;}
        std::fprintf(file,"{\"event\":\"own_actor_protected_before_initialization\",\"actor\":\"0x%llx\",\"field\":\"0x%llx\",\"entity\":%u}\n",
            static_cast<unsigned long long>(owned.reference),static_cast<unsigned long long>(owned.scene),entity);std::fflush(file);owned_entity=entity;observed_actor.store(owned.reference,std::memory_order_release);
    }
    return next_apply.load(std::memory_order_acquire)(desc,error,field,actor);
}
void transact(void* field,const cf::PlayerContext& player){
    if(descriptor){phase("previous_unresolved_descriptor_retained_no_new_spawn");return;}
    descriptor=new prep::Descriptor(api);
    phase("prepare_begin");
    auto error=descriptor->prepare(field,player.placement,0x150b14d0);
    if(error){std::fprintf(file,"{\"event\":\"prepare_failed\",\"error\":%u}\n",error);
        delete descriptor;descriptor=nullptr;std::fflush(file);return;}
    void* desc=descriptor->get();const Span span{&desc,1,0};
    void* inline_output[4]{};Output output{inline_output,0,4};
    creating.store(reinterpret_cast<A>(desc),std::memory_order_release);
    phase("publish_begin");error=0xffffffffu;
    next_batch.load(std::memory_order_acquire)(field,&error,&span,&output);
    creating.store(0,std::memory_order_release);
    const A actor=descriptor->actor();
    std::fprintf(file,"{\"event\":\"publish_result\",\"error\":%u,\"actor\":\"0x%llx\",\"outputs\":%u,"
        "\"position\":[%.5f,%.5f,%.5f]}\n",error,static_cast<unsigned long long>(actor),output.count,
        player.placement.position[0],player.placement.position[1],player.placement.position[2]);std::fflush(file);
    if(output.data!=inline_output){
        // Identical allocator selection to 26cb2f0's output-vector cleanup.
        A slots{};__asm__ volatile("movq %%gs:0x58, %0":"=r"(slots));
        A tls{};unsigned char alternate{};
        if(!read(slots,&tls,8)||!read(tls+0x1fd,&alternate,1)){
            phase("unexpected_output_retained");return;
        }
        reinterpret_cast<void(*)(void*)>(base+(alternate?0x47f03bc:0x47f02bc))(output.data);
    }
    if(error || !actor || actor!=owned.reference){phase("failed_transaction_retained_for_diagnosis");return;}
    published=true;phase("interactive_campfire_created");
}
void removal_observer(SafetyHookContext& ctx){
    const A actor=observed_actor.load(std::memory_order_acquire);
    if(!actor||ctx.rcx!=actor)return;
    A caller{};std::uint16_t state{};std::uint8_t reason{};std::uint32_t aux{};
    read(ctx.rsp,&caller,8);read(actor+0x5e,&state,2);read(actor+0x9c,&reason,1);read(actor+0x98,&aux,4);
    std::fprintf(file,"{\"event\":\"own_native_removal_observed\",\"caller\":\"0x%llx\",\"state\":%u,\"reason\":%u,\"aux\":%u,\"tick\":%llu}\n",
        static_cast<unsigned long long>(caller-base),state,reason,aux,GetTickCount64());std::fflush(file);
}
bool remove_owned(){
    if(!descriptor)return true;
    if(!published){phase("unresolved_creation_retained");return false;}
    // Native wait/streaming may already have detached our object. A second
    // native remove then returns an error and must not permanently block release.
    if(!cf::detached(read,base,owned,owned_entity)){
        std::uint32_t aux{},error=0xffffffffu;
        if(!read(base+0x6cf6cb8,&aux,4)){phase("remove_parameter_unavailable");return false;}
        phase("native_remove_begin");
        reinterpret_cast<std::uint32_t*(*)(void*,std::uint32_t*,std::uint8_t,std::uint32_t)>(base+0x2068340)(
            reinterpret_cast<void*>(owned.reference),&error,0x41,aux);
        std::fprintf(file,"{\"event\":\"native_remove_result\",\"error\":%u}\n",error);std::fflush(file);
        if(!cf::detached(read,base,owned,owned_entity)){
            phase("remove_incomplete_reference_retained_can_retry");return false;
        }
    }else phase("already_detached_skip_duplicate_native_remove");
    phase("detached_verified_release_begin");
    observed_actor.store(0,std::memory_order_release);
    saves.retire(owned);delete descriptor;descriptor=nullptr;published=false;owned={};owned_entity=0;lifetime.clear();
    phase("descriptor_release_complete");return true;
}

void request(){
    native_jobs=0;matching_jobs=0;request_started_at=GetTickCount64();last_wait_report=request_started_at;
    command.store(lifetime.begin(),std::memory_order_release);phase("meditation_campfire_request_queued");
}
void cancel_request(){if(command.exchange(0,std::memory_order_acq_rel))phase("pending_request_cancelled_meditation_inactive_or_moving");}
// The client/sequencer thread only posts state. Never call a native create,
// remove or descriptor destructor from this entry point.
void tick(bool cleanup_safe,bool meditating){
    safe_to_cleanup.store(cleanup_safe,std::memory_order_release);
    safety_sampled_at.store(GetTickCount64(),std::memory_order_release);
    const auto real_now=GetTickCount64();
    if(command.load(std::memory_order_acquire)&&real_now-last_wait_report>=5000){
        last_wait_report=real_now;
        std::fprintf(file,"{\"event\":\"pending_native_job_status\",\"elapsed_ms\":%llu,\"jobs\":%u,\"player_jobs\":%u}\n",
            real_now-request_started_at,native_jobs.load(),matching_jobs.load());std::fflush(file);
    }
    // Sample on the confirmed return to standing, not on a later native batch.
    if(lifetime.needs_start()&&!meditating&&cleanup_safe){
        meditation::observer_host::Memory memory;std::uint64_t now{};
        if(cf::calendar(memory,base,now)){
            lifetime.stand(now);phase("standing_confirmed_game_day_countdown_started");
        }
    }
}
void pending_notice(const char* event){
    const auto now=GetTickCount64();
    if(now-last_pending_notice>=1000){last_pending_notice=now;phase(event);}
}
void service(void* field){
    if(!ready||executed.exchange(true,std::memory_order_acq_rel))return;
    const auto last_error=GetLastError();const auto mxcsr=_mm_getcsr();
    struct Restore{DWORD e;unsigned m;~Restore(){executed.store(false,std::memory_order_release);_mm_setcsr(m);SetLastError(e);}} restore{last_error,mxcsr};
    // Called only with a borrowed original-batch field, or with the original
    // player job's actor attachment and an explicitly held native field scope.
    if(descriptor&&published&&cf::detached(read,base,owned,owned_entity))remove_owned();
    meditation::observer_host::Memory clock_memory;std::uint64_t now{};
    if(!cf::calendar(clock_memory,base,now)){
        if(command.load(std::memory_order_acquire))pending_notice("pending_request_calendar_unavailable");
        return;
    }
    const auto real_now=GetTickCount64(),sample=safety_sampled_at.load(std::memory_order_acquire);
    const bool safe=safe_to_cleanup.load(std::memory_order_acquire)&&real_now>=sample&&real_now-sample<=500;
    if(published&&lifetime.expired(now)&&safe&&real_now-last_attempt>=1000){
        last_attempt=real_now;phase("game_day_elapsed_cleanup");remove_owned();
    }
    if(!command.load(std::memory_order_acquire))return;
    cf::PlayerContext player;
    if(!cf::player_context(read,base,player)||player.field!=reinterpret_cast<A>(field)){
        pending_notice("pending_request_player_or_field_unavailable");return;
    }
    const auto request_id=command.exchange(0,std::memory_order_acq_rel);if(!request_id)return;
    phase("native_context_create_begin");
    if(remove_owned()){transact(field,player);if(published)lifetime.bind(request_id);}
    return;
}

std::uint32_t* batch_replacement(void* field,std::uint32_t* error,const Span* span,Output* output){
    auto* returned=next_batch.load(std::memory_order_acquire)(field,error,span,output);
    service(field);return returned;
}
__attribute__((noinline)) std::uint32_t* job_replacement(std::uint32_t* error,void* definition,void* context){
    const auto caller=reinterpret_cast<A>(__builtin_return_address(0));
    auto* returned=next_job.load(std::memory_order_acquire)(error,definition,context);
    if(!ready||(!command.load(std::memory_order_acquire)&&!observed_actor.load(std::memory_order_acquire))||executed.load())return returned;
    native_jobs.fetch_add(1,std::memory_order_relaxed);
    const auto last_error=GetLastError();const auto mxcsr=_mm_getcsr();
    struct Restore{DWORD e;unsigned m;~Restore(){_mm_setcsr(m);SetLastError(e);}} restore{last_error,mxcsr};
    A slots{},tls{};unsigned char role{};
    __asm__ volatile("movq %%gs:0x58, %0":"=r"(slots));
    if(!read(slots,&tls,8)||!read(tls+0x1ec,&role,1))return returned;
    const auto actor=cf::job_actor(read,base,caller,reinterpret_cast<A>(context),role);
    if(!actor)return returned;
    cf::PlayerContext player;
    if(!cf::player_context(read,base,player)||player.actor!=actor)return returned;
    if(matching_jobs.fetch_add(1,std::memory_order_relaxed)==0)phase("native_player_job_context_confirmed");
    // Original dispatcher still owns the actor attachment. Acquire/release the
    // same field attachment used inside native equipment-spawn handler 2816320.
    alignas(16) std::array<std::byte,0x30> scope{};
    reinterpret_cast<void*(*)(void*,void*)>(base+0x28fb8b0)(reinterpret_cast<void*>(actor),scope.data());
    struct ScopeRelease{A b;void* p;~ScopeRelease(){reinterpret_cast<void(*)(void*)>(b+0x20d3190)(p);}} release{base,scope.data()};
    A vt{},field{};std::memcpy(&vt,scope.data(),8);std::memcpy(&field,scope.data()+8,8);
    if(vt!=base+0x5912e60||scope[0x10]==std::byte{}||field!=player.field)return returned;
    service(reinterpret_cast<void*>(field));return returned;
}
DWORD initialize(){
    wchar_t exe[32768]{};if(!GetModuleFileNameW(nullptr,exe,32768)){result=5;return 5;}
    const wchar_t* name=std::wcsrchr(exe,L'\\');name=name?name+1:exe;
    if(std::wcscmp(name,L"CrimsonDesert.exe")||!meditation::observer_host::supported_file(exe)){result=5;return 5;}
    base=reinterpret_cast<A>(GetModuleHandleW(nullptr));
    for(const auto& guard:entity_guards){std::array<unsigned char,16> bytes{};
        if(!read(base+guard.rva,bytes.data(),16)||bytes!=guard.bytes){result=6;return 6;}}
    api={reinterpret_cast<decltype(api.construct)>(base+0x27a4880),reinterpret_cast<decltype(api.destroy)>(base+0x278f260),
        reinterpret_cast<decltype(api.uuid)>(base+0x26ad4c0),reinterpret_cast<decltype(api.initialize)>(base+0x278f490),
        reinterpret_cast<decltype(api.validate)>(base+0x27a5cc0),read,phase,base+0x5b04c68,base+0x58b0b20};
    wchar_t local[32768]{};const auto length=GetEnvironmentVariableW(L"LOCALAPPDATA",local,32768);
    if(!length||length>=32768){result=7;return 7;}
    const std::wstring folder=std::wstring(local)+L"\\CrimsonMeditation";
    if(!CreateDirectoryW(folder.c_str(),nullptr)&&GetLastError()!=ERROR_ALREADY_EXISTS){result=7;return 7;}
    const auto path=folder+L"\\Campfire-speed-effects-dev-"+std::to_wstring(GetCurrentProcessId())+L"-"+std::to_wstring(GetTickCount64())+L".jsonl";
    file=_wfopen(path.c_str(),L"wx");if(!file){result=7;return 7;}
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,
        reinterpret_cast<LPCWSTR>(&tick),&pinned)){result=8;return 8;}
    auto save=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x28c5800),save_replacement,safetyhook::InlineHook::StartDisabled);
    auto batch=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x2af9ae0),batch_replacement,safetyhook::InlineHook::StartDisabled);
    auto apply=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x27a4a40),apply_replacement,safetyhook::InlineHook::StartDisabled);
    auto observe=safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x28f2c70),removal_observer,safetyhook::MidHook::StartDisabled);
    auto select=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x2950a20),cleanup_selection,safetyhook::InlineHook::StartDisabled);
    auto job=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x2774b20),job_replacement,safetyhook::InlineHook::StartDisabled);
    if(!save||!batch||!apply||!observe||!select||!job){result=9;return 9;}
    auto* job_hook=new safetyhook::InlineHook(std::move(*job));next_job=job_hook->original<Job>();
    auto* selection_hook=new safetyhook::InlineHook(std::move(*select));next_select=selection_hook->original<SelectCleanup>();
    auto* observation_hook=new safetyhook::MidHook(std::move(*observe));
    auto* save_hook=new safetyhook::InlineHook(std::move(*save));auto* apply_hook=new safetyhook::InlineHook(std::move(*apply));
    auto* batch_hook=new safetyhook::InlineHook(std::move(*batch));
    next_save=save_hook->original<Save>();next_apply=apply_hook->original<Apply>();next_batch=batch_hook->original<Batch>();
    if(!job_hook->enable()||!selection_hook->enable()||!observation_hook->enable()||!save_hook->enable()||!apply_hook->enable()||!batch_hook->enable()){result=10;return 10;}
    phase("native_campfire_integrated_ready");ready=true;result=0;return 0;
}
}
