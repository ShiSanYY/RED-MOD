// Independent route test build; game visual validation remains required.
#include "embedded_roads.hpp"
#include "minimap_frame.hpp"
#include "native_build_guard.hpp"
#include "native_map_hooks.hpp"
#include "native_map_view.hpp"
#include "native_player_reader.hpp"
#include "overlay_window.hpp"
#include "world_frame.hpp"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <array>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <filesystem>
#include <optional>

namespace {

HMODULE module_handle = nullptr;

void log_status(const char* message) {
    wchar_t local[MAX_PATH]{};
    const DWORD count = GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH);
    if (!count || count >= MAX_PATH) return;
    const auto folder = std::filesystem::path(local) / L"XunLu";
    CreateDirectoryW(folder.c_str(), nullptr);
    const auto path = folder / L"XunLu.log";
    HANDLE file = CreateFileW(path.c_str(), FILE_APPEND_DATA, FILE_SHARE_READ,
                              nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) return;
    SYSTEMTIME now{};
    GetLocalTime(&now);
    char line[256]{};
    const int length = std::snprintf(
        line, sizeof(line), "%04u-%02u-%02u %02u:%02u:%02u %s\r\n",
        now.wYear, now.wMonth, now.wDay,
        now.wHour, now.wMinute, now.wSecond, message);
    if (length > 0 && length < static_cast<int>(sizeof(line))) {
        DWORD written = 0;
        WriteFile(file, line, static_cast<DWORD>(length), &written, nullptr);
    }
    CloseHandle(file);
}

void log_transition(const char* status) {
    static const char* previous = nullptr;
    if (previous != status) {
        log_status(status);
        previous = status;
    }
}

bool self_read(void*, std::uintptr_t address, void* output, std::size_t size) {
    SIZE_T count = 0;
    return ReadProcessMemory(GetCurrentProcess(),
                             reinterpret_cast<void*>(address), output,
                             size, &count) && count == size;
}

bool foreground_game_client(HWND ignored, int& width, int& height,
                            POINT& origin) {
    const HWND front = GetForegroundWindow();
    if (!front || front == ignored) return false;
    DWORD pid = 0;
    GetWindowThreadProcessId(front, &pid);
    if (pid != GetCurrentProcessId()) return false;
    RECT bounds{};
    if (!GetClientRect(front, &bounds)) return false;
    width = bounds.right - bounds.left;
    height = bounds.bottom - bounds.top;
    if (width < 640 || height < 480 || width > 10000 || height > 10000)
        return false;
    origin = POINT{0, 0};
    return ClientToScreen(front, &origin) != 0;
}

bool read_world_object(std::uintptr_t object, std::uintptr_t base,
                       const xunlu::NativeMemoryReader& memory,
                       xunlu::NativeWorldMapView& view, bool& active_value) {
    if (!xunlu::plausible_game_pointer(object)) return false;
    std::uintptr_t vtable = 0;
    if (!memory.read(nullptr, object, &vtable, sizeof(vtable)) ||
        vtable != base + 0x566ff50) return false;
    std::array<std::uint8_t, 0xb00> raw{};
    if (!memory.read(nullptr, object, raw.data(), raw.size())) return false;
    const auto active = xunlu::parse_native_world_map_active(raw.data(), raw.size());
    const auto sample = xunlu::parse_native_world_map_view(
        raw.data() + 0xa50, raw.size() - 0xa50);
    std::uintptr_t still_vtable = 0;
    if (!active || !sample ||
        !memory.read(nullptr, object, &still_vtable, sizeof(still_vtable)) ||
        still_vtable != vtable) return false;
    view = *sample;
    active_value = *active;
    return true;
}

bool read_minimap_object(std::uintptr_t object, std::uintptr_t base,
                         const xunlu::NativeMemoryReader& memory,
                         xunlu::NativeMiniMapScale& view) {
    if (!xunlu::plausible_game_pointer(object)) return false;
    std::uintptr_t vtable = 0;
    if (!memory.read(nullptr, object, &vtable, sizeof(vtable)) ||
        vtable != base + 0x5674e00) return false;
    std::array<std::uint8_t, 0x260> raw{};
    if (!memory.read(nullptr, object + 0x300, raw.data(), raw.size()))
        return false;
    const auto sample = xunlu::parse_native_minimap_scale(
        raw.data(), raw.size());
    std::uintptr_t still_vtable = 0;
    if (!sample ||
        !memory.read(nullptr, object, &still_vtable, sizeof(still_vtable)) ||
        still_vtable != vtable) return false;
    view = *sample;
    return true;
}

bool cursor_hidden() {
    CURSORINFO info{};
    info.cbSize = sizeof(info);
    return GetCursorInfo(&info) && !(info.flags & CURSOR_SHOWING);
}

bool position_changed(const std::array<float, 3>& a,
                      const std::array<float, 3>& b) {
    const double dx = double(a[0]) - b[0];
    const double dz = double(a[2]) - b[2];
    return dx * dx + dz * dz > 1.0;
}

