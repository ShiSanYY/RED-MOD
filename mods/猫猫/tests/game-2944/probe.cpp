#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <tlhelp32.h>
#include <cstdio>
#include "snapshot.hpp"
#include "inventory_pair.hpp"
#include "observer_host.hpp"

struct Memory {
    HANDLE process{};
    bool read(maomao::Address address, void* output, std::size_t size) {
        if (address < 0x10000 || size > 4096 || address > 0x800000000000ULL - size) return false;
        SIZE_T done{};
        return ReadProcessMemory(process, reinterpret_cast<const void*>(address), output, size, &done) && done == size;
    }
};
int main() {
    DWORD pid{};
    HANDLE processes = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (processes == INVALID_HANDLE_VALUE) return 1;
    PROCESSENTRY32W process{}; process.dwSize=sizeof(process);
    if (Process32FirstW(processes, &process)) do {
        if (_wcsicmp(process.szExeFile, L"CrimsonDesert.exe") == 0) {
            if (pid) { CloseHandle(processes); return 2; }
            pid = process.th32ProcessID;
        }
    } while (Process32NextW(processes, &process));
    CloseHandle(processes);
    if (!pid) return 3;
    HANDLE modules = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid);
    if (modules == INVALID_HANDLE_VALUE) { std::printf("module_snapshot_error=%lu\n", GetLastError()); return 4; }
    MODULEENTRY32W module{}; module.dwSize=sizeof(module);
    bool found = Module32FirstW(modules, &module);
    CloseHandle(modules);
    if (!found || !meditation::observer_host::supported_file(module.szExePath)) return 5;
    Memory memory{OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid)};
    if (!memory.process) return 6;
    maomao::Snapshot snapshot;
    unsigned char tick_code[24]{};
    const bool tick_read = memory.read(reinterpret_cast<maomao::Address>(module.modBaseAddr) + 0x34da280,
                                       tick_code, sizeof(tick_code));
    if (tick_read) {
        std::fprintf(stderr, "candidate_33fcae0=");
        for (auto byte : tick_code) std::fprintf(stderr, "%02x", byte);
        std::fprintf(stderr, "\n");
    }
    const bool valid = maomao::capture(memory, reinterpret_cast<maomao::Address>(module.modBaseAddr), snapshot);
    maomao::InventoryPair pair;
    const bool paired = valid && maomao::inventory_pair(memory, reinterpret_cast<maomao::Address>(module.modBaseAddr), snapshot, pair);
    std::fprintf(stderr, "charm_definition=%u paired=%u server_actor=%llx server_user=%llx allocator=%llx counter=%llu\n",
        maomao::charm_definition(memory, reinterpret_cast<maomao::Address>(module.modBaseAddr)), paired,
        static_cast<unsigned long long>(pair.server.actor), static_cast<unsigned long long>(pair.server.user),
        static_cast<unsigned long long>(pair.allocator), static_cast<unsigned long long>(pair.counter));
    CloseHandle(memory.process);
    const auto request = maomao::choose_request(snapshot.actors, snapshot.pets, snapshot.bag,
                                               snapshot.bag_type, valid, snapshot.bag_has_space);
    std::printf("{\"pid\":%lu,\"read_only\":true,\"valid_snapshot\":%s,\"operation\":%d,\"reason\":%d,"
                "\"pet_instance\":\"0x%llx\",\"actor_identity\":\"0x%x\",\"item_instance\":\"0x%llx\","
                "\"inventory_type\":%u,\"slot\":%u,\"cat_count\":%zu}\n", pid, valid ? "true" : "false",
                int(request.operation), int(request.reason), static_cast<unsigned long long>(request.pet_instance),
                request.actor_identity, static_cast<unsigned long long>(request.item_instance), request.inventory_type,
                request.slot, snapshot.actors.size());
    return valid ? 0 : 7;
}
