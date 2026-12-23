#pragma once
#include <cstdint>
#include <limits>

namespace meditation::campfire {
inline constexpr std::uint64_t day_ms = 86400000;
// Only native, non-persistent instances created by this module may be adopted.
// Identity includes scene and generation: an address alone is not ownership.
struct Identity {
    std::uintptr_t reference{};
    std::uint64_t scene{}, generation{};
    bool valid() const { return reference && scene && generation; }
    bool operator==(const Identity&) const = default;
};
enum class Presence { owned, gone, unknown };
enum class Removal { removed, busy, failed };
enum class Result { empty, retained, removed, busy, failed, unknown };

// Native adapter not yet verified. This module deliberately has no process
// memory access, game function addresses, spawning, saving, or interaction code.
// All calls must run on the owning game thread, including spawn/adopt.
class Lifetime {
    Identity instance_{};
    std::uint64_t born_{};
    bool removal_pending_{};
public:
    bool occupied() const { return instance_.valid(); }
    Identity identity() const { return instance_; }
    bool adopt(Identity id, std::uint64_t visible_game_ms) {
        if (occupied() || !id.valid() || visible_game_ms > std::numeric_limits<std::uint64_t>::max() - day_ms)
            return false;
        instance_ = id;
        born_ = visible_game_ms;
        removal_pending_ = false;
        return true;
    }
    template<class Native> Result remove(Native& api) {
        if (!occupied()) return Result::empty;
        removal_pending_ = true;
        switch (api.presence(instance_)) {
            case Presence::unknown: return Result::unknown;
            case Presence::gone: *this = {}; return Result::removed;
            case Presence::owned: break;
        }
        // Native teardown must detach safely from any active interaction;
        // until that contract is verified, a busy instance must not be deleted.
        switch (api.remove(instance_)) {
            case Removal::busy: return Result::busy;
            case Removal::failed: return Result::failed;
            case Removal::removed: *this = {}; return Result::removed;
        }
        return Result::failed;
    }
    template<class Native> Result tick(Native& api, std::uint64_t visible_game_ms) {
        if (!occupied()) return Result::empty;
        // Calendar jumps forward include meditation/waiting. A backwards jump
        // requests cleanup instead of unsigned wraparound or an immortal fire.
        if (removal_pending_ || visible_game_ms < born_ || visible_game_ms - born_ >= day_ms)
            return remove(api);
        return Result::retained;
    }
    // Call before a replacement spawn; failure/busy/unknown forbids spawning.
    // Standing up intentionally does not call remove(). Process exit relies
    // on verified non-persistence, never game calls from DllMain.
    template<class Native> bool clear_for_replacement(Native& api) {
        const auto result = remove(api);
        return result == Result::empty || result == Result::removed;
    }
};
}
