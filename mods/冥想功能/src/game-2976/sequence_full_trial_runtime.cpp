// First single-shot full native performance trial. No body-only fallback,
// guessed completion, save access, hot reload, or automatic repeat.
#include "observer_host.hpp"
#include "meditation_controls.hpp"
#include "sit_transition_window.hpp"
#include "shared_entry.hpp"
#include "action_catalog.hpp"
#include "action_rotation.hpp"
#ifdef SEQUENCE_ROTATING_DANCE
#include "dance_rotation.hpp"
#endif
#include "sequence_trial_context.hpp"
#include "sequence_trial_gate.hpp"
#include "safetyhook.hpp"
#include <cstdio>
#include <string>
#ifdef SEQUENCE_SIT_TO_SEATED
#include "native_clip_boundary.hpp"
#include "boundary_vtable_slot.hpp"
#endif
#ifdef SEQUENCE_ENTRY_READY
#include "sequence_ready_claim.hpp"
#include "background_playback.hpp"
#endif
#ifdef SEQUENCE_SIT_FEEDBACK
#include "native_clip_clock.hpp"
#include <optional>
#endif
#ifdef SEQUENCE_MENU_RETURN_FILTER
#include "sequence_menu_return.hpp"
#endif
#ifdef SEQUENCE_SIT_HANDOFF
#include "sequence_sit_handoff.hpp"
#include "native_clip_resolver.hpp"
#ifdef SEQUENCE_IMMEDIATE_SIT
#include "prepared_sit_pair.hpp"
#endif
#endif

#include "campfire_native.inl"

namespace {
namespace trial=meditation::sequence_trial;
namespace lifecycle=meditation::sequence_lifecycle;
using Address=std::uintptr_t;
using meditation::observer_host::Memory;
struct TrialRecord {
    lifecycle::Record context{};
    trial::Submission submission{};
    std::array<float,3> position{};
    float angle{};
    const char* event{};
    std::uint8_t reason{},reason_field{};
    std::uint32_t menu_scope_status{};
    std::uint8_t menu_lifetime_flag{},menu_reopen_flag{};
    int clip_channel{-1};
    std::uint32_t clip_key{},clip_id{0xffffffffu};
    std::uint64_t native_return_tick{};
#ifdef SEQUENCE_SIT_FEEDBACK
    Address clip_clock{};
    std::uint32_t expected_clip_id{0xffffffffu},clock_read_misses{};
    float clip_previous{},clip_current{},clip_end{};
    unsigned clip_wrap{},clip_boundary{};
#endif
};
#ifdef SEQUENCE_SIT_TO_SEATED
constexpr unsigned record_limit=64;
#elif defined(SEQUENCE_SIT_FEEDBACK)
constexpr unsigned record_limit=48;
#else
constexpr unsigned record_limit=24;
#endif
#ifdef SEQUENCE_REPEATABLE
meditation::repeatable::Records<record_limit,TrialRecord> records;
meditation::repeatable::Callbacks cycle_callbacks;
std::uint64_t cycle_serial{};
#else
meditation::sequence_observer::Records<record_limit,TrialRecord> records;
#endif
meditation::SharedEntry gate;
actions::Rotation<11> action_rotation;
unsigned selected_action_index{};
int action_key=0x7b;
int direct_key=0x79;
std::atomic<lifecycle::Tick> original_tick{};
std::atomic<lifecycle::End> original_start{},original_exit{};
std::atomic_flag update_busy=ATOMIC_FLAG_INIT;
std::atomic<bool> started{},exit_seen{},finalized{};
std::atomic<std::uint64_t> owned_key{},submitted_at{};
// Immutable once published through owned_key (release/acquire).
lifecycle::Record owned{};
Address image_base{};
#ifdef SEQUENCE_ROTATING_DANCE
meditation::DanceRotation dance_rotation;
unsigned selected_dance_index{};
#endif
HANDLE log_file=INVALID_HANDLE_VALUE;
safetyhook::InlineHook *tick_hook{},*start_hook{},*exit_hook{};
#ifdef SEQUENCE_MENU_RETURN_FILTER
namespace menu_return=meditation::sequence_menu_return;
thread_local menu_return::Scope cleanup_scope{};
std::atomic<lifecycle::End> original_cleanup{},original_ui_event{};
safetyhook::InlineHook *cleanup_hook{},*ui_event_hook{};
std::atomic<bool> cleanup_recorded{},forwarded_menu_recorded{};
std::atomic<bool> menu_was_suppressed{},cleanup_completed{};
#endif


void emit(const char* line){if(log_file!=INVALID_HANDLE_VALUE){
#ifdef SEQUENCE_RELEASE
    if(!meditation::release::reserve_log(std::strlen(line)))return;
#endif
    DWORD done{};WriteFile(log_file,line,DWORD(std::strlen(line)),&done,nullptr);}}
void event(const char* name,std::uint64_t serial=0){char line[240];std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"pid\":%lu,\"tick\":%llu,\"serial\":%llu}\n",name,static_cast<unsigned long>(GetCurrentProcessId()),static_cast<unsigned long long>(GetTickCount64()),static_cast<unsigned long long>(serial));emit(line);}
void publish(const TrialRecord& record){auto i=records.reserve();if(i!=decltype(records)::unavailable){records.writable(i)=record;records.publish(i);}}
void flush(){for(unsigned i=0;i<record_limit;++i)if(auto r=records.ready(i)){
    const auto& c=r->context;const auto& s=r->submission;char line[1900];
    std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"serial\":%llu,\"tick\":%llu,\"thread\":%u,\"caller_rva\":\"0x%llx\",\"system\":\"0x%llx\",\"actor\":\"0x%llx\",\"manager\":\"0x%llx\",\"stage\":\"0x%llx\",\"stage_key\":\"0x%llx\",\"sequence_id\":%u,\"name\":\"%s\",\"position\":[%.9g,%.9g,%.9g],\"angle\":%.9g,\"delta1\":%.9g,\"delta2\":%.9g,\"key_called\":%s,\"submit_called\":%s,\"result\":%u,\"output_matches\":%s,\"reason\":%u,\"reason_260\":%u,\"before_28b\":%u,\"after_28b\":%u,\"before_441\":%u,\"after_441\":%u,\"menu_scope_status\":%u,\"menu_lifetime_flag\":%u,\"menu_reopen_flag\":%u,\"clip_channel\":%d,\"clip_key\":%u,\"clip_id\":%u,\"native_return_tick\":%llu,\"after_read\":%s}\n",
        r->event,static_cast<unsigned long long>(c.serial),static_cast<unsigned long long>(c.tick),c.thread,
        static_cast<unsigned long long>(c.caller?c.caller-image_base:0),static_cast<unsigned long long>(c.system),
        static_cast<unsigned long long>(c.actor),static_cast<unsigned long long>(c.manager),static_cast<unsigned long long>(c.stage),
        static_cast<unsigned long long>(c.stage_key),c.sequence_id,c.name.data(),double(r->position[0]),double(r->position[1]),double(r->position[2]),double(r->angle),double(c.delta1),double(c.delta2),
        s.key_called?"true":"false",s.submit_called?"true":"false",s.result,s.output_matches?"true":"false",r->reason,r->reason_field,
        c.before_28b,c.after_28b,c.before_441,c.after_441,r->menu_scope_status,r->menu_lifetime_flag,r->menu_reopen_flag,r->clip_channel,r->clip_key,r->clip_id,static_cast<unsigned long long>(r->native_return_tick),c.after_read?"true":"false");
#ifdef SEQUENCE_SIT_FEEDBACK
    const auto length=std::strlen(line);
    if(length>=2&&length+360<sizeof(line))std::snprintf(line+length-2,sizeof(line)-length+2,
        ",\"clip_clock\":\"0x%llx\",\"expected_clip_id\":%u,\"clock_read_misses\":%u,\"clip_previous\":%.9g,\"clip_current\":%.9g,\"clip_end\":%.9g,\"clip_wrap\":%u,\"clip_boundary\":%u}\n",
        static_cast<unsigned long long>(r->clip_clock),r->expected_clip_id,r->clock_read_misses,
        double(r->clip_previous),double(r->clip_current),double(r->clip_end),r->clip_wrap,r->clip_boundary);
#endif
    emit(line);records.consumed(i);
}}
bool code(Address rva,const char* expected){
    std::uint8_t actual[32]{},bytes[32]{};if(std::strlen(expected)!=64)return false;
    for(unsigned i=0;i<32;++i){unsigned v{};if(std::sscanf(expected+i*2,"%2x",&v)!=1)return false;bytes[i]=std::uint8_t(v);}
    Memory memory;return memory.read(image_base+rva,actual,32)&&std::memcmp(actual,bytes,32)==0;
}
bool call_sites(){return code(0xa9ca40,"4c89442418488954241048894c2408555356574154415541564157488dac2438")
    &&code(0x1f6b6e0,"e91b50ea0be92513a6fee88a9b7ae9ee5fa3fd420e44f9ccb685ec145c0f830d");}

