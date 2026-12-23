#include "request.hpp"
#include <array>
#include <cassert>
#include <cstdio>

int main() {
    using namespace maomao;
    // PID 30648 evidence: pet +0x148 == 3 belongs to an inactive, different pet.
    std::array actors{Actor{0xb0100003, true}, Actor{0xb0100149, true}, Actor{0xb0100002, false}};
    std::array pets{Pet{0xf42f0, 0, 3, {}}, Pet{0x452, 0xb0100003, 0, {}}};
    std::array bag{Item{0x7b3, charm_row, 1, 28}};
    auto choose = [&] { return choose_request(actors, pets, bag, 1, true, true); };
    auto r = choose();
    assert(r.operation == Operation::equip && r.pet_instance == 0x452);
    assert(r.actor_identity == 0xb0100003 && r.item_instance == 0x7b3 && r.slot == 28);
    pets[1].charm_equipment = {0x7b3, charm_row, 1, 2};
    assert(choose().operation == Operation::unequip);
    pets[1].charm_equipment = {0x7b6, 6222, 1, 2};
    assert(choose().reason == Reason::other_charm);
    pets[1].charm_equipment = {};
    pets[1].actor_identity = 0;
    assert(choose().reason == Reason::no_cat); // recalled
    pets[1].actor_identity = 0xc0100003;
    assert(choose().reason == Reason::no_cat); // same low byte is insufficient
    pets[1].actor_identity = 0xb0100003;
    pets[0] = Pet{0x777, 0xb0100149, 0, {}};
    assert(choose().reason == Reason::ambiguous_cat);
    pets[0] = Pet{0xf42f0, 0, 3, {}};
    assert(choose_request(actors, pets, {}, 1, true, true).operation == Operation::create_one);
    assert(choose_request(actors, pets, {}, 1, true, false).reason == Reason::bag_full);
    assert(choose_request(actors, pets, bag, 1, false, true).operation == Operation::none);
    const TemporaryCharm temporary{0x1000007b3ULL, 42};
    assert(!may_remove_temporary(temporary, 42, bag[0], true)); // low 32 bits match user's original
    Item returned{temporary.instance, charm_row, 1, 29};
    assert(may_remove_temporary(temporary, 42, returned, true));
    assert(!may_remove_temporary(temporary, 43, returned, true)); // different save/session scope
    assert(!may_remove_temporary(temporary, 42, returned, false)); // still equipped / not confirmed
    assert(!may_remove_temporary({}, 42, returned, true));
    std::puts("15 request and temporary-item checks passed; no game code called");
}
