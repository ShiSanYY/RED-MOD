#include "process_patch_guard.hpp"
#include <atomic>
#include <cstdio>
#include <cstring>
#include <thread>
#include <cstdlib>
#define CHECK(x) do{if(!(x)){std::printf("FAIL line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
struct Module{
    HMODULE dll;
    int(*setup)(void*);int(*enable)();int(*disable)();int(*guard)(DWORD);
    int(*nested)(int(*)(DWORD));int(*hold)(HANDLE,HANDLE);
    explicit Module(const wchar_t* path):dll(LoadLibraryW(path)){
        CHECK(dll);
        setup=(decltype(setup))GetProcAddress(dll,"Setup");
        enable=(decltype(enable))GetProcAddress(dll,"Enable");
        disable=(decltype(disable))GetProcAddress(dll,"Disable");
        guard=(decltype(guard))GetProcAddress(dll,"Guard");
        nested=(decltype(nested))GetProcAddress(dll,"Nested");
        hold=(decltype(hold))GetProcAddress(dll,"Hold");
        CHECK(setup&&enable&&disable&&guard&&nested&&hold);
    }
};
int wmain(int argc,wchar_t** argv){
    CHECK(argc>=3);
    // Independent process exercises mutex creation failure (wrong object type).
    HANDLE collision{};
    if(argc==4){wchar_t name[96]{};std::swprintf(name,96,L"Local\\REDMOD.PatchCoordinator.v1.%lu",GetCurrentProcessId());
        collision=CreateEventW(nullptr,TRUE,FALSE,name);CHECK(collision);}
    Module a(argv[1]),b(argv[2]);CHECK(a.dll!=b.dll);
    auto* page=(unsigned char*)VirtualAlloc(nullptr,4096,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);CHECK(page);
    unsigned char bytes[]={0xb8,11,0,0,0,0xc3};
    std::memcpy(page+0x100,bytes,sizeof(bytes));std::memcpy(page+0x200,bytes,sizeof(bytes));
    DWORD prior{};CHECK(VirtualProtect(page,4096,PAGE_EXECUTE_READ,&prior));
    CHECK(a.setup(page+0x100)&&b.setup(page+0x200));
    auto fa=(int(*)())(page+0x100),fb=(int(*)())(page+0x200);
    if(collision){CHECK(!a.enable()&&!b.enable());CHECK(fa()==11&&fb()==11);
        std::puts("PASS mutex creation failure refuses patches");return 0;}
    CHECK(a.nested(b.guard));
    HANDLE ready=CreateEventW(nullptr,TRUE,FALSE,nullptr),release=CreateEventW(nullptr,TRUE,FALSE,nullptr);
    CHECK(ready&&release);int held{};
    std::thread holder([&]{held=a.hold(ready,release);});
    CHECK(WaitForSingleObject(ready,5000)==WAIT_OBJECT_0);
    CHECK(!b.guard(30));SetEvent(release);holder.join();CHECK(held&&b.guard(30));
    CloseHandle(ready);CloseHandle(release);
    // Owner death releases a kernel mutex; subsequent attempts do not deadlock.
    std::thread abandoned([]{auto h=redmod::patch_mutex();CHECK(WaitForSingleObject(h,5000)==WAIT_OBJECT_0);});
    abandoned.join();CHECK(a.guard(100));
    std::atomic<int> failures{};
    HANDLE start=CreateEventW(nullptr,TRUE,FALSE,nullptr);CHECK(start);
    auto run=[&](Module& mod){WaitForSingleObject(start,5000);for(int i=0;i<500;++i){
        if(!mod.enable())++failures;SwitchToThread();if(!mod.disable())++failures;
    }};
    std::thread ta([&]{run(a);}),tb([&]{run(b);});SetEvent(start);ta.join();tb.join();CloseHandle(start);
    CHECK(!failures);MEMORY_BASIC_INFORMATION mbi{};CHECK(VirtualQuery(page,&mbi,sizeof(mbi)));
    CHECK(mbi.Protect==PAGE_EXECUTE_READ);CHECK(fa()==11&&fb()==11);
    CHECK(a.enable()&&b.enable());CHECK(fa()==77&&fb()==77);
    CHECK(a.disable()&&b.disable());CHECK(fa()==11&&fb()==11);
    CHECK(VirtualQuery(page,&mbi,sizeof(mbi))&&mbi.Protect==PAGE_EXECUTE_READ);
    CHECK(VirtualFree(page,0,MEM_RELEASE));
    std::puts("PASS two independent DLLs: recursive ownership, exclusion/timeout, abandonment, 1000 enable-disable cycles, executable page and original bytes restored");
    return 0;
}