Address tracked_submit(Address,std::uint32_t*,meditation::sequence_request::Fields*,meditation::sequence_request::BindingView*);
// Both the prepared-sit release path and the legacy path use this entry.
trial::Submission submit_dance(const trial::Context& context){
    auto submission=trial::submit(reinterpret_cast<trial::NewKey>(image_base+0x1f6b6e0),&tracked_submit,context);
    if(submission.submit_called&&submission.result==0&&submission.output_matches)campfire_native::request();
    return submission;
}
#ifdef SEQUENCE_SIT_HANDOFF
#include "sequence_sit_runtime.inl"
#endif

Address tracked_submit(Address manager,std::uint32_t* output,meditation::sequence_request::Fields* request,meditation::sequence_request::BindingView* bindings){
    // Publish identity before entering the native request: synchronous callbacks
    // must already be attributable to this request.
    owned_key.store(request->stage_key,std::memory_order_release);
    submitted_at.store(GetTickCount64(),std::memory_order_release);
    return reinterpret_cast<trial::Submit>(image_base+0xa9ca40)(manager,output,request,bindings);
}
#ifdef SEQUENCE_REPEATABLE
#include "sequence_repeatable.inl"
#endif
#ifdef SEQUENCE_SPEED
#include "sequence_speed.inl"
#endif
#ifdef SEQUENCE_WEATHER
#include "sequence_weather.inl"
#endif
#ifdef SEQUENCE_NPC_SPEED
#include "sequence_npc_speed.inl"
#endif
#ifdef SEQUENCE_ENVIRONMENT_SPEED
#include "sequence_environment_speed.inl"
#endif
#include "sequence_leaf_filter.inl"
#ifdef SEQUENCE_FREE_CAMERA
#include "sequence_camera.inl"
#endif
#ifdef SEQUENCE_EQUIPMENT
#include "sequence_equipment.inl"
#endif
struct UpdateGuard{~UpdateGuard(){update_busy.clear(std::memory_order_release);}};
__attribute__((noinline)) void update(Address system,float a,float b){
#ifdef SEQUENCE_EQUIPMENT
    if(reinterpret_cast<Address>(__builtin_return_address(0))!=image_base+0xad25b4
        ||!std::isfinite(a)||!std::isfinite(b)||a<=0.f||b<=0.f||update_busy.test_and_set(std::memory_order_acquire)){
        original_tick.load(std::memory_order_acquire)(system,a,b);return;
    }
    UpdateGuard guard;
    direct_seated_before_update(system,std::min(a,b));
    equipment_before_update(system);
    original_tick.load(std::memory_order_acquire)(system,a,b);
#else
    original_tick.load(std::memory_order_acquire)(system,a,b);
    if(reinterpret_cast<Address>(__builtin_return_address(0))!=image_base+0xad25b4
        ||!std::isfinite(a)||!std::isfinite(b)||a<=0.f||b<=0.f||update_busy.test_and_set(std::memory_order_acquire))return;
    UpdateGuard guard;
#endif
#ifdef SEQUENCE_REPEATABLE
    cycle_after_update(system);
#endif
#ifdef SEQUENCE_SIT_FEEDBACK
    sit_feedback_after_update(system);
#endif
#ifdef SEQUENCE_SIT_TO_SEATED
    seated_after_update(system);
#endif
#ifdef SEQUENCE_SIT_HANDOFF
    sit_after_update(system);
#endif
#ifdef SEQUENCE_SPEED
    speed_after_update(system);
#endif
#ifdef SEQUENCE_EQUIPMENT
    equipment_after_update(system);
#endif
    if(gate.state()!=trial::Gate::claimed||sit_stop.load()||sit_direction())campfire_native::cancel_request();
    {Memory camp_memory;trial::Context camp_context{};
     const bool safe=trial::current(camp_memory,image_base,system,camp_context)&&cycle_idle(camp_context.objects.actor);
     campfire_native::tick(safe||speed_seated(),gate.meditation_claimed());}
    if(gate.state()!=trial::Gate::pending)return;
    // F12 keeps its foreground-only, no-movement launch contract even when
    // background continuation is enabled for F11 meditation.
    if(gate.action()&&(!sit_foreground()||sit_direction())){gate.cancel();return;}
#ifdef SEQUENCE_REPEATABLE
    Memory idle_memory;trial::Context idle_context{};
    if(!trial::current(idle_memory,image_base,system,idle_context)||!cycle_idle(idle_context.objects.actor))return;
#endif
#ifdef SEQUENCE_ENTRY_READY
    const auto token=trial::take_ready(gate,GetTickCount64(),sit_playback_allowed(),sit_direction());if(!token)return;
#else
    const auto token=gate.take(GetTickCount64());if(!token)return;
#endif
#ifdef SEQUENCE_REPEATABLE
    cycle_serial=token;
#endif
    TrialRecord record{};auto& r=record.context;r.serial=token;r.tick=GetTickCount64();r.thread=GetCurrentThreadId();
    r.caller=reinterpret_cast<Address>(__builtin_return_address(0));r.delta1=a;r.delta2=b;
    Memory memory;trial::Context context{};
    if(!trial::current(memory,image_base,system,context)) {record.event="refused_current_context";publish(record);return;}
    r.actor=context.objects.actor;r.manager=context.objects.manager;r.system=system;
    record.position=context.fields.position;record.angle=context.fields.angle;
    if(gate.action()){
        std::uint32_t seed{};
        if(!action_rotation.initialized()&&BCryptGenRandom(nullptr,reinterpret_cast<PUCHAR>(&seed),sizeof(seed),BCRYPT_USE_SYSTEM_PREFERRED_RNG)<0){
            record.event="action_refused_random_source";publish(record);return;
        }
        unsigned available{};
        for(unsigned i=0;i<actions::definitions.size();++i){Memory m;if(trial::cached(m,image_base,actions::definitions[i]))available|=1u<<i;}
        std::minstd_rand random(seed);const auto choice=action_rotation.select(available,random);
        if(!choice){record.event="action_refused_definition_not_cached";publish(record);return;}
        if(!call_sites()){record.event="action_refused_submission_code_changed";publish(record);return;}
        Address menu_event{};Memory menu_memory;
        if(!menu_return::event_target(menu_memory,image_base,menu_event)){record.event="action_refused_menu_contract";publish(record);return;}
        selected_action_index=*choice;trial::selected_definition=actions::definitions[*choice];
        std::memcpy(r.name.data(),trial::selected_definition.verified_name.data(),trial::selected_definition.verified_name.size());
        owned=r;
        // No sitting handoff, equipment hiding, speed mode, or campfire request.
        record.submission=trial::submit(reinterpret_cast<trial::NewKey>(image_base+0x1f6b6e0),&tracked_submit,context);
        r.stage_key=record.submission.key;r.tick=GetTickCount64();
        record.event=record.submission.submit_called?"action_native_request_returned":"action_refused_native_key";publish(record);return;
    }
    if(!gate.direct()){
#ifdef SEQUENCE_RANDOM_DANCE
    std::uint32_t seed{};
#ifdef SEQUENCE_ROTATING_DANCE
    if(!dance_rotation.initialized())
#endif
    if(BCryptGenRandom(nullptr,reinterpret_cast<PUCHAR>(&seed),sizeof(seed),BCRYPT_USE_SYSTEM_PREFERRED_RNG)<0){record.event="refused_random_source";publish(record);return;}
    std::minstd_rand random(seed);
#ifdef SEQUENCE_ROTATING_DANCE
    std::uint8_t available{};
    for(unsigned i=0;i<trial::dance_definitions.size();++i){Memory m;if(trial::cached(m,image_base,trial::dance_definitions[i]))available|=std::uint8_t(1u<<i);}
    const bool first_dance=!dance_rotation.initialized();
    if(first_dance)event("dance_first_available_mask",available);
    const auto choice=dance_rotation.select(available,random);
    if(!choice){record.event=first_dance?"refused_first_dance_catalog_incomplete":"refused_next_ordered_dance_not_cached";publish(record);return;}
    if(first_dance)event("dance_first_random_choice",*choice);
    selected_dance_index=*choice;
#else
    const auto choice=trial::select_cached_dance([&](const auto& definition){Memory m;return trial::cached(m,image_base,definition);},random);
    if(!choice){record.event="refused_no_cached_dance";publish(record);return;}
#endif
    trial::selected_definition=trial::dance_definitions[*choice];
#endif
    if(!trial::cached(memory,image_base,trial::selected_definition)){record.event="refused_definition_not_cached";publish(record);return;}
    if(!call_sites()){record.event="refused_submission_code_changed";publish(record);return;}
#ifdef SEQUENCE_MENU_RETURN_FILTER
    Address menu_event{};Memory menu_memory;
    if(!menu_return::event_target(menu_memory,image_base,menu_event)){record.event="refused_menu_return_contract";publish(record);return;}
#endif
    std::memcpy(r.name.data(),trial::selected_definition.verified_name.data(),trial::selected_definition.verified_name.size());
    }
    owned=r;
#ifdef SEQUENCE_SIT_HANDOFF
    Memory sit_memory;
#ifdef SEQUENCE_ENTRY_READY
    if(!sit_memory.read(image_base+0x6d69190,&sit_owned_world,8)||!sit_owned_world){
        record.event="refused_sit_initial_world_read";publish(record);return;
    }
    if(!sit_playback_allowed()){record.event="refused_sit_background_policy_after_claim";publish(record);return;}
    if(sit_direction()){record.event="refused_sit_direction_changed_after_claim";publish(record);return;}
#else
    if(!sit_memory.read(image_base+0x6d69190,&sit_owned_world,8)||!sit_owned_world||!sit_foreground()||sit_direction()){
        record.event="refused_sit_handoff_initial_state";publish(record);return;
    }
#endif
    sit_owned_handle=context.fields.actor;
#ifdef SEQUENCE_IMMEDIATE_SIT
    sit_prepare();return;
#endif
#endif
    record.submission=submit_dance(context);
    r.stage_key=record.submission.key;r.tick=GetTickCount64();
    record.event=record.submission.submit_called?"native_request_returned":"refused_native_key";publish(record);
}
bool matching(Address callback,lifecycle::Record& record,bool require_player){
    const auto key=owned_key.load(std::memory_order_acquire);if(!key)return false;
    Memory memory;
    return lifecycle::stage(memory,image_base,callback,record,require_player)&&record.stage_key==key
        &&record.actor==owned.actor&&record.manager==owned.manager&&record.system==owned.system
        &&std::string_view(record.name.data())==trial::selected_definition.verified_name;
}
__attribute__((noinline)) Address start(Address callback,Address b,Address c,Address d){
#ifdef SEQUENCE_REPEATABLE
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return original_start.load()(callback,b,c,d);
#endif
    const auto next=original_start.load(std::memory_order_acquire);TrialRecord r{};
    if(started.load(std::memory_order_acquire)||!matching(callback,r.context,true)||started.exchange(true,std::memory_order_acq_rel))return next(callback,b,c,d);
    r.context.serial=owned.serial;r.context.tick=GetTickCount64();r.context.thread=GetCurrentThreadId();
    r.context.caller=reinterpret_cast<Address>(__builtin_return_address(0));r.event="owned_stage_started";
#ifdef SEQUENCE_ROTATING_DANCE
    if(gate.action())event(action_rotation.started(selected_action_index)?"action_rotation_advanced_on_start":"action_rotation_commit_refused",selected_action_index);
    else event(dance_rotation.started(selected_dance_index)?"dance_rotation_advanced_on_start":"dance_rotation_commit_refused",selected_dance_index);
#endif
    const auto result=next(callback,b,c,d);Memory memory;lifecycle::after(memory,image_base,r.context);publish(r);return result;
}
__attribute__((noinline)) Address finish(Address stage,Address b,Address c,Address d){
#ifdef SEQUENCE_REPEATABLE
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return original_exit.load()(stage,b,c,d);
#endif
    const auto next=original_exit.load(std::memory_order_acquire);TrialRecord r{};
    if(exit_seen.load(std::memory_order_acquire)||stage<0x10000||stage>0x800000000000ULL-0x290
        ||!matching(stage+0x290,r.context,false)||exit_seen.exchange(true,std::memory_order_acq_rel))return next(stage,b,c,d);
    r.context.serial=owned.serial;r.context.tick=GetTickCount64();r.context.thread=GetCurrentThreadId();
    r.context.caller=reinterpret_cast<Address>(__builtin_return_address(0));r.reason=std::uint8_t(b);r.event="owned_stage_finalized";
    Memory memory;memory.read(stage+0x260,&r.reason_field,1);
    const auto result=next(stage,b,c,d);r.native_return_tick=GetTickCount64();lifecycle::after(memory,image_base,r.context);publish(r);finalized.store(true,std::memory_order_release);
#ifdef SEQUENCE_SIT_HANDOFF
    if(gate.action())return result;
    sit_finalizer_at.store(r.native_return_tick,std::memory_order_release);
    const bool proof=started.load(std::memory_order_acquire)&&menu_was_suppressed.load(std::memory_order_acquire)
        &&cleanup_completed.load(std::memory_order_acquire)&&r.reason==0&&r.context.after_read
        &&r.context.caller==image_base+0x1f6d588&&r.context.thread==owned.thread;
    if(proof)sit_finish_pending.store(true,std::memory_order_release);
    else sit_note("sit_handoff_refused_completion");
#endif
    return result;
}
#ifdef SEQUENCE_MENU_RETURN_FILTER
__attribute__((noinline)) Address cleanup(Address stage,Address b,Address c,Address d){
#ifdef SEQUENCE_REPEATABLE
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return original_cleanup.load()(stage,b,c,d);
#endif
    const auto saved_error=GetLastError();Memory memory;menu_return::Scope scope{};
    const auto key=owned_key.load(std::memory_order_acquire);menu_return::ScopeStatus status{};
    menu_return::make_scope(memory,image_base,stage,key,owned,scope,&status);
    Address observed_key{};
    // A matching key alone is only permission to log a bounded diagnostic.
    // It never grants permission to filter a UI event.
    if(key&&memory.read(stage+0x30,&observed_key,8)&&observed_key==key&&!cleanup_recorded.exchange(true)){
        TrialRecord record{};record.context.stage=stage;record.context.stage_key=key;record.context.serial=owned.serial;
        record.context.tick=GetTickCount64();record.context.thread=GetCurrentThreadId();record.context.caller=reinterpret_cast<Address>(__builtin_return_address(0));
        record.menu_scope_status=static_cast<std::uint32_t>(status);memory.read(stage+0x15,&record.menu_lifetime_flag,1);memory.read(stage+0x442,&record.menu_reopen_flag,1);
        record.event="owned_key_cleanup_scope_checked";publish(record);
    }
    menu_return::ScopeGuard guard(cleanup_scope,scope);
    SetLastError(saved_error);
    const auto result=original_cleanup.load(std::memory_order_acquire)(stage,b,c,d);
    const auto result_error=GetLastError();
    if(scope.event){TrialRecord record{};record.context=scope.stage;record.context.tick=GetTickCount64();record.context.thread=GetCurrentThreadId();record.context.caller=reinterpret_cast<Address>(__builtin_return_address(0));record.event="owned_stage_cleanup_returned";publish(record);cleanup_completed.store(true,std::memory_order_release);}
    SetLastError(result_error);return result;
}
__attribute__((noinline)) Address ui_event(Address recipient,Address b,Address c,Address d){
#ifdef SEQUENCE_REPEATABLE
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return original_ui_event.load()(recipient,b,c,d);
#endif
    const auto saved_error=GetLastError();const auto caller=reinterpret_cast<Address>(__builtin_return_address(0));
    Memory memory;
    if(menu_return::suppress(memory,image_base,cleanup_scope,owned_key.load(std::memory_order_acquire),owned,caller,recipient,std::uint8_t(b))){
        TrialRecord record{};record.context=cleanup_scope.stage;record.context.tick=GetTickCount64();record.context.thread=GetCurrentThreadId();record.context.caller=caller;record.event="owned_stage_menu_return_suppressed";publish(record);
        menu_was_suppressed.store(true,std::memory_order_release);
        SetLastError(saved_error);return 0;
    }
    if(owned_key.load(std::memory_order_acquire)&&caller==image_base+0x8f688ef&&std::uint8_t(b)==1&&!forwarded_menu_recorded.exchange(true)){
        TrialRecord record{};record.context.serial=owned.serial;record.context.tick=GetTickCount64();record.context.thread=GetCurrentThreadId();record.context.caller=caller;
        // Unknown recipient/ownership: deliberately leave stage/key/name empty.
        record.event="menu_return_event_forwarded_unmatched";publish(record);
    }
    SetLastError(saved_error);return original_ui_event.load(std::memory_order_acquire)(recipient,b,c,d);
}
bool menu_code(){return code(0x8f68700,"48895c241048896c2418488974242057415641574883ec304889ce0fb6a96002")
    &&code(0x8845650,"48895c241848896c24208854241056574154415641574883ec30440fb6f24889")
    &&code(0x3a0cf0,"e95b494a082de9e6a812fd0f8991cf2e002baa0f82a6c12e00e9203404009e35")
    &&code(0x8f688d6,"488b050309e0fd488b4828b201488b89d8080000e8018443f7488b5c2458488b");}
