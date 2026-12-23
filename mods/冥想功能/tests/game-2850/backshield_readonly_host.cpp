#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "backshield_memory.hpp"
#include <cstdio>
#include <cstdlib>
struct Memory {
    HANDLE process{}; unsigned used{};
    bool read(std::uintptr_t at, void* out, std::size_t n) {
        if (at < 0x10000 || !n || n > 512 || at > 0x800000000000ULL - n || used+n > 16384) return false;
        used+=unsigned(n); SIZE_T done{};
        return ReadProcessMemory(process, reinterpret_cast<void*>(at), out, n, &done) && done==n;
    }
};
int main(int argc, char** argv) {
    if(argc!=3)return 2;
    const auto pid=DWORD(std::strtoul(argv[1],nullptr,10));
    const auto base=std::uintptr_t(std::strtoull(argv[2],nullptr,0));
    HANDLE process=OpenProcess(PROCESS_VM_READ,FALSE,pid);
    if(!process)return 3;
    Memory m{process}; std::uintptr_t world{},actors{},user{},actor{};
    if(!m.read(base+0x6c2d9f0,&world,8)||!m.read(world+0x30,&actors,8)||!m.read(actors+0x58,&user,8)||!m.read(user+0xd8,&actor,8))return 4;
    backshield::Model model{};
    const bool ok=backshield::read(m,base,actor,model);
    if(ok) {
        const backshield::Facts facts{true,model.parent==model.root,false,model.item,model.visual,model.socket.data(),model.pivot.data(),model.enabled,model.opacity};
        std::printf("{\"read_only\":true,\"valid\":true,\"item\":%u,\"visual\":%u,\"parent_is_player\":%s,\"socket\":\"%s\",\"pivot\":\"%s\",\"would_hide\":%s,\"bytes_read\":%u}\n",
            model.item,model.visual,model.parent==model.root?"true":"false",model.socket.data(),model.pivot.data(),backshield::should_hide(facts)?"true":"false",m.used);
    } else std::puts("{\"read_only\":true,\"valid\":false}");
    CloseHandle(process); return ok?0:1;
}