DWORD WINAPI worker(void*) {
    wchar_t host_path[MAX_PATH]{};
    const DWORD host_length = GetModuleFileNameW(nullptr, host_path, MAX_PATH);
    if (!host_length || host_length >= MAX_PATH ||
        _wcsicmp(std::filesystem::path(host_path).filename().c_str(),
                 L"CrimsonDesert.exe") != 0)
        return 0;
    if (!xunlu::is_expected_game_2976()) {
        log_status("build_sha256_mismatch");
        return 0;
    }
    xunlu::RoadData roads;
    if (!xunlu::load_road_data_bytes(xunlu::embedded_roads,
                                      sizeof(xunlu::embedded_roads), roads)) {
        log_status("embedded_roads_2976_invalid");
        return 0;
    }
    const auto base = reinterpret_cast<std::uintptr_t>(GetModuleHandleW(nullptr));
    xunlu::NativeMapHooks hooks;
    if (!hooks.install(base)) {
        log_status("map_slots_occupied_or_unavailable");
        return 0;
    }
    log_status("independent_map_hooks_ready");
    const xunlu::NativeMemoryReader memory{nullptr, &self_read};
    xunlu::OverlayWindow overlay;
    int overlay_width = 0, overlay_height = 0;
    std::optional<xunlu::OverlayBitmap> image;
    xunlu::RouteResult route;
    std::optional<xunlu::NativeTargetEventSample> selected_target;
    std::array<float, 3> prior_player{};
    std::array<float, 2> prior_target{};
    bool route_cached = false;
    std::uint64_t route_tick = 0;
    for (;;) {
        MSG message{};
        while (PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE)) {
            TranslateMessage(&message);
            DispatchMessageW(&message);
        }
        int width = 0, height = 0;
        POINT origin{};
        const auto observed = hooks.world.object.load(std::memory_order_acquire);
        xunlu::NativeWorldMapView map{};
        bool world_active = false;
        const bool world_valid = read_world_object(
            observed, base, memory, map, world_active);
        const auto mini_object = hooks.mini.object.load(
            std::memory_order_acquire);
        xunlu::NativeMiniMapScale mini{};
        const bool mini_valid = read_minimap_object(
            mini_object, base, memory, mini);
        const auto event = xunlu::read_native_map_destination_2976(
            base, true, memory);
        if (event) {
            if (event->active) selected_target = event;
            else selected_target.reset();
        }
        const auto player = xunlu::read_native_player_2976(base, true, memory);
        const char* waiting = nullptr;
        if (!foreground_game_client(overlay.handle(), width, height, origin))
            waiting = "waiting_foreground_game";
        else if (!world_valid && !mini_valid)
            waiting = "native_maps_unavailable";
        else if (!selected_target)
            waiting = "map_target_cleared";
        else if (!player)
            waiting = "controlled_player_unavailable";
        if (waiting) {
            overlay.hide();
            route_cached = false;
            log_transition(waiting);
            Sleep(150);
            continue;
        }
        const auto player_xyz = player->world;
        const std::array<float, 2> target_xz{
            selected_target->position[0], selected_target->position[2]};
        const bool changed = !route_cached ||
            position_changed(prior_player, player_xyz) ||
            std::abs(prior_target[0] - target_xz[0]) > 0.1f ||
            std::abs(prior_target[1] - target_xz[1]) > 0.1f;
        if (changed || GetTickCount64() - route_tick > 2000) {
            route = xunlu::route_to_map_destination(
                roads, player_xyz, target_xz, 250, 250);
            if (changed) {
                char description[160]{};
                std::snprintf(description, sizeof(description),
                              "route_nodes=%zu start_metres=%.1f goal_metres=%.1f",
                              route.nodes.size(), route.start_connector_metres,
                              route.goal_connector_metres);
                log_status(description);
            }
            prior_player = player_xyz;
            prior_target = target_xz;
            route_tick = GetTickCount64();
            route_cached = true;
        }
        if (route.nodes.empty()) {
            overlay.hide();
            log_transition("no_connected_road_route");
            Sleep(150);
            continue;
        }
        if (!overlay.handle() || overlay_width != width ||
            overlay_height != height) {
            overlay.close();
            if (!overlay.open(module_handle, width, height)) {
                log_status("overlay_window_create_failed");
                return 0;
            }
            overlay_width = width;
            overlay_height = height;
            image.emplace(width, height);
        }
        image->clear();
        bool rendered = false;
        if (world_valid && world_active) {
            rendered = xunlu::render_world_route_frame(
                *image, roads, route, player_xyz, target_xz, map);
        } else if (cursor_hidden() && mini_valid) {
            const double dx = double(mini.view.center_x) - player_xyz[0];
            const double dz = double(mini.view.center_z) - player_xyz[2];
            if (dx * dx + dz * dz < 100.0)
                rendered = xunlu::render_minimap_route_frame(
                    *image, roads, route, player_xyz, target_xz, mini);
        }
        if (!rendered) {
            overlay.hide();
            log_transition("route_outside_valid_map_surface");
        } else if (!overlay.present(*image, origin.x, origin.y)) {
            overlay.hide();
            log_transition("overlay_present_failed");
        } else {
            log_transition(world_active ? "world_route_presented" :
                                           "minimap_route_presented");
        }
        Sleep(33);
    }
}

}  // namespace

extern "C" BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        module_handle = module;
        DisableThreadLibraryCalls(module);
        HANDLE thread = CreateThread(nullptr, 0, &worker, nullptr, 0, nullptr);
        if (thread) CloseHandle(thread);
    }
    return TRUE;
}