#endif
DWORD WINAPI worker(void* module){
    wchar_t path[32768]{},exe[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),path,32768)||!GetModuleFileNameW(nullptr,exe,32768))return 1;
    std::wstring folder(path);folder.resize(folder.find_last_of(L"\\/")+1);
#ifdef SEQUENCE_RELEASE
    // DMM decides the installation directory; only read our namespaced INI.
#elif defined(SEQUENCE_EQUIPMENT_V10)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v10\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V9)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v9\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V8)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v8\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V7)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v7\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V6)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v6\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V5)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v5\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V4)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v4\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V3)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v3\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT_V2)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment-v2\\")return 2;
#elif defined(SEQUENCE_EQUIPMENT)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-equipment\\")return 2;
#elif defined(SEQUENCE_WEATHER_NATIVE)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-weather-native\\")return 2;
#elif defined(SEQUENCE_WEATHER)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-weather\\")return 2;
#elif defined(SEQUENCE_WORLD_TIME)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-world-time\\")return 2;
#elif defined(SEQUENCE_DAY_TARGET)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-day-target\\")return 2;
#elif defined(SEQUENCE_RANDOM_DANCE)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-features\\")return 2;
#elif defined(SEQUENCE_REPEATABLE)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-repeatable\\")return 2;
#elif defined(SEQUENCE_NATIVE_STATE)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-native-state\\")return 2;
#elif defined(SEQUENCE_SIT_TO_SEATED)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-to-seated\\")return 2;
#elif defined(SEQUENCE_ENTRY_READY)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-sit-feedback-v2\\")return 2;
#elif defined(SEQUENCE_SIT_FEEDBACK)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-sit-feedback\\")return 2;
#elif defined(SEQUENCE_IMMEDIATE_SIT)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-immediate-sit\\")return 2;
#elif defined(SEQUENCE_SIT_HANDOFF)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-sit-trial\\")return 2;
#elif defined(SEQUENCE_MENU_RETURN_V2)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-menu-trial-v2\\")return 2;
#elif defined(SEQUENCE_MENU_RETURN_FILTER)
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-menu-trial\\")return 2;
#else
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\sequence-full-trial\\")return 2;
#endif
#ifdef SEQUENCE_RELEASE
    const auto config=folder+L"MingXiang.ini";
    log_file=meditation::release::open_log();
    event("release_1_7_7_firearm_compat_loaded_no_hook_yet");
    auto option=[&](const wchar_t* key){return meditation::release::option(config,key);};
    if(!option(L"Enabled")){event("disabled");return 4;}
    wchar_t enter[64]{},accelerate[64]{};
    const auto enter_length=GetPrivateProfileStringW(L"Keys",L"EnterMeditation",L"0x7a",enter,64,config.c_str());
    const auto accelerate_length=GetPrivateProfileStringW(L"Keys",L"Accelerate",L"0x20",accelerate,64,config.c_str());
    const auto bindings=meditation::controls::bindings(enter_length<63?enter:L"invalid",accelerate_length<63?accelerate:L"invalid");
    meditation::controls::enter_key=bindings.enter;meditation::controls::accelerate_key=bindings.accelerate;
    event(bindings.valid?"keyboard_codes_loaded":"invalid_keyboard_codes_using_defaults");
    wchar_t action[64]{};
    const auto action_length=GetPrivateProfileStringW(L"Keys",L"IdleAction",L"0x7b",action,64,config.c_str());
    const auto action_code=meditation::controls::parse_vk(action_length<63?action:L"invalid");
    if(!action_code||int(*action_code)==bindings.enter||int(*action_code)==bindings.accelerate){
        meditation::controls::enter_key=0x7a;meditation::controls::accelerate_key=0x20;action_key=0x7b;
        event("invalid_or_conflicting_action_key_all_defaults_restored");
    }else action_key=int(*action_code);
    wchar_t direct[64]{};
    const auto direct_length=GetPrivateProfileStringW(L"Keys",L"DirectSit",L"0x79",direct,64,config.c_str());
    const auto direct_code=meditation::controls::parse_vk(direct_length<63?direct:L"invalid");
    if(!direct_code||int(*direct_code)==action_key||int(*direct_code)==meditation::controls::enter_key||int(*direct_code)==meditation::controls::accelerate_key){
        meditation::controls::enter_key=0x7a;meditation::controls::accelerate_key=0x20;action_key=0x7b;direct_key=0x79;
        event("invalid_or_conflicting_direct_key_all_defaults_restored");
    }else direct_key=int(*direct_code);
    event("keyboard_direct_sit_vk",direct_key);
    event("keyboard_enter_vk",meditation::controls::enter_key);event("keyboard_accelerate_vk",meditation::controls::accelerate_key);event("keyboard_action_vk",action_key);
