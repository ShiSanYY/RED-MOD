#include "campfire_lifetime.hpp"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cstdio>
using namespace meditation::campfire;
struct Native {
    Identity expected{0x10000, 7, 42};
    Presence state{Presence::owned};
    Removal outcome{Removal::removed};
    unsigned deletes{};
    Presence presence(Identity id) { assert(id == expected); return state; }
    Removal remove(Identity id) { assert(id == expected); ++deletes; return outcome; }
};
int main() {
    Native api;
    Lifetime life;
    assert(life.clear_for_replacement(api));
    assert(!life.adopt({}, 0));
    assert(life.adopt(api.expected, 1000));
    assert(!life.adopt({0x20000, 7, 43}, 2000));
    // Same game time during pause does not consume lifetime; accelerated game
    // time and the native wait command are represented by calendar advancement.
    for (unsigned i=0; i<100; ++i) assert(life.tick(api, 1000) == Result::retained);
    assert(life.tick(api, 1000 + day_ms - 1) == Result::retained);
    api.outcome = Removal::busy;
    assert(life.tick(api, 1000 + day_ms) == Result::busy);
    assert(!life.clear_for_replacement(api));
    assert(life.occupied());
    api.outcome = Removal::removed;
    assert(life.tick(api, 1000 + day_ms + 1) == Result::removed);
    assert(!life.occupied());
    // Replacement gets a fresh lifetime; failed teardown never loses ownership.
    assert(life.adopt(api.expected, 90000000));
    api.outcome = Removal::failed;
    assert(!life.clear_for_replacement(api));
    api.outcome = Removal::removed;
    assert(life.clear_for_replacement(api));
    assert(life.adopt(api.expected, 200000000));
    assert(life.tick(api, 200000001) == Result::retained);
    // Unknown/reused objects must never be destroyed; confirmed disappearance
    // releases our ownership without another native destruction request.
    api.state = Presence::unknown;
    auto before = api.deletes;
    assert(!life.clear_for_replacement(api));
    assert(api.deletes == before);
    api.state = Presence::gone;
    assert(life.clear_for_replacement(api));
    assert(api.deletes == before);
    api.state = Presence::owned;
    assert(life.adopt(api.expected, 2000));
    assert(life.tick(api, 1999) == Result::removed);
    assert(!life.adopt(api.expected, UINT64_MAX));
    assert(life.adopt(api.expected, 0));
    assert(life.tick(api, day_ms * 20) == Result::removed);
    std::puts("Campfire lifetime scenarios passed (offline; no native adapter).");
}
