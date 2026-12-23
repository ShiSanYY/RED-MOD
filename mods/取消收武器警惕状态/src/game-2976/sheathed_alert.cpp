#include "observer_host.hpp"
#include "native_bridge.hpp"
#include "motion_evidence.hpp"
#include "third_party_notices.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cstdio>
#include <string>
extern "C" {void* alert_original_entry{};}
namespace {
using A=std::uintptr_t;
using meditation::observer_host::Memory;
A base{};
std::atomic<unsigned> mode{};
std::atomic<std::uint64_t> expiry{},enters{},blocked{},rejected{},unavailable{},matched_package[4]{},changed_package[4]{};
safetyhook::InlineHook* hook{};
template<class T> bool read(Memory& m,A p,T& v){return m.read(p,&v,sizeof(v));}
bool ptr(Memory& m,A p,A& v){return read(m,p,v)&&v>=0x10000;}
bool named(Memory& m,A package,const char* expected){
    A wrapper{},chars{};char name[128]{};
    return ptr(m,package+0x18,wrapper)&&ptr(m,wrapper,chars)&&m.read(chars,name,sizeof(name))
        &&std::memchr(name,0,sizeof(name))&&std::strcmp(name,expected)==0;
}
bool published(Memory& m,A expected_holder,unsigned channel,A& package){
    A world{},manager{},user{},actor{},table{},controller{},control{},holder{},slot{},owner{},vt{},upper{},state{};
    if(channel>1)return false;
    return ptr(m,base+0x6d69190,world)&&ptr(m,world+0x30,manager)&&ptr(m,manager+0x58,user)
        &&ptr(m,user+0xd8,actor)&&ptr(m,actor+0x68,table)&&ptr(m,table+0x40,controller)
        &&ptr(m,controller+0xe8,control)&&ptr(m,control+0x88,holder)&&holder==expected_holder
        &&ptr(m,holder,vt)&&vt==base+0x55b5460&&ptr(m,holder+8,owner)&&owner==actor
        &&ptr(m,holder+0x88,slot)&&ptr(m,slot,upper)&&named(m,upper,alert::packages[0].name)
        &&ptr(m,holder+0x88+channel*8,slot)&&ptr(m,slot,package)&&named(m,package,alert::packages[channel].name)
        &&ptr(m,slot+0x18,state)&&ptr(m,state+0x10,owner)&&owner==package;
}
bool linked(Memory& m,A parent,A candidate){
    A children{};unsigned char count{};
    if(!read(m,parent+0x2a3,count)||!count||!ptr(m,parent+0x218,children))return false;
    for(unsigned i=0;i<count;++i){A item{};if(!ptr(m,children+i*8,item))return false;if(item==candidate)return true;}
    return false;
}
bool guards(Memory& m,A package,const alert::Package& spec,const alert::Expression& expr){
    A words{},indices{};unsigned size{},count{};
    if(!ptr(m,package+0x110,words)||!ptr(m,package+0x128,indices)
       ||!read(m,package+0x118,size)||size!=spec.word_bytes||!read(m,package+0x120,count)||count!=spec.index_count)return false;
    for(unsigned i=0;i<expr.guard_count;++i){const auto& g=expr.guards[i];
        std::uint16_t index{};unsigned char bytes[32]{};
        if(!read(m,indices+g.index*2,index)||unsigned(index)*4!=g.offset||g.size>32
           ||!m.read(words+g.offset,bytes,g.size)||std::memcmp(bytes,g.bytes,g.size))return false;
    }
    return true;
}
const alert::Expression* matching(A span_address,A cursor_address,A metadata,A holder) noexcept {
    Memory m;struct Span{unsigned start,count;A data,strings;} span{};
    unsigned cursor{};A parent{};unsigned char channel{};
    if(!read(m,span_address,span)||span.data<0x10110||!read(m,cursor_address,cursor)||cursor>=span.count)return nullptr;
    const alert::Expression* expression{};
    for(const auto& item:alert::expressions)if(span.start==item.start&&span.count==item.count&&cursor==item.leaf_index-item.start){expression=&item;break;}
    if(!expression)return nullptr;
    const auto& spec=alert::packages[expression->package];const A source=span.data-0x110;
    if(!read(m,metadata,channel)||channel!=spec.channel||!published(m,holder,channel,parent)
       ||!named(m,source,spec.name)||span.strings!=source+0x20
       ||(spec.imported?!linked(m,parent,source):parent!=source)||!guards(m,source,spec,*expression)){++rejected;return nullptr;}
    return expression;
}
A adjust_result(A result,const alert::Expression* expression) noexcept {
    if(!expression)return result;
    ++enters;++matched_package[expression->package];
    const auto value=unsigned(result&255);
    if(value>1){++unavailable;return result;}
    if(mode.load()==2&&value==0){++blocked;++changed_package[expression->package];return (result&~A(255))|1;}
    return result;
}
void before(alert::BridgeFrame* f) noexcept {
    if(!mode.load()||GetTickCount64()>=expiry.load()||unsigned(f->rdi)!=0xef)return;
    Memory m;A metadata{};if(!read(m,A(&f->return_address)+0xa0,metadata))return;
    f->rax=adjust_result(f->rax,matching(f->rsi,f->rbx,metadata,f->r13));
}
using Evaluate=A(*)(A,A,A,A,A,A,A);
Evaluate original_evaluate{};
A on_evaluate(A span,A holder,A metadata,A flags,A cursor,A sixth,A output) noexcept {
    const auto error=GetLastError();
    const auto* expression=mode.load()&&GetTickCount64()<expiry.load()?matching(span,cursor,metadata,holder):nullptr;
    SetLastError(error);
    // All native bookkeeping and cache population retain the original result.
    // The scoped return override also covers native cache-hit early returns.
    const A result=original_evaluate(span,holder,metadata,flags,cursor,sixth,output);
    return adjust_result(result,expression);
}

// Portable release lifecycle; the accepted v5 callback above is unchanged.
std::atomic<unsigned> release_status{};
void enable_permanent(){
    expiry.store(UINT64_MAX,std::memory_order_release);
    mode.store(2,std::memory_order_release);
}
DWORD WINAPI worker(void*){
    release_status.store(1);
    wchar_t exe[32768]{};
    if(!GetModuleFileNameW(nullptr,exe,32768)){release_status.store(2);return 1;}
    base=A(GetModuleHandleW(nullptr));
    std::wstring filename(exe);filename=filename.substr(filename.find_last_of(L"\\/")+1);
    Memory m;unsigned char code[32]{};
    if(filename!=L"CrimsonDesert.exe"||!meditation::observer_host::supported_file(exe)
       ||!m.read(base+0x242d370,code,32)||std::memcmp(code,alert::entry_code,sizeof(alert::entry_code))){
        release_status.store(2);return 2;
    }
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(base+0x242d370),reinterpret_cast<void*>(&on_evaluate),safetyhook::InlineHook::StartDisabled);
    if(!made||made->original_bytes().size()>13){release_status.store(4);return 3;}
    HMODULE pin{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&worker),&pin)){
        release_status.store(4);return 4;
    }
    hook=new safetyhook::InlineHook(std::move(*made));original_evaluate=hook->original<Evaluate>();
    if(!hook->enable()){release_status.store(4);return 5;}
    enable_permanent();release_status.store(3);
    return 0;
}
}
// 0 = not started; 1 = checking; 2 = unsupported host/code; 3 = active; 4 = initialization failed.
extern "C" __declspec(dllexport) unsigned SheathedAlertStatus(){return release_status.load();}
extern "C" void alert_before_step(alert::BridgeFrame* f) noexcept {before(f);}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        DisableThreadLibraryCalls(module);
        auto t=CreateThread(nullptr,0,worker,module,0,nullptr);
        if(t)CloseHandle(t);else release_status.store(4);
    }
    return TRUE;
}
