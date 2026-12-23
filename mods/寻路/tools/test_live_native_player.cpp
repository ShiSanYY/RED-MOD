#include "../src/standalone/native_player_reader.hpp"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <tlhelp32.h>

#include <cstdio>
#include <cwchar>

int main() {
    HANDLE snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snapshot == INVALID_HANDLE_VALUE) return 1;
    PROCESSENTRY32W process{sizeof(process)};
    DWORD pid = 0;
    if (Process32FirstW(snapshot, &process)) do {
        if (_wcsicmp(process.szExeFile, L"CrimsonDesert.exe") == 0) {
            pid = process.th32ProcessID;
            break;
        }
    } while (Process32NextW(snapshot, &process));
    CloseHandle(snapshot);
    if (!pid) return 2;
    snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, pid);
    if (snapshot == INVALID_HANDLE_VALUE) return 3;
    MODULEENTRY32W module{sizeof(module)};
    const bool got_module = Module32FirstW(snapshot, &module) != 0;
    CloseHandle(snapshot);
    if (!got_module || _wcsicmp(module.szModule, L"CrimsonDesert.exe") != 0)
        return 4;
    HANDLE process_handle = OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION,
                                        FALSE, pid);
    if (!process_handle) return 5;
    xunlu::NativeMemoryReader memory{
        process_handle,
        [](void* context, std::uintptr_t address, void* output, std::size_t size) {
            SIZE_T read = 0;
            return ReadProcessMemory(static_cast<HANDLE>(context),
                                     reinterpret_cast<void*>(address), output,
                                     size, &read) && read == size;
        }};
    const auto base = reinterpret_cast<std::uintptr_t>(module.modBaseAddr);
    const auto player = xunlu::read_native_player_2976(base, true, memory);
    const auto target = xunlu::read_native_map_destination_2976(base, true, memory);
    CloseHandle(process_handle);
    if (!player || !target) return 6;
    std::printf("pid=%lu entity=%u player=(%.3f,%.3f,%.3f) target_active=%d\n",
                static_cast<unsigned long>(pid), player->entity,
                player->world[0], player->world[1], player->world[2],
                target->active ? 1 : 0);
}