#else
    const auto config=folder+L"SequenceFullTrial.ini";
    log_file=CreateFileW((folder+L"SequenceFullTrial.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(log_file==INVALID_HANDLE_VALUE)return 3;event("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Trial",L"Enabled",0,config.c_str())!=1){event("disabled");return 4;}
    auto option=[&](const wchar_t* key){return GetPrivateProfileIntW(L"Trial",key,0,config.c_str())==1;};
#endif
#ifdef SEQUENCE_BACKGROUND_PLAYBACK
    sit_allow_background.store(option(L"AllowBackground"),std::memory_order_release);
    event(sit_allow_background.load()?"background_playback_enabled_foreground_input_only":"foreground_playback_required");
#endif
    image_base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)||!call_sites()
        ||!code(0x34da070,"40535741574883ec40488b99d0000000488bf9c5f829742430c5f8297c242048")
        ||!code(0x8f6fec0,"48895c2410488974241855574156488d6c24b94881eca00000004889cf31f648")
        ||!code(0x20532b0,"88542410555356574154415541564157488dac2488f0ffffb878100000e8ee2f")) {event("unsupported_host_or_code");return 5;}
#ifdef SEQUENCE_EQUIPMENT
    if(!equipment_code()){event("unsupported_equipment_code");return 5;}
    equipment_enabled=option(L"EnableEquipment");
    event(equipment_enabled?"equipment_native_contract_ready":"equipment_disabled");
