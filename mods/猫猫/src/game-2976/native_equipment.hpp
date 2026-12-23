#pragma once
#include "snapshot.hpp"

namespace maomao {
// The signatures follow pet UI handlers 0x10a0300/0x10a05d0 in build 2850.
// Equip argument 6 is a uint16 VALUE (automatic slot), not an output pointer.
using Equip = std::int32_t* (*)(Address, std::int32_t*, std::uint64_t,
                                std::uint16_t, std::uint16_t, std::uint16_t);
using Unequip = std::int32_t* (*)(Address, std::int32_t*, std::uint64_t, std::uint16_t);
struct EquipmentApi {
    Equip equip{};
    Unequip unequip{};
    bool send(Address clan, const Request& request, std::int32_t& error) const {
        error = -1;
        if (!clan || request.reason != Reason::ready || !valid_instance(request.pet_instance)
            || !valid_instance(request.item_instance)) return false;
        std::int32_t* returned{};
        if (request.operation == Operation::equip && equip && request.inventory_type != no_slot
            && request.slot != no_slot)
            returned = equip(clan, &error, request.pet_instance, request.inventory_type, request.slot, no_slot);
        else if (request.operation == Operation::unequip && unequip && request.slot == charm_slot)
            returned = unequip(clan, &error, request.pet_instance, charm_slot);
        // Native error 0 only means submission succeeded, not that equipment changed.
        return returned == &error && error == 0;
    }
};

inline bool same_request(const Request& a, const Request& b) {
    return a.operation == b.operation && a.reason == b.reason && a.pet_instance == b.pet_instance
        && a.actor_identity == b.actor_identity && a.item_instance == b.item_instance
        && a.inventory_type == b.inventory_type && a.slot == b.slot;
}
inline bool confirmed(const Snapshot& snapshot, const Request& submitted) {
    for (const auto& pet : snapshot.pets) {
        if (pet.instance != submitted.pet_instance || pet.actor_identity != submitted.actor_identity
            || pet.deployed_slot == no_slot) continue;
        const auto& gear = pet.charm_equipment;
        if (submitted.operation == Operation::equip)
            return gear.row == charm_row && gear.instance == submitted.item_instance && gear.quantity == 1;
        if (submitted.operation != Operation::unequip || gear.row != no_slot) return false;
        for (const auto& item : snapshot.bag)
            if (item.instance == submitted.item_instance && item.row == charm_row && item.quantity == 1) return true;
    }
    return false;
}
} // namespace maomao
