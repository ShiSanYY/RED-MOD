#include "observer_host.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cwchar>
extern "C" {
__declspec(dllexport) unsigned long long TraceRows[128][12]{};
__declspec(dllexport) unsigned long long TraceSequence{};
__declspec(dllexport) unsigned long long TraceCount{};
}
namespace {
using A=std::uintptr_t;using meditation::observer_host::Memory;
A base{};std::atomic_flag lock=ATOMIC_FLAG_INIT;std::atomic<unsigned> state{};
std::atomic<unsigned long long> expiry{},calls{};
safetyhook::MidHook* hook{};
template<class T> bool read(Memory& m,A p,T& v){return m.read(p,&v,sizeof(v));}
void capture(safetyhook::Context& c){
 if(GetTickCount64()>=expiry)return;
 ++calls;Memory m;std::int32_t type{};
 if(!read(m,c.rax,type)||(type!=0&&type!=22&&type!=23))return;
 unsigned long long row[12]{};row[0]=c.rax;row[1]=c.rsi;row[2]=type;
 if(!read(m,c.rax+8,row[3])||!read(m,c.rax+0x18,row[4])||!read(m,c.rsi,row[5]))return;
 read(m,row[5]+8,row[6]);read(m,row[6],row[7]);
 std::uint32_t id{};read(m,row[6]+0x60,id);row[8]=id;row[9]=GetCurrentThreadId();row[10]=1;row[11]=GetTickCount64();
 if(lock.test_and_set())return;
 ++TraceSequence;
 unsigned i=0;for(;i<TraceCount;++i)if(TraceRows[i][0]==row[0]&&TraceRows[i][1]==row[1])break;
 if(i<128){if(i==TraceCount)++TraceCount;else row[10]+=TraceRows[i][10];std::memcpy(TraceRows[i],row,sizeof(row));}
 ++TraceSequence;lock.clear();
}
}
extern "C" __declspec(dllexport) DWORD WINAPI StartResourceTrial(void*){
 unsigned expected=0;if(!state.compare_exchange_strong(expected,1)){if(state==2)expiry=GetTickCount64()+180000;return state;}
 wchar_t path[32768]{};if(!GetModuleFileNameW(nullptr,path,32768))return state=3;
 auto leaf=std::wcsrchr(path,L'\\');leaf=leaf?leaf+1:path;
 if(_wcsicmp(leaf,L"CrimsonDesert.exe")||!meditation::observer_host::supported_file(path))return state=3;
 base=reinterpret_cast<A>(GetModuleHandleW(nullptr));
 const unsigned char expected_bytes[]={0x48,0x8b,0x74,0x24,0x40,0x48,0x83,0xc4,0x20,0x5f,0xc3};
 Memory m;unsigned char raw[11]{};if(!m.read(base+0x17181bb,raw,sizeof(raw))||std::memcmp(raw,expected_bytes,11))return state=5;
 auto result=safetyhook::MidHook::create(reinterpret_cast<void*>(base+0x17181bb),capture);if(!result)return state=6;
 hook=new safetyhook::MidHook(std::move(*result));expiry=GetTickCount64()+180000;return state=2;
}
extern "C" __declspec(dllexport) DWORD WINAPI StopResourceTrial(void*){expiry=0;return 0;}
extern "C" __declspec(dllexport) DWORD WINAPI ResourceTrialState(void*){return state;}
extern "C" __declspec(dllexport) DWORD WINAPI ResourceTrialChanges(void*){return static_cast<DWORD>(calls.load());}
BOOL WINAPI DllMain(HINSTANCE,DWORD,LPVOID){return TRUE;}