#endif
#ifdef SEQUENCE_MENU_RETURN_FILTER
    if(!menu_code()){event("unsupported_menu_code");return 5;}
#endif
#ifdef SEQUENCE_SIT_HANDOFF
    if(!sit_code()){event("unsupported_sit_code");return 5;}
    sit_bind_api();
#endif
#ifdef SEQUENCE_SIT_TO_SEATED
    if(!boundary_ready()){event("unsupported_boundary_update_code");return 5;}
    if(boundary_chained_firearm)event("boundary_firearm_hook_chained");
#endif
#ifdef SEQUENCE_NATIVE_STATE
    Memory input_memory;
    if(!meditation::native_input::code(input_memory,image_base)){event("unsupported_native_input_code");return 5;}
#endif
    auto tick=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x34da070),&update,safetyhook::InlineHook::StartDisabled);
#ifdef SEQUENCE_FREE_CAMERA
    if(!code(0x11b4000,"4c8944241855535641564157488d6c24c94881eca000000080b9e4010000004d")){event("unsupported_camera_input_code");return 5;}
    auto camera=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x11b4000),&camera_input,safetyhook::InlineHook::StartDisabled);
    if(!camera){event("camera_hook_create_failed");return 6;}
#endif
    auto begin=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x8f6fec0),&start,safetyhook::InlineHook::StartDisabled);
    auto end=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x20532b0),&finish,safetyhook::InlineHook::StartDisabled);
    if(!tick||!begin||!end){event("hook_create_failed");return 6;}
