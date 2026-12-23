#include "process_patch_guard.hpp"
// Game-import-only clock adapter. Other DLLs (including frame generation) keep
// their own real QPC imports. No system-wide detour or game-file modification.
#include "meditation_controls.hpp"
std::atomic<ULONGLONG> speed_heartbeat{};
std::atomic<bool> speed_enabled{};
#ifndef SEQUENCE_WORLD_TIME
SRWLOCK speed_lock=SRWLOCK_INIT;
#ifdef SEQUENCE_DAY_TARGET
meditation::day_clock::TargetClock speed_clock;
#else
meditation::ScaledClock speed_clock;
#endif
#endif
decltype(&QueryPerformanceCounter) real_counter=&QueryPerformanceCounter;
decltype(&GetRawInputData) real_raw=&GetRawInputData;
decltype(&GetAsyncKeyState) real_key=&GetAsyncKeyState;
decltype(&PeekMessageW) real_peek=&PeekMessageW;
#ifdef SEQUENCE_INPUT_CHAIN
#include "sequence_input_chain.hpp"
#endif
bool seated_controls_active(){
#ifdef SPEED_FIXTURE
    return fixture_seated;
#else
    const auto now=GetTickCount64(),beat=speed_heartbeat.load(std::memory_order_acquire);
    return beat&&now>=beat&&now-beat<=100&&sit_foreground()&&!sit_direction();
#endif
}
bool speed_seated(){return speed_enabled.load(std::memory_order_acquire)&&seated_controls_active();}
#ifndef SEQUENCE_WORLD_TIME
BOOL WINAPI speed_counter(LARGE_INTEGER* result){
    if(!result)return real_counter(result);
    const auto entry_error=GetLastError();
    AcquireSRWLockExclusive(&speed_lock);
    SetLastError(entry_error);
    LARGE_INTEGER raw{};const auto ok=real_counter(&raw);
    const auto error=GetLastError();
    if(ok){
        const bool held=speed_seated()&&(real_key(meditation::controls::accelerate_key)&0x8000);
#ifdef SEQUENCE_DAY_TARGET
        result->QuadPart=speed_clock.sample(raw.QuadPart,held);
#else
        result->QuadPart=speed_clock.sample(raw.QuadPart,held?5:1);
#endif
    }
    ReleaseSRWLockExclusive(&speed_lock);SetLastError(error);return ok;
}
#endif
bool suppress_game_key(int key){
    return key==meditation::controls::accelerate_key&&speed_seated();
}
SHORT WINAPI speed_key(int key){const auto result=real_key(key);const auto error=GetLastError();
    const bool suppress=suppress_game_key(key);SetLastError(error);return suppress?0:result;}
