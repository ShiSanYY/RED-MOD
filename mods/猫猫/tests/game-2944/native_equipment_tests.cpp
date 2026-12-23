#include "native_equipment.hpp"
#include <cassert>
#include <cstdio>
using namespace maomao;
unsigned calls{};
std::int32_t status{};
std::int32_t* equip(Address clan, std::int32_t* out, std::uint64_t pet,
                    std::uint16_t bucket, std::uint16_t slot, std::uint16_t target) {
    assert(clan == 0x10000 && pet == 0x100000452ULL && bucket == 1 && slot == 28 && target == 0xffff);
    ++calls; *out = status; return out;
}
std::int32_t* unequip(Address clan, std::int32_t* out, std::uint64_t pet, std::uint16_t slot) {
    assert(clan == 0x10000 && pet == 0x100000452ULL && slot == 2);
    ++calls; *out = status; return out;
}
int main() {
    EquipmentApi api{&equip, &unequip};
    Request r{Operation::equip, Reason::ready, 0x100000452ULL, 0xb0100003, 0x7b3, 1, 28};
    std::int32_t error{};
    assert(api.send(0x10000, r, error) && calls == 1);
    status = 123;
    assert(!api.send(0x10000, r, error) && error == 123 && calls == 2);
    status = 0;
    Snapshot s;
    s.pets.push_back({r.pet_instance, r.actor_identity, 0, {}});
    assert(!confirmed(s, r)); // accepted request is not completion
    s.pets[0].charm_equipment = {0x7b4, charm_row, 1, 2};
    assert(!confirmed(s, r)); // another charm must not confirm this operation
    s.pets[0].charm_equipment.instance = r.item_instance;
    assert(confirmed(s, r));
    r.operation = Operation::unequip; r.slot = charm_slot;
    assert(api.send(0x10000, r, error) && calls == 3);
    assert(!confirmed(s, r));
    s.pets[0].charm_equipment = {};
    assert(!confirmed(s, r));
    s.bag.push_back({r.item_instance, charm_row, 1, 32});
    assert(confirmed(s, r)); // original may return to a different slot
    s.pets[0].actor_identity = 0xc0100003;
    assert(!confirmed(s, r));
    auto stale = r; ++stale.item_instance;
    assert(!same_request(stale, r));
    r.operation = Operation::create_one;
    assert(!api.send(0x10000, r, error) && calls == 3);
    std::puts("12 native adapter/confirmation checks passed; calls used local stubs only");
}