#ifdef SEQUENCE_MENU_RETURN_FILTER
    auto clean=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x8f68700),&cleanup,safetyhook::InlineHook::StartDisabled);
    auto ui=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x8845650),&ui_event,safetyhook::InlineHook::StartDisabled);
    if(!clean||!ui){event("menu_hook_create_failed");return 6;}
#endif
#ifdef SEQUENCE_SIT_HANDOFF
    auto body=safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x2d99d10),&sit_replacement,safetyhook::InlineHook::StartDisabled);
    if(!body){event("body_hook_create_failed");return 6;}
#endif
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){event("pin_failed");return 7;}
#ifdef SEQUENCE_SPEED
    if(!speed_install()){event("speed_import_contract_unavailable");return 7;}
#ifdef SEQUENCE_INPUT_CHAIN
    event(input_chain_modules[0]||input_chain_modules[1]||input_chain_modules[2]?"existing_input_callbacks_chained":"native_input_callbacks_used");
#endif
    speed_enabled.store(option(L"EnableSpeed"),std::memory_order_release);
#endif
#ifdef SEQUENCE_WEATHER
    if(!code(0x3dc90df,"49897f60488bcf498b4630488981a8020000498b87f00000004c8b30ba100000")||!code(0x3b3e20a,"488d0507251e02488907498b4620488987b002000041bdfd01000065488b0425")||!weather_install()){event("weather_hook_contract_or_install_failed");return 7;}
    weather_enabled.store(option(L"EnableWeather"),std::memory_order_release);
    event(weather_enabled.load()?"weather_native_timers_ready":"weather_observation_only");