UINT WINAPI speed_raw(HRAWINPUT input,UINT command,LPVOID data,PUINT size,UINT header){
    const auto result=real_raw(input,command,data,size,header);
    const auto error=GetLastError();
    if(result!=UINT(-1)&&command==RID_INPUT&&data&&header==sizeof(RAWINPUTHEADER)
        &&result>=offsetof(RAWINPUT,data)+sizeof(RAWKEYBOARD)){
        auto* raw=static_cast<RAWINPUT*>(data);
        if(raw->header.dwType==RIM_TYPEKEYBOARD&&suppress_game_key(raw->data.keyboard.VKey)){
            raw->data.keyboard.VKey=255;raw->data.keyboard.MakeCode=0;
        }
    }
    SetLastError(error);return result;
}
BOOL WINAPI speed_peek(LPMSG message,HWND window,UINT first,UINT last,UINT remove){
    const auto result=real_peek(message,window,first,last,remove);
    const auto error=GetLastError();
    if(result&&message){
        int key=-1;
        if(message->message==WM_KEYDOWN||message->message==WM_KEYUP||message->message==WM_SYSKEYDOWN||message->message==WM_SYSKEYUP)key=int(message->wParam);
        else if(message->message==WM_CHAR||message->message==WM_SYSCHAR){
            const unsigned scan=(std::uintptr_t(message->lParam)>>16)&0xff;
            if(scan)key=int(MapVirtualKeyW(scan|((std::uintptr_t(message->lParam)&(1u<<24))?0xe000u:0u),MAPVK_VSC_TO_VK_EX));
            else if(message->wParam==VK_SPACE||message->wParam==VK_ESCAPE)key=int(message->wParam);
        }
        if(suppress_game_key(key)){message->message=WM_NULL;message->wParam=message->lParam=0;}
    }
    SetLastError(error);return result;
}
bool speed_install(){
    redmod::ProcessPatchGuard patch_guard; if(!patch_guard)return false;
    struct Import{Address rva;void* original;void* replacement;};
    Import imports[]={
#ifndef SEQUENCE_WORLD_TIME
        {0x51eb4d0,reinterpret_cast<void*>(real_counter),reinterpret_cast<void*>(&speed_counter)},
#endif
        {0x51eb6a8,reinterpret_cast<void*>(real_raw),reinterpret_cast<void*>(&speed_raw)},
        {0x51eb728,reinterpret_cast<void*>(real_key),reinterpret_cast<void*>(&speed_key)},
        {0x51eb930,reinterpret_cast<void*>(real_peek),reinterpret_cast<void*>(&speed_peek)}};
#ifdef SEQUENCE_INPUT_CHAIN
    static_assert(std::size(imports)==3,"Input compatibility applies only to native world-time builds");
    struct PendingChain {HMODULE modules[3]{};bool committed{};
        ~PendingChain(){if(!committed)for(auto module:modules)if(module)input_chain_release(module);}
    } pending;
    const auto previous_raw=real_raw;const auto previous_key=real_key;const auto previous_peek=real_peek;
    unsigned index{};
#endif
    for(auto& item:imports){Memory m;Address value{};
        if(!m.read(image_base+item.rva,&value,8))return false;
        if(value!=Address(item.original)){
#ifdef SEQUENCE_INPUT_CHAIN
            if(value==Address(item.replacement)||!input_chain_retain(value,&pending.modules[index]))return false;
            item.original=reinterpret_cast<void*>(value);
#else
            return false;
#endif
        }
#ifdef SEQUENCE_INPUT_CHAIN
        ++index;
#endif
    }
#ifdef SEQUENCE_INPUT_CHAIN
    real_raw=reinterpret_cast<decltype(real_raw)>(imports[0].original);
    real_key=reinterpret_cast<decltype(real_key)>(imports[1].original);
    real_peek=reinterpret_cast<decltype(real_peek)>(imports[2].original);
#endif
    unsigned installed{};bool complete=true;
    for(const auto& item:imports){
        auto* slot=reinterpret_cast<void* volatile*>(image_base+item.rva);DWORD old{};
        if(!VirtualProtect(const_cast<void**>(slot),8,PAGE_READWRITE,&old)){complete=false;break;}
        const bool changed=InterlockedCompareExchangePointer(slot,item.replacement,item.original)==item.original;
        DWORD ignored{};const bool protected_again=VirtualProtect(const_cast<void**>(slot),8,old,&ignored)!=0;
        if(changed)++installed;
        if(!changed||!protected_again){complete=false;break;}
    }
    if(complete&&installed==std::size(imports)){
#ifdef SEQUENCE_INPUT_CHAIN
        for(unsigned i=0;i<3;++i)input_chain_modules[i]=pending.modules[i];pending.committed=true;
#endif
        return true;
    }
    // No eligibility is published until all imports have been installed.
    while(installed){const auto& item=imports[--installed];DWORD old{},ignored{};
        auto* slot=reinterpret_cast<void* volatile*>(image_base+item.rva);
        if(VirtualProtect(const_cast<void**>(slot),8,PAGE_READWRITE,&old)){
            InterlockedCompareExchangePointer(slot,item.original,item.replacement);
            VirtualProtect(const_cast<void**>(slot),8,old,&ignored);
        }
    }
#ifdef SEQUENCE_INPUT_CHAIN
    real_raw=previous_raw;real_key=previous_key;real_peek=previous_peek;
#endif
    return false;
}
#ifndef SPEED_FIXTURE
#ifdef SEQUENCE_WORLD_TIME
meditation::day_clock::WorldAdvance world_advance;
bool world_failed{};
#ifdef SEQUENCE_WEATHER
std::atomic<float> world_weather_factor{};
std::int64_t weather_previous_raw{};
std::uint64_t weather_previous_target{};
#endif
void world_after_update(const trial::Context& context,bool valid){
    meditation::day_clock::Sample day{};Memory memory;LARGE_INTEGER raw{},frequency{};
    const bool held=!world_failed&&valid&&speed_seated()&&(real_key(meditation::controls::accelerate_key)&0x8000)
        &&meditation::day_clock::read(memory,image_base,context.objects.actor,day);
    if(!real_counter(&raw)||!QueryPerformanceFrequency(&frequency)){
#ifdef SEQUENCE_WEATHER
        world_weather_factor.store(0,std::memory_order_release);
#endif
        world_advance.cancel();return;
    }
    std::uint64_t target{};
    if(!world_advance.advance(raw.QuadPart,frequency.QuadPart,
        meditation::day_clock::visible(day.internal_ms),held,target)){
#ifdef SEQUENCE_WEATHER
        world_weather_factor.store(0,std::memory_order_release);
        weather_previous_raw=raw.QuadPart;weather_previous_target=target;
#endif
        return;
    }
    // Only the native transform component and primary field used by this actor.
    // The verified setter copies a FieldTime stamp, without changing frame time.
    std::uint8_t actor_flags[3]{};std::uint8_t code[5]{};
    const std::uint8_t expected[]={0xe9,0x3b,0xcc,0x38,0xc};
    if(!memory.read(context.objects.actor+0xc0,actor_flags,3)||(!actor_flags[0]&&!actor_flags[2])
        ||!memory.read(image_base+0x21a1cc0,code,5)||std::memcmp(code,expected,5)){
#ifdef SEQUENCE_WEATHER
        world_weather_factor.store(0,std::memory_order_release);
#endif
        world_advance.cancel();world_failed=true;event("world_time_contract_refused");return;
    }
    auto stamp=meditation::day_clock::stamp_at(target,day.rate,day.tick);
    reinterpret_cast<void(__fastcall*)(Address,const meditation::day_clock::Stamp*)>(image_base+0x21a1cc0)(day.component,&stamp);
    meditation::day_clock::Stamp observed{};
    if(!memory.read(image_base+0x6a6d218,&observed,32)||std::memcmp(&observed,&stamp,32)){
#ifdef SEQUENCE_WEATHER
        world_weather_factor.store(0,std::memory_order_release);
#endif
        world_advance.cancel();world_failed=true;event("world_time_setter_mismatch");
    }
#ifdef SEQUENCE_WEATHER
    if(!world_failed){
        const auto factor=meditation::weather::multiplier(weather_previous_target,target,
            double(raw.QuadPart-weather_previous_raw)/double(frequency.QuadPart),day.rate);
        weather_previous_raw=raw.QuadPart;weather_previous_target=target;
        world_weather_factor.store(factor,std::memory_order_release);
    }
#endif
}
#endif
void speed_after_update(Address system){
    trial::Context context{};
    bool valid=gate.state()==trial::Gate::claimed&&seated_phase==SeatedPhase::complete
        &&!sit_stop.load(std::memory_order_acquire)&&!sit_direction();
    if(valid){valid=sit_context(system,context);}
    for(int channel=0;valid&&channel<2;++channel){SitMemory m;native::ClipClockSample sample{};
        valid=native::read_clip_clock(m,image_base,sit_feedback_receiver,sit_feedback_player,channel,sample)
            &&sample.key==0x5423917c;
    }
    speed_heartbeat.store(valid?GetTickCount64():0,std::memory_order_release);
#ifdef SEQUENCE_WORLD_TIME
    world_after_update(context,valid);
#endif
#ifdef SEQUENCE_DAY_TARGET
    meditation::day_clock::Sample day{};Memory time_memory;
    const bool held=valid&&speed_seated()&&(real_key(meditation::controls::accelerate_key)&0x8000)
        &&meditation::day_clock::read(time_memory,image_base,context.objects.actor,day);
    LARGE_INTEGER raw{},frequency{};
    if(real_counter(&raw)&&QueryPerformanceFrequency(&frequency)){
        AcquireSRWLockExclusive(&speed_lock);
        speed_clock.sample(raw.QuadPart,held);
        if(held&&!speed_clock.active())speed_clock.begin(raw.QuadPart,frequency.QuadPart,day);
        ReleaseSRWLockExclusive(&speed_lock);
    }
#endif
}
#endif
