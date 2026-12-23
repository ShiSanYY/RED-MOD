#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "meditation_equipment.hpp"
#ifdef CHECK_LANTERN
#include "meditation_lantern.hpp"
#endif
#include <cstdio>
#include <cstdlib>
struct Memory {
    HANDLE process{};std::size_t used{};
    bool read(std::uintptr_t address,void* target,std::size_t size){
        if(address<0x10000||!size||size>512||address>0x800000000000ULL-size||used+size>16384)return false;
        used+=size;SIZE_T done{};
        return ReadProcessMemory(process,reinterpret_cast<void*>(address),target,size,&done)&&done==size;
    }
};
int main(int argc,char** argv){
    if(argc!=4)return 2;
    auto pid=std::strtoul(argv[1],nullptr,10);auto base=std::strtoull(argv[2],nullptr,0),actor=std::strtoull(argv[3],nullptr,0);
    Memory memory{OpenProcess(PROCESS_VM_READ,FALSE,DWORD(pid))};if(!memory.process)return 3;
    meditation::equipment::Snapshot snapshot{};
    bool ok=meditation::equipment::read(memory,base,actor,snapshot);
    for(const auto& model:snapshot.models)if(ok&&model.record){
        Memory current{memory.process};ok=meditation::equipment::owns(current,base,snapshot,model);
    }
#ifdef CHECK_LANTERN
    Memory light_memory{memory.process};
    const auto light=ok?meditation::lantern::existing(light_memory,base,snapshot.models[5]):meditation::lantern::Existing::unknown;
    std::printf("{\"lantern_state\":\"%s\",\"read_only\":true,\"bytes\":%llu}\n",
        light==meditation::lantern::Existing::on?"on":light==meditation::lantern::Existing::off?"off":"unknown",
        (unsigned long long)light_memory.used);
#endif
    CloseHandle(memory.process);
    std::printf("{\"read_only\":true,\"valid\":%s,\"bytes\":%llu,\"state\":\"0x%llx\",\"root\":\"0x%llx\",\"models\":[",ok?"true":"false",(unsigned long long)memory.used,(unsigned long long)snapshot.state,(unsigned long long)snapshot.root);
    for(unsigned i=0;i<snapshot.models.size();++i){const auto& m=snapshot.models[i];
        std::printf("%s{\"name\":\"%s\",\"entity\":\"0x%llx\",\"mask\":%u}",i?",":"",meditation::equipment::names[i].data(),(unsigned long long)m.entity,m.mask);}
    std::puts("]}");return ok?0:4;
}
