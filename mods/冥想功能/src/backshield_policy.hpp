#pragma once
#include <cmath>
#include <cstdint>
#include <string_view>

namespace backshield {
enum class Status : unsigned { disabled, unavailable, outside_back, meditation, hidden, failed };
struct Facts {
    bool valid{}, player_parent{}, meditation_active{};
    std::uint16_t item{}, visual{};
    std::string_view socket{}, pivot{};
    bool enabled{};
    float opacity{};
};
inline bool should_hide(const Facts& f) {
    return f.valid && !f.meditation_active && f.player_parent && f.item == 5924 && f.visual == 5924
        && f.socket == "Spine2_B_Shield_Socket" && f.pivot == "Spine2_B_Shield_ChildSocket"
        && f.enabled && std::isfinite(f.opacity) && f.opacity > 0.f && f.opacity <= 1.f;
}

// This lease is removed BEFORE native update / meditation capture, and applied
// AFTER meditation. Never persist a hidden baseline into another controller.
template<class Model> struct Lease {
    Model original{};
    bool active{};
    template<class Api> bool restore(Api& api) {
        if (!active) return true;
        if (!api.owns(original)) { active = false; return false; }
        // Native state changes take priority: restore only values we still own.
        // Partial failures remain retryable on the next update, with no new hide.
        float alpha{}; bool enabled{};
        if (!api.values(original, alpha, enabled)) return false;
        if (alpha == 0.f && !api.opacity(original, original.opacity)) return false;
        if (!enabled && !api.enabled(original, original.enabled)) return false;
        active = false;
        return true;
    }
    template<class Api> bool hide(Api& api, const Model& model) {
        if (active || !api.owns(model)) return false;
        original = model;
        active = true;
        if (!api.opacity(model, 0.f) || !api.enabled(model, false)) {
            restore(api);
            return false;
        }
        return true;
    }
};
}
