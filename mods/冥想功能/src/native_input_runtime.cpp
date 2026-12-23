#include "observer_host.hpp"
#include "sequence_trial_context.hpp"
#include "sequence_trial_gate.hpp"
#include "native_input_entry.hpp"
#include "native_input_code.hpp"
#include "native_clip_clock.hpp"
#include "native_clip_resolver.hpp"
#include "safetyhook.hpp"
#include <cstdio>
#include <string>
namespace {
using Address=std::uintptr_t;
using meditation::observer_host::Memory;
namespace trial=meditation::sequence_trial;
namespace input=meditation::native_input;
namespace native=meditation::native;
using Tick=meditation::sequence_lifecycle::Tick;
Address base{};
trial::Gate gate;
std::atomic<Tick> original{};
std::atomic_flag busy=ATOMIC_FLAG_INIT;
safetyhook::InlineHook* hook{};
HANDLE logfile=INVALID_HANDLE_VALUE;
struct Record {const char* event{};Address actor{},component{};std::uint64_t serial{},tick{};std::uint32_t thread{},after_key{};bool after_read{};};
meditation::sequence_observer::Records<8,Record> records;
void emit(const char* line){DWORD done{};WriteFile(logfile,line,DWORD(std::strlen(line)),&done,nullptr);}
void event(const char* name){char line[256];std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"pid\":%lu,\"tick\":%llu}\n",name,GetCurrentProcessId(),GetTickCount64());emit(line);}
void publish(const Record& r){auto i=records.reserve();if(i!=decltype(records)::unavailable){records.writable(i)=r;records.publish(i);}}
void flush(){for(unsigned i=0;i<8;++i)if(auto r=records.ready(i)){char line[640];std::snprintf(line,sizeof(line),"{\"event\":\"%s\",\"pid\":%lu,\"actor\":\"0x%llx\",\"component\":\"0x%llx\",\"serial\":%llu,\"tick\":%llu,\"thread\":%u,\"after_key\":%u,\"after_read\":%s}\n",r->event,GetCurrentProcessId(),static_cast<unsigned long long>(r->actor),static_cast<unsigned long long>(r->component),r->serial,r->tick,r->thread,r->after_key,r->after_read?"true":"false");emit(line);records.consumed(i);}}
bool direction(){DWORD pid{};GetWindowThreadProcessId(GetForegroundWindow(),&pid);if(pid!=GetCurrentProcessId())return false;for(int key:std::array<int,8>{'W','A','S','D',VK_UP,VK_DOWN,VK_LEFT,VK_RIGHT})if(GetAsyncKeyState(key)&0x8000)return true;return false;}
bool idle(Address actor){
    Memory m;Address table{},controller{},member{},owner{},state{},ref{},sub{},player{},v{};
    auto p=[&](Address at,Address& value){return m.read(at,&value,8)&&value>=0x10000&&value<0x800000000000ULL;};
    if(!p(actor+0x68,table)||!p(table+0x40,controller)||!p(controller+0x130,member)||!p(member,owner)
        ||!p(owner+8,state)||!p(state+0x50,ref)||!p(ref+8,sub)||sub<0x10028||!p(sub-0x28+0x200,player))return false;
    std::uint8_t inactive{};if(!m.read(sub+0x15,&inactive,1)||inactive)return false;
    constexpr std::string_view names[]={
        "character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_std_idle_00.paa",
        "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_stt_00.paa",
        "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_00.paa",
        "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_01.paa"};
    for(int channel=0;channel<2;++channel){Memory clock_memory;native::ClipClockSample sample{};
        if(!native::read_clip_clock(clock_memory,base,sub-0x28,player,channel,sample))return false;
        bool known=false;for(auto name:names)known|=sample.key==native::name_hash(name);if(!known)return false;
    }
    return p(actor+0x68,v)&&v==table&&p(table+0x40,v)&&v==controller&&p(ref+8,v)&&v==sub;
}
struct Guard{~Guard(){busy.clear(std::memory_order_release);}};
__attribute__((noinline)) void update(Address system,float a,float b){
    original.load(std::memory_order_acquire)(system,a,b);
    if(reinterpret_cast<Address>(__builtin_return_address(0))!=base+0xa5546c||!std::isfinite(a)||!std::isfinite(b)||a<=0||b<=0||busy.test_and_set(std::memory_order_acquire))return;
    Guard guard;if(gate.state()!=trial::Gate::pending||direction())return;
    const auto token=gate.take(GetTickCount64());if(!token)return;
    Record r{};r.serial=token;r.tick=GetTickCount64();r.thread=GetCurrentThreadId();
    Memory m;trial::Context current{};input::Context c{};
    if(!trial::current(m,base,system,current)){r.event="refused_current_context";publish(r);return;}
    r.actor=current.objects.actor;
    Memory code_memory,context_memory;
    if(!input::code(code_memory,base)||!input::inspect(context_memory,base,r.actor,c)||!idle(r.actor)||direction()){
        r.event="refused_input_or_idle_contract";publish(r);return;}
    // Re-read the root association immediately before the single original call.
    Memory again;trial::Context fresh{};
    if(!trial::current(again,base,system,fresh)||fresh.objects.actor!=r.actor||fresh.fields.actor!=current.fields.actor){r.event="refused_changed_actor";publish(r);return;}
    r.component=c.component;
    input::submit(reinterpret_cast<input::Entry>(base+0x1eafe40),c);
    Memory after;r.after_read=after.read(c.component+0x148,&r.after_key,4);
    r.event="native_input_returned";r.tick=GetTickCount64();publish(r);
}
DWORD WINAPI worker(void* module){
    wchar_t path[32768]{},exe[32768]{};
    if(!GetModuleFileNameW(static_cast<HMODULE>(module),path,32768)||!GetModuleFileNameW(nullptr,exe,32768))return 1;
    std::wstring folder(path);folder.resize(folder.find_last_of(L"\\/")+1);
    if(folder!=L"E:\\RED MOD\\mods\\冥想功能\\build\\native-input-trial\\")return 2;
    const auto ini=folder+L"NativeInputTrial.ini";
    logfile=CreateFileW((folder+L"NativeInputTrial.jsonl").c_str(),FILE_APPEND_DATA,FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(logfile==INVALID_HANDLE_VALUE)return 3;event("loaded_no_hook_yet");
    if(GetPrivateProfileIntW(L"Trial",L"Enabled",0,ini.c_str())!=1){event("disabled");return 4;}
    base=reinterpret_cast<Address>(GetModuleHandleW(nullptr));std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    constexpr unsigned char tick_bytes[]={0x40,0x53,0x57,0x41,0x57,0x48,0x83,0xec,0x40,0x48,0x8b,0x99,0xd0,0,0,0,0x48,0x8b,0xf9,0xc5,0xf8,0x29,0x74,0x24,0x30,0xc5,0xf8,0x29,0x7c,0x24,0x20,0x48};
    unsigned char actual[32]{};Memory m;
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)||!input::code(m,base)
        ||!m.read(base+0x33fa6b0,actual,32)||std::memcmp(actual,tick_bytes,32)){event("unsupported_host_or_code");return 5;}
    auto result=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x33fa6b0),&update,safetyhook::InlineHook::StartDisabled);
    if(!result){event("hook_create_failed");return 6;}
    HMODULE pin{};if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){event("pin_failed");return 7;}
    hook=new safetyhook::InlineHook(std::move(*result));original.store(hook->original<Tick>(),std::memory_order_release);
    if(!hook->enable()){event("enable_failed");return 8;}
    auto serial=GetPrivateProfileIntW(L"Trial",L"RequestSerial",0,ini.c_str());event("ready_passthrough");auto previous=gate.state();
    for(;;){Sleep(50);flush();gate.expire(GetTickCount64());if(previous!=gate.state()){previous=gate.state();if(previous==trial::Gate::expired)event("expired_no_call");}
        auto newer=GetPrivateProfileIntW(L"Trial",L"RequestSerial",serial,ini.c_str());if(newer==serial)continue;serial=newer;
        if(!serial||GetPrivateProfileIntW(L"Trial",L"Execute",0,ini.c_str())!=1){gate.cancel();event("pending_cancelled");continue;}
        event(gate.arm(serial,GetTickCount64())?"armed_one_native_attempt":"lifetime_limit_rejected");
    }
}
}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){if(reason==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(module);auto thread=CreateThread(nullptr,0,worker,module,0,nullptr);if(thread)CloseHandle(thread);}return TRUE;}