#endif
#ifdef SEQUENCE_NPC_SPEED
    if(!npc_install()){event("npc_speed_contract_or_install_failed");return 7;}
    npc_enabled.store(option(L"EnableNPCSpeed"),std::memory_order_release);
    event(npc_enabled.load()?"npc_native_scale_ready":"npc_speed_disabled");
#endif
#ifdef SEQUENCE_ENVIRONMENT_SPEED
    if(!environment_speed_install()){event("environment_speed_contract_or_install_failed");return 7;}
    environment_speed_enabled.store(option(L"EnableEnvironmentSpeed"),std::memory_order_release);
    event(environment_speed_enabled.load()?"environment_native_clock_ready":"environment_speed_disabled");
#endif
    if(!leaf_filter_install()){event("leaf_filter_contract_or_install_failed");return 7;}
    if(!code(0x28fb8c5,"488b4168488b88a00100004881c1f0040000e8643a2c0090c744242001000000")||campfire_native::initialize()!=0){event("campfire_initialization_failed");return 12;}
    tick_hook=new safetyhook::InlineHook(std::move(*tick));start_hook=new safetyhook::InlineHook(std::move(*begin));exit_hook=new safetyhook::InlineHook(std::move(*end));
    original_tick.store(tick_hook->original<lifecycle::Tick>(),std::memory_order_release);
    original_start.store(start_hook->original<lifecycle::End>(),std::memory_order_release);
    original_exit.store(exit_hook->original<lifecycle::End>(),std::memory_order_release);
#ifdef SEQUENCE_MENU_RETURN_FILTER
    cleanup_hook=new safetyhook::InlineHook(std::move(*clean));ui_event_hook=new safetyhook::InlineHook(std::move(*ui));
    original_cleanup.store(cleanup_hook->original<lifecycle::End>(),std::memory_order_release);original_ui_event.store(ui_event_hook->original<lifecycle::End>(),std::memory_order_release);
    if(!cleanup_hook->enable()||!ui_event_hook->enable()){event("enable_failed_no_commands_accepted");return 8;}
