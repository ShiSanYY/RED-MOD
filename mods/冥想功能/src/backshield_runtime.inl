// Included inside the accepted meditation runtime's private namespace.
// One update owner and a fixed ordering avoid cross-plugin baseline corruption.
bool backshield_enabled{};
bool backshield_failed{};
DWORD backshield_thread{};
backshield::Lease<backshield::Model> backshield_lease;
std::atomic<unsigned> backshield_status{};
struct BackShieldApi {
    bool owns(const backshield::Model& s) { EquipmentMemory m; return backshield::identity(m, image_base, s); }
    bool values(const backshield::Model& s, float& alpha, bool& enabled) {
        EquipmentMemory m; std::uint8_t e{};
        if (!owns(s) || !m.read(s.component + 0xf4, &alpha, 4) || !std::isfinite(alpha) || alpha < 0.f || alpha > 1.f
            || !m.read(s.component + 0x58, &e, 1) || e > 1) return false;
        enabled = e != 0; return true;
    }
    bool opacity(const backshield::Model& s, float alpha) {
        if (!owns(s)) return false;
        equipment::Model m{}; m.component = s.component; EquipmentApi api; return api.opacity(m, alpha);
    }
    bool enabled(const backshield::Model& s, bool enabled) {
        if (!owns(s)) return false;
        equipment::Model m{}; m.component = s.component; EquipmentApi api; return api.enabled(m, enabled);
    }
};
void backshield_note(backshield::Status state) {
    const auto value = static_cast<unsigned>(state);
    if (backshield_status.exchange(value) == value) return;
    constexpr const char* names[] = {"backshield_disabled", "backshield_unavailable", "backshield_outside_player_back",
        "backshield_meditation_priority", "backshield_hidden", "backshield_failed_no_new_hides"};
    event(names[value]);
}
void backshield_before_update() {
    if (!backshield_enabled || (backshield_thread && backshield_thread != GetCurrentThreadId())) return;
    BackShieldApi api;
    if (!backshield_lease.restore(api)) {
        backshield_failed = true;
        backshield_note(backshield::Status::failed);
    }
}
void backshield_after_update(Address system) {
    if (!backshield_enabled || backshield_failed || (backshield_thread && backshield_thread != GetCurrentThreadId())) return;
    if (equipment_session.active()) { backshield_note(backshield::Status::meditation); return; }
    Memory context_memory; lifecycle::Record context{};
    if (!lifecycle::current(context_memory, image_base, context) || context.system != system) {
        backshield_note(backshield::Status::unavailable); return;
    }
    EquipmentMemory memory; backshield::Model model{};
    if (!backshield::read(memory, image_base, context.actor, model)) {
        backshield_note(backshield::Status::unavailable); return;
    }
    const backshield::Facts facts{true, model.parent == model.root, false, model.item, model.visual,
        model.socket.data(), model.pivot.data(), model.enabled, model.opacity};
    if (!backshield::should_hide(facts)) { backshield_note(backshield::Status::outside_back); return; }
    backshield_thread = GetCurrentThreadId();
    BackShieldApi api;
    if (!backshield_lease.hide(api, model)) {
        backshield_failed = true; backshield_note(backshield::Status::failed); return;
    }
    backshield_note(backshield::Status::hidden);
}
