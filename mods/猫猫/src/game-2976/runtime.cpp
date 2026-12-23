// Build 2850: original pet equipment plus Mod-owned temporary charm lifecycle.
#include "observer_host.hpp"
#include "native_equipment.hpp"
#include "temporary_runtime.hpp"
#include "safetyhook.hpp"
#include <atomic>
#include <cstdio>
#include <cwchar>
#include <intrin.h>
#include <utility>

namespace {
using namespace maomao;
using Tick = Address (*)(Address);
Address base{};
std::atomic<Tick> original{};
std::atomic<unsigned> state{};
safetyhook::InlineHook* installed{};
std::atomic_flag busy = ATOMIC_FLAG_INIT;
EquipmentApi api{};
TemporaryRuntime temporary;
HANDLE logfile = INVALID_HANDLE_VALUE;
struct Memory {
    bool read(Address at, void* target, std::size_t size) {
        if (at < 0x10000 || size > 4096 || at > 0x800000000000ULL - size) return false;
        SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(), reinterpret_cast<void*>(at), target, size, &done) && done == size;
    }
};
void log(const char* event, const Request& r = {}, std::int32_t error = 0) {
    char line[320]{};
    const auto length = std::snprintf(line, sizeof(line),
        "tick=%llu event=%s op=%u reason=%u pet=%llx actor=%x item=%llx bag=%u slot=%u error=%d\r\n",
        GetTickCount64(), event, unsigned(r.operation), unsigned(r.reason),
        static_cast<unsigned long long>(r.pet_instance), r.actor_identity,
        static_cast<unsigned long long>(r.item_instance), r.inventory_type, r.slot, error);
    DWORD done{};
    if (logfile != INVALID_HANDLE_VALUE && length > 0 && length < int(sizeof(line)))
        WriteFile(logfile, line, DWORD(length), &done, nullptr);
}
bool code(Address rva, const char* hex) {
    Memory m;
    unsigned char actual[32]{};
    const auto count = std::strlen(hex) / 2;
    if (count > sizeof(actual) || !m.read(base + rva, actual, count)) return false;
    auto nibble = [](char c) { return c <= '9' ? c - '0' : c - 'a' + 10; };
    for (std::size_t i = 0; i < count; ++i)
        if (actual[i] != (nibble(hex[2*i]) * 16 + nibble(hex[2*i+1]))) return false;
    return true;
}
bool current_system(Address system) {
    Memory m;
    Address root{}, live{}, vtable{};
    return pointer(m, base + 0x6d691e0, root) && pointer(m, root + 0x120, live) && live == system
        && pointer(m, live, vtable) && vtable == base + 0x5c82430;
}
Request select(const Snapshot& s) {
    return choose_request(s.actors, s.pets, s.bag, s.bag_type, true, s.bag_has_space);
}
void update() {
    static bool was_down{};
    static std::uint64_t next_check{}, submitted_at{};
    static Request pending{};
    static Address pending_player{};
    static bool timed_out{};
    const bool down = (GetAsyncKeyState(VK_F9) & 0x8000) != 0;
    DWORD foreground_pid{};
    GetWindowThreadProcessId(GetForegroundWindow(), &foreground_pid);
    const bool pressed = down && !was_down && foreground_pid == GetCurrentProcessId();
    was_down = down;
    const auto now = GetTickCount64();
    if (pending.operation != Operation::none) {
        if (now < next_check) return;
        next_check = now + 250;
        Memory m; Snapshot snapshot;
        if (!capture(m, base, snapshot)) return;
        if (snapshot.player != pending_player) {
            log("pending_cancelled_player_changed", pending); pending = {}; return;
        }
        if (confirmed(snapshot, pending)) {
            log("equipment_change_confirmed", pending);
            if (pending.operation == Operation::unequip && pending.item_instance == temporary.owned.id) {
                const bool cleared = temporary.clear(m, base, snapshot);
                log(cleared ? "temporary_removed_both_stores" : "temporary_cleanup_pending", pending);
            }
            pending = {}; return;
        }
        if (!timed_out && now - submitted_at > 10000) {
            timed_out = true;
            log("request_unconfirmed_no_retry", pending);
        }
        return; // Never issue duplicates while an asynchronous request is unresolved.
    }
    if (!pressed) return;
    Memory m; Snapshot before, fresh;
    if (!capture(m, base, before)) { log("snapshot_unavailable"); return; }
    auto request = select(before);
    if (temporary.owned.cleanup_pending) {
        log(temporary.clear(m, base, before) ? "temporary_recovery_cleared" : "temporary_recovery_refused", request);
        return;
    }
    if (request.operation == Operation::none) { log("request_refused", request); return; }
    if (request.operation == Operation::create_one) {
        if (!temporary.ready) { log("temporary_item_api_not_bound", request); return; }
        if (!temporary.create(m, base, before)) {
            char event[96]{}; std::snprintf(event, sizeof(event), "temporary_create_refused_or_rolled_back_stage_%u", temporary.stage);
            request.item_instance = temporary.last_allocated;
            log(event, request, temporary.last_error); return;
        }
        const auto intended = request;
        if (!capture(m, base, before)) { log("temporary_created_snapshot_unavailable", intended); return; }
        request = select(before);
        if (request.operation != Operation::equip || request.item_instance != temporary.owned.id
            || request.pet_instance != intended.pet_instance || request.actor_identity != intended.actor_identity) {
            temporary.owned.cleanup_pending = true;
            log(temporary.clear(m, base, before) ? "temporary_target_changed_rolled_back" : "temporary_cleanup_pending", intended);
            return;
        }
        log("temporary_created_both_stores", request);
    }
    // Resolve again at submission; neither a previous press nor cached bag slot authorizes a call.
    if (!capture(m, base, fresh) || before.player != fresh.player || before.clan != fresh.clan
        || !same_request(request, select(fresh))) { log("snapshot_changed", request); return; }
    std::int32_t error{};
    if (!api.send(fresh.clan, request, error)) { log("native_request_rejected", request, error); return; }
    pending = request; pending_player = fresh.player; submitted_at = now; next_check = now + 250; timed_out = false;
    log("native_request_submitted", request);
}
__attribute__((noinline)) Address callback(Address system) {
    const auto caller = reinterpret_cast<Address>(__builtin_return_address(0));
    const Address result = original.load(std::memory_order_acquire)(system);
    // Only the verified main sequencer tick call site may dispatch a request.
    if (caller != base + 0x34da0dd || busy.test_and_set(std::memory_order_acquire)) return result;
    const auto last_error = GetLastError();
    const auto mxcsr = _mm_getcsr();
    try { if (state.load() == 1 && current_system(system)) update(); }
    catch (...) { state.store(6); log("cpp_exception_disabled"); }
    _mm_setcsr(mxcsr); SetLastError(last_error);
    busy.clear(std::memory_order_release);
    return result;
}
DWORD WINAPI start(void*) {
    wchar_t exe[32768]{};
    GetModuleFileNameW(nullptr, exe, 32768);
    const auto leaf = std::wcsrchr(exe, L'\\');
    if (!leaf || _wcsicmp(leaf + 1, L"CrimsonDesert.exe") || !meditation::observer_host::supported_file(exe)) {
        state.store(3); return 3;
    }
    logfile = CreateFileW(L"E:\\RED MOD\\mods\\猫猫\\research\\equipment-toggle.log", FILE_APPEND_DATA,
        FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (logfile == INVALID_HANDLE_VALUE) { state.store(4); return 4; }
    base = reinterpret_cast<Address>(GetModuleHandleW(nullptr));
    if (!code(0x34da2e0, "40534883ec208b81a0000000488bd985c074444889742430")
        || !code(0x34da0d5, "488bcfe8030200008b6f4041bc01000000")
        || !code(0x9e0290, "48895c24086644894c24204c89442418574883ec40488bda")
        || !code(0x9e0350, "6644894c24204c89442418488954241048894c2408555356")) {
        state.store(4); log("unsupported_live_code"); return 4;
    }
    auto hook = safetyhook::InlineHook::create(reinterpret_cast<void*>(base + 0x34da2e0),
        &callback, safetyhook::InlineHook::StartDisabled);
    if (!hook) { state.store(5); log("hook_create_failed"); return 5; }
    HMODULE pinned{};
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN,
        reinterpret_cast<LPCWSTR>(&start), &pinned)) { state.store(5); return 5; }
    installed = new safetyhook::InlineHook(std::move(*hook));
    original.store(reinterpret_cast<Tick>(installed->trampoline().address()), std::memory_order_release);
    api = {reinterpret_cast<Equip>(base + 0x9e0290), reinterpret_cast<Unequip>(base + 0x9e0350)};
    temporary.ready = code(0x2409970, "48895c241848894c240855565741544155415641")
        && code(0x38ab60, "48895c241048896c2418565741564883ec50")
        && code(0x240af60, "e99b8f080d") && code(0x24077d0, "48895c24204c89442418488954241048894c2408")
        && code(0x212de50, "48895c241048896c2420565741564883ec30410f")
        && code(0x40d7c0, "e93b0e4508") && code(0x212df30, "e9fb40310c");
    if (temporary.ready) temporary.api = {reinterpret_cast<InventoryApi::Ctor>(base + 0x2409970),
        reinterpret_cast<InventoryApi::Dtor>(base + 0x240af60), reinterpret_cast<InventoryApi::Plan>(base + 0x24077d0),
        reinterpret_cast<InventoryApi::Commit>(base + 0x212de50), reinterpret_cast<InventoryApi::Dtor>(base + 0x40d7c0),
        reinterpret_cast<InventoryApi::Remove>(base + 0x212df30)};
    state.store(1);
    if (!installed->enable()) { state.store(5); log("hook_enable_failed"); return 5; }
    log(temporary.ready ? "temporary_charm_trial_0_2_0_active" : "equipment_only_temporary_signatures_refused");
    return 0;
}
} // namespace
extern "C" __declspec(dllexport) unsigned MaoMaoStatus() { return state.load(); }
extern "C" BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(module);
        if (const auto thread = CreateThread(nullptr, 0, start, nullptr, 0, nullptr)) CloseHandle(thread);
    }
    return TRUE;
}
