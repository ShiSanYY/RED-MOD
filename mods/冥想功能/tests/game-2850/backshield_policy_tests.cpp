#include "backshield_policy.hpp"
#include <cstdio>
#include <cstdlib>

void check(bool value, const char* label) { if (!value) { std::fprintf(stderr, "FAILED: %s\n", label); std::exit(1); } }
struct Model { float opacity{1.f}; bool enabled{true}; unsigned identity{1}; };
struct Api {
    float alpha{1.f}; bool visible{true}; unsigned id{1}; bool fail_disable{}, fail_restore{};
    bool owns(const Model& m) { return m.identity == id; }
    bool values(const Model&, float& a, bool& e) { a = alpha; e = visible; return true; }
    bool opacity(const Model&, float v) { if (v > 0 && fail_restore) return false; alpha = v; return true; }
    bool enabled(const Model&, bool v) { if (!v && fail_disable) return false; visible = v; return true; }
};
int main() {
    using namespace backshield;
    Facts f{true, true, false, 5924, 5924, "Spine2_B_Shield_Socket", "Spine2_B_Shield_ChildSocket", true, 1.f};
    check(should_hide(f), "target on player back");
    auto g=f; g.meditation_active=true; check(!should_hide(g), "meditation priority");
    g=f; g.player_parent=false; check(!should_hide(g), "horse remains visible even with same socket name");
    g=f; g.socket="Hand_L_Shield_Socket"; check(!should_hide(g), "hand remains visible");
    g=f; g.socket="Unknown"; check(!should_hide(g), "unknown socket untouched");
    g=f; g.pivot="Other"; check(!should_hide(g), "unknown pivot untouched");
    g=f; g.item=5925; check(!should_hide(g), "other item untouched");
    g=f; g.visual=5925; check(!should_hide(g), "other appearance untouched");
    g=f; g.valid=false; check(!should_hide(g), "invalid context untouched");
    g=f; g.enabled=false; check(!should_hide(g), "native disable preserved");
    g=f; g.opacity=0; check(!should_hide(g), "native invisibility preserved");
    g=f; g.opacity=NAN; check(!should_hide(g), "invalid alpha rejected");
    Api api; Lease<Model> lease;
    for (unsigned cycle=0; cycle<100; ++cycle) {
        check(lease.hide(api, Model{}), "hide back"); check(api.alpha==0 && !api.visible, "model and shadow setters requested");
        check(lease.restore(api), "restore before native/meditation capture");
        const float meditation_saved=api.alpha;
        const bool meditation_enabled=api.visible;
        check(meditation_saved==1 && meditation_enabled, "meditation captures original, never back-hidden baseline");
        api.alpha=0; api.visible=false; // Existing meditation holds without any back lease.
        check(lease.restore(api) && api.alpha==0 && !api.visible, "back pre-update cannot unhide active meditation");
        api.alpha=meditation_saved; api.visible=meditation_enabled;
        check(lease.hide(api, Model{}), "reapply back rule after meditation");
        check(lease.restore(api) && api.alpha==1 && api.visible, "drawing and mounting retain restored model");
    }
    Model faded{.35f, true, 1}; api.alpha=.35f;
    check(lease.hide(api, faded) && lease.restore(api) && api.alpha==.35f, "fractional opacity preserved");
    api=Api{}; api.fail_disable=true;
    check(!lease.hide(api, Model{}) && !lease.active && api.alpha==1 && api.visible, "partial hide rolls back");
    api=Api{}; check(lease.hide(api, Model{}), "new lease"); api.id=2;
    check(!lease.restore(api) && !lease.active && api.alpha==0, "replaced instance never written");
    api=Api{}; check(lease.hide(api, Model{}), "retry lease"); api.fail_restore=true;
    check(!lease.restore(api) && lease.active, "restore failure retains ownership for retry");
    api.fail_restore=false; check(lease.restore(api) && api.alpha==1 && api.visible, "retry restores successfully");
    api=Api{}; check(lease.hide(api, Model{}), "native override lease"); api.alpha=.6f; api.visible=true;
    check(lease.restore(api) && api.alpha==.6f && api.visible, "native newer alpha preserved");
    std::puts("PASS: position/target guards, 100 meditation handoffs, partial failures, instance replacement, native alpha ownership");
}
