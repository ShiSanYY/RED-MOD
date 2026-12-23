#include "game/crash_trace.h"
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <cstdarg>
namespace heilong::crashtrace {
namespace {
HANDLE file=INVALID_HANDLE_VALUE;void* handler{};volatile LONG events{},writing{};
void line(const char*fmt,...){char b[1024];va_list a;va_start(a,fmt);int n=vsnprintf(b,sizeof(b),fmt,a);va_end(a);if(n<0)return;DWORD done{};WriteFile(file,b,DWORD(n<sizeof(b)?n:sizeof(b)-1),&done,nullptr);}
void address(const char*name,std::uintptr_t p){MEMORY_BASIC_INFORMATION info{};wchar_t path[1024]{};if(VirtualQuery(reinterpret_cast<void*>(p),&info,sizeof(info))==sizeof(info)&&info.Type==MEM_IMAGE&&GetModuleFileNameW(static_cast<HMODULE>(info.AllocationBase),path,1024)){char utf8[2048]{};WideCharToMultiByte(CP_UTF8,0,path,-1,utf8,sizeof(utf8),nullptr,nullptr);line("%s=0x%llx module=%s rva=0x%llx\r\n",name,(unsigned long long)p,utf8,(unsigned long long)(p-reinterpret_cast<std::uintptr_t>(info.AllocationBase)));}else line("%s=0x%llx\r\n",name,(unsigned long long)p);}
LONG CALLBACK observe(EXCEPTION_POINTERS* x){
 if(!x||!x->ExceptionRecord||!x->ContextRecord||file==INVALID_HANDLE_VALUE)return EXCEPTION_CONTINUE_SEARCH;
 const DWORD code=x->ExceptionRecord->ExceptionCode;if(code!=EXCEPTION_ACCESS_VIOLATION&&code!=EXCEPTION_ILLEGAL_INSTRUCTION&&code!=EXCEPTION_INT_DIVIDE_BY_ZERO&&code!=EXCEPTION_STACK_OVERFLOW)return EXCEPTION_CONTINUE_SEARCH;
 // First-chance observations do not establish that a handled exception was fatal.
 // Avoid additional stack use during stack overflow; keep the same search result.
 if(code==EXCEPTION_STACK_OVERFLOW)return EXCEPTION_CONTINUE_SEARCH;
 if(InterlockedCompareExchange(&writing,1,0))return EXCEPTION_CONTINUE_SEARCH;
 if(events>=8){InterlockedExchange(&writing,0);return EXCEPTION_CONTINUE_SEARCH;}
 InterlockedIncrement(&events);const auto& c=*x->ContextRecord;line("EXCEPTION event=%ld code=0x%08lx thread=%lu tick=%llu first_chance_observation=1\r\n",events,code,GetCurrentThreadId(),GetTickCount64());address("RIP",c.Rip);
 if(x->ExceptionRecord->NumberParameters>=2)line("operation=%llu address=0x%llx\r\n",x->ExceptionRecord->ExceptionInformation[0],x->ExceptionRecord->ExceptionInformation[1]);
 line("RAX=%llx RBX=%llx RCX=%llx RDX=%llx RSI=%llx RDI=%llx RBP=%llx RSP=%llx R8=%llx R9=%llx R10=%llx R11=%llx R12=%llx R13=%llx R14=%llx R15=%llx\r\n",c.Rax,c.Rbx,c.Rcx,c.Rdx,c.Rsi,c.Rdi,c.Rbp,c.Rsp,c.R8,c.R9,c.R10,c.R11,c.R12,c.R13,c.R14,c.R15);
 unsigned char bytes[32]{};SIZE_T got{};if(ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(c.Rip),bytes,sizeof(bytes),&got)){line("instruction_bytes=");for(unsigned i=0;i<got;++i)line("%02x",bytes[i]);line("\r\n");}
 std::uintptr_t stack[64]{};got=0;if(ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(c.Rsp),stack,sizeof(stack),&got)){for(unsigned i=0;i<got/sizeof(stack[0]);++i){char label[32];snprintf(label,sizeof(label),"stack[%u]",i);address(label,stack[i]);}}
 line("END_EXCEPTION\r\n");FlushFileBuffers(file);InterlockedExchange(&writing,0);return EXCEPTION_CONTINUE_SEARCH;
}
}
bool Start(const wchar_t* p){if(handler)return true;file=CreateFileW(p,GENERIC_WRITE,FILE_SHARE_READ,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);if(file==INVALID_HANDLE_VALUE)return false;line("HeiLong2 0.3.3 attack-refine test; pid=%lu; first-chance exceptions observed, never suppressed; no save writes.\r\n",GetCurrentProcessId());FlushFileBuffers(file);handler=AddVectoredExceptionHandler(1,observe);if(!handler){CloseHandle(file);file=INVALID_HANDLE_VALUE;return false;}return true;}
}