#endif
    if(!tick_hook->enable()||!start_hook->enable()||!exit_hook->enable()){event("enable_failed_no_commands_accepted");return 8;}
#ifdef SEQUENCE_SIT_HANDOFF
    sit_hook=new safetyhook::InlineHook(std::move(*body));sit_original.store(sit_hook->original<SitSubmit>(),std::memory_order_release);
    if(!sit_hook->enable()){event("enable_failed_no_commands_accepted");return 8;}
#endif
#ifdef SEQUENCE_RELEASE
    const unsigned seen=0; // Production has no external research command channel.
#else
    auto seen=GetPrivateProfileIntW(L"Trial",L"RequestSerial",0,config.c_str());
#endif
#ifdef SEQUENCE_SIT_TO_SEATED
    if(!boundary_install()){event("boundary_vtable_install_failed");return 8;}
    event("boundary_vtable_dispatch_ready");
#endif
    event("ready_passthrough");bool timeout_reported=false;auto prior_state=gate.state();
#ifdef SEQUENCE_FREE_CAMERA
    camera_hook=new safetyhook::InlineHook(std::move(*camera));camera_original.store(camera_hook->original<CameraInput>(),std::memory_order_release);
    if(!camera_hook->enable()){event("camera_hook_enable_failed");return 8;}
    event("camera_scoped_input_ready");
#endif
#ifdef SEQUENCE_REPEATABLE
    bool f7_was_down=true,f12_was_down=true,f10_was_down=true;std::uint64_t generation=0;
    event("repeatable_configured_key_ready");
#endif
#ifdef SEQUENCE_RELEASE
    meditation::release::initialization_result.store(0);
#endif
    for(;;){Sleep(50);flush();gate.expire(GetTickCount64());
#ifdef SEQUENCE_WEATHER
        weather_poll();
#endif
#ifdef SEQUENCE_NPC_SPEED
        npc_poll();
        leaf_filter_poll();
#endif
#ifdef SEQUENCE_ENVIRONMENT_SPEED
        environment_speed_poll();
#endif
#ifdef SEQUENCE_REPEATABLE
        if(gate.finish_unclaimed())event("cycle_ready_after_unused_command",generation);
        const bool f7_down=!sit_foreground()||(GetAsyncKeyState(meditation::controls::enter_key)&0x8000)!=0;
        const bool press=sit_foreground()&&f7_down&&!f7_was_down;f7_was_down=f7_down;
        const bool f12_down=!sit_foreground()||(GetAsyncKeyState(action_key)&0x8000)!=0;
        const bool action_press=sit_foreground()&&f12_down&&!f12_was_down;f12_was_down=f12_down;
        // Simultaneous edges give F11 priority; the other edge is consumed, never queued.
        if(press){++generation;event(gate.request(meditation::Entry::meditation,generation,GetTickCount64())?"armed_one_native_attempt":"cycle_busy_ignored_entry_key",generation);}
        if(action_press){++generation;event(gate.request(meditation::Entry::action,generation,GetTickCount64())?"action_armed_shared_entry":"cycle_busy_ignored_action_key",generation);}
        const bool f10_down=!sit_foreground()||(GetAsyncKeyState(direct_key)&0x8000)!=0;
        const bool direct_press=sit_foreground()&&f10_down&&!f10_was_down;f10_was_down=f10_down;
        if(direct_press){++generation;event(gate.request(meditation::Entry::direct_sit,generation,GetTickCount64())?"direct_sit_armed":"cycle_busy_ignored_direct_sit_key",generation);}
        if(!submitted_at.load())timeout_reported=false;
#endif
#ifdef SEQUENCE_SIT_HANDOFF
        sit_poll();
#endif
        if(gate.state()!=prior_state){prior_state=gate.state();if(prior_state==trial::Gate::expired)event("command_expired_no_call",seen);}
        const auto at=submitted_at.load(std::memory_order_acquire);
        if(at&&!timeout_reported&&GetTickCount64()-at>30000){timeout_reported=true;if(!finalized.load(std::memory_order_acquire))event("no_finalizer_within_30s_no_automatic_retry_or_cancel",seen);}
#ifndef SEQUENCE_RELEASE
        auto newer=GetPrivateProfileIntW(L"Trial",L"RequestSerial",seen,config.c_str());if(newer==seen)continue;seen=newer;
        if(!seen||GetPrivateProfileIntW(L"Trial",L"Execute",0,config.c_str())!=1){gate.cancel();event("pending_cancel_requested",seen);
#ifdef SEQUENCE_SIT_HANDOFF
            sit_stop.store(true,std::memory_order_release);sit_handoff.cancel();
#endif
            continue;}
#ifdef SEQUENCE_REPEATABLE
        ++generation;event(gate.arm(generation,GetTickCount64())?"armed_one_native_attempt":"cycle_busy_rejected",generation);
#else
        event(gate.arm(seen,GetTickCount64())?"armed_one_native_attempt":"lifetime_limit_rejected",seen);
#endif
#endif
    }
}
} // namespace
#ifdef SEQUENCE_RELEASE
extern "C" __declspec(dllexport) DWORD CrimsonMeditationInitializationResult(){return meditation::release::initialization_result.load();}
DWORD WINAPI release_worker(void* module){
    const auto result=worker(module);meditation::release::initialization_result.store(result);return result;
}
#define worker release_worker
#endif
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto t=CreateThread(nullptr,0,worker,module,0,nullptr);if(t)CloseHandle(t);}return TRUE;
}
