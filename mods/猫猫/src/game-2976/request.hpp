#pragma once
#include <cstdint>
#include <span>

namespace maomao {
constexpr std::uint16_t charm_row = 6221;
constexpr std::uint16_t charm_slot = 2;
constexpr std::uint16_t no_slot = 0xffff;

struct Item {
    std::uint64_t instance{};
    std::uint16_t row{no_slot};
    std::int64_t quantity{};
    std::uint16_t slot{no_slot};
};
struct Actor {
    std::uint32_t identity{};
    bool cat{}; // Supplied only after the live appearance path is verified.
};
struct Pet {
    std::uint64_t instance{};
    std::uint32_t actor_identity{}; // Native record +0x50, full 32-bit handle.
    std::uint16_t deployed_slot{no_slot}; // +0x148 is NOT an actor handle.
    Item charm_equipment{};
};
enum class Operation { none, equip, unequip, create_one };
enum class Reason { ready, invalid_snapshot, no_cat, ambiguous_cat, invalid_item, other_charm, bag_full };
struct Request {
    Operation operation{Operation::none};
    Reason reason{Reason::invalid_snapshot};
    std::uint64_t pet_instance{};
    std::uint32_t actor_identity{};
    std::uint64_t item_instance{};
    std::uint16_t inventory_type{no_slot};
    std::uint16_t slot{no_slot};
};

constexpr bool valid_instance(std::uint64_t value) {
    return value != 0 && value != UINT64_MAX;
}

// Called from a future game-thread adapter with one freshly validated snapshot.
// This function does not touch the game or turn a stale snapshot into authority.
inline Request choose_request(std::span<const Actor> actors, std::span<const Pet> pets,
                              std::span<const Item> bag, std::uint16_t bag_type,
                              bool snapshot_valid, bool bag_has_space) {
    Request out{};
    if (!snapshot_valid || bag_type == no_slot) return out;
    const Pet* selected = nullptr;
    for (const auto& pet : pets) {
        if (!pet.actor_identity || pet.deployed_slot == no_slot || !valid_instance(pet.instance)) continue;
        unsigned matches = 0;
        for (const auto& actor : actors)
            if (actor.cat && actor.identity == pet.actor_identity) ++matches;
        if (!matches) continue;
        if (matches != 1 || selected) { out.reason = Reason::ambiguous_cat; return out; }
        selected = &pet;
    }
    if (!selected) { out.reason = Reason::no_cat; return out; }
    out.pet_instance = selected->instance;
    out.actor_identity = selected->actor_identity;
    out.inventory_type = bag_type;
    const auto& equipped = selected->charm_equipment;
    if (equipped.row != no_slot) {
        if (equipped.row != charm_row) { out.reason = Reason::other_charm; return out; }
        if (equipped.slot != charm_slot || equipped.quantity != 1 || !valid_instance(equipped.instance)) {
            out.reason = Reason::invalid_item; return out;
        }
        out.operation = Operation::unequip;
        out.reason = Reason::ready;
        out.item_instance = equipped.instance;
        out.slot = charm_slot;
        return out;
    }
    for (const auto& item : bag) {
        if (item.row != charm_row) continue;
        if (!valid_instance(item.instance) || item.quantity != 1 || item.slot == no_slot) {
            out.reason = Reason::invalid_item; return out;
        }
        out.operation = Operation::equip;
        out.reason = Reason::ready;
        out.item_instance = item.instance;
        out.slot = item.slot;
        return out;
    }
    out.reason = bag_has_space ? Reason::ready : Reason::bag_full;
    if (bag_has_space) out.operation = Operation::create_one;
    return out;
}

// Cleanup is permitted only for the item this Mod created, after unequip is
// confirmed. A missing/changed save scope cannot authorize deletion.
struct TemporaryCharm {
    std::uint64_t instance{};
    std::uint64_t scope{};
};
inline bool may_remove_temporary(TemporaryCharm created, std::uint64_t live_scope,
                                 const Item& returned_to_bag, bool unequip_confirmed) {
    return unequip_confirmed && created.scope != 0 && live_scope == created.scope
        && valid_instance(created.instance) && returned_to_bag.instance == created.instance
        && returned_to_bag.row == charm_row && returned_to_bag.quantity == 1
        && returned_to_bag.slot != no_slot;
}
} // namespace maomao
