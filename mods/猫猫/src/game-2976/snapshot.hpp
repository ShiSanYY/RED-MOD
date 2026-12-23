#pragma once
#include "request.hpp"
#include <array>
#include <cstring>
#include <string_view>
#include <vector>

namespace maomao {
using Address = std::uintptr_t;
struct Snapshot {
    Address player{}, clan{}, inventory{}, cat_actor{}, pet_record{};
    std::vector<Actor> actors;
    std::vector<Pet> pets;
    std::vector<Item> bag;
    std::uint16_t bag_type{no_slot};
    bool bag_has_space{};
};
template<class Memory, class T> bool read(Memory& m, Address at, T& value) {
    return m.read(at, &value, sizeof(value));
}
template<class Memory> bool pointer(Memory& m, Address at, Address& value) {
    return read(m, at, value) && value >= 0x10000 && value < 0x800000000000ULL;
}
template<class Memory> bool named_type(Memory& m, Address base, Address object, std::string_view name) {
    Address vtable{}, col{};
    std::uint32_t type_rva{};
    std::array<char, 96> buffer{};
    if (name.size() >= buffer.size() || !pointer(m, object, vtable)
        || !pointer(m, vtable - 8, col) || !read(m, col + 12, type_rva)
        || type_rva > 0x20000000 || !m.read(base + type_rva + 16, buffer.data(), name.size() + 1)) return false;
    return std::memcmp(buffer.data(), name.data(), name.size()) == 0 && buffer[name.size()] == 0;
}
template<class Memory> bool read_item(Memory& m, Address at, std::uint16_t slot, Item& item) {
    item.slot = slot;
    return read(m, at, item.instance) && read(m, at + 8, item.row) && read(m, at + 0x10, item.quantity);
}
template<class Memory> bool cat_appearance(Memory& m, Address base, Address actor) {
    Address table{}, control{}, holder{}, string{}, buffer{};
    std::array<char, 192> path{};
    if (!pointer(m, actor + 0x68, table) || !pointer(m, table + 8 * 8, control)
        || !named_type(m, base, control, ".?AVClientCharacterControlActorComponent@pa@@")
        || !pointer(m, control + 0x40, holder) || !pointer(m, holder + 0x38, string)
        || !pointer(m, string, buffer) || !m.read(buffer, path.data(), path.size())) return false;
    const auto zero = static_cast<const char*>(std::memchr(path.data(), 0, path.size()));
    if (!zero) return false;
    const std::string_view name(path.data(), zero - path.data());
    return name.find("/cd_m0002_00_cat/") != name.npos && name.ends_with(".app_xml");
}

// Read-only adapter shared by the local live probe and the future ASI.
// The caller must independently check the EXE hash before using these offsets.
template<class Memory> bool capture(Memory& m, Address base, Snapshot& out) {
    out = {};
    Address world{}, manager{}, user{}, table{}, records{}, actor_array{}, buckets{}, bag{};
    std::uint32_t count{}, capacity{}, bucket_count{};
    Address clan_owner{};
    if (!pointer(m, base + 0x6d69190, world) || !pointer(m, world + 0x30, manager)
        || !named_type(m, base, manager, ".?AVClientActorManager@pa@@")
        || !pointer(m, manager + 0x58, user) || !pointer(m, user + 0xd8, out.player)
        || !named_type(m, base, out.player, ".?AVClientChildOnlyInGameActor@pa@@")
        || !pointer(m, out.player + 0x68, table) || !pointer(m, table + 0x110, out.clan)
        || !named_type(m, base, out.clan, ".?AVClientMercenaryClanActorComponent@pa@@")
        || !pointer(m, out.clan + 8, clan_owner) || clan_owner != out.player
        || !pointer(m, out.clan + 0x18, records) || !read(m, out.clan + 0x20, count)
        || count > 128) return false;
    std::vector<Address> record_addresses;
    for (std::uint32_t i = 0; i < count; ++i) {
        Address rec{}, gear{};
        Pet pet{};
        std::uint16_t gear_count{};
        if (!pointer(m, records + i * 8, rec) || !read(m, rec + 0x28, pet.instance)
            || !read(m, rec + 0x50, pet.actor_identity) || !read(m, rec + 0x148, pet.deployed_slot)) return false;
        if (!pet.actor_identity || pet.deployed_slot == no_slot) continue;
        if (!pointer(m, rec + 0x150, gear) || !read(m, rec + 0x158, gear_count)
            || gear_count <= charm_slot || gear_count > 64
            || !read_item(m, gear + charm_slot * 0xc8, charm_slot, pet.charm_equipment)) return false;
        out.pets.push_back(pet);
        record_addresses.push_back(rec);
    }
    if (!pointer(m, manager + 0x248, actor_array) || !read(m, manager + 0x254, capacity)
        || capacity == 0 || capacity > 8192) return false;
    std::vector<Address> seen;
    for (std::uint32_t i = 0; i < capacity; ++i) {
        Address actor{};
        std::uint32_t identity{};
        if (!pointer(m, actor_array + i * 8, actor) || !read(m, actor + 0x60, identity)) continue;
        bool owned = false, duplicate = false;
        for (const auto& pet : out.pets) if (pet.actor_identity == identity) owned = true;
        if (!owned) continue;
        for (const auto prior : seen) if (prior == actor) duplicate = true;
        if (duplicate) continue;
        seen.push_back(actor);
        if (!named_type(m, base, actor, ".?AVClientChildOnlyInGameActor@pa@@")
            || !cat_appearance(m, base, actor)) continue;
        out.actors.push_back({identity, true});
        out.cat_actor = actor;
        for (std::size_t n = 0; n < out.pets.size(); ++n)
            if (out.pets[n].actor_identity == identity) out.pet_record = record_addresses[n];
    }
    if (!pointer(m, table + 0xb8, out.inventory)
        || !named_type(m, base, out.inventory, ".?AVClientInventoryActorComponent@pa@@")
        || !pointer(m, out.inventory + 0x18, buckets)
        || !read(m, out.inventory + 0x20, bucket_count) || bucket_count > 64) return false;
    for (std::uint32_t i = 0; i < bucket_count; ++i) {
        Address candidate{};
        std::uint16_t type{};
        if (!pointer(m, buckets + i * 8, candidate) || !read(m, candidate + 0x10, type)) return false;
        if (type == 1) { if (bag) return false; bag = candidate; out.bag_type = type; }
    }
    Address slots{};
    std::uint16_t size{}, used{}, limit{};
    if (!bag || !pointer(m, bag, slots) || !read(m, bag + 8, size)
        || !read(m, bag + 0x12, used) || !read(m, bag + 0x14, limit)
        || !size || size > 4096 || used > size || limit > 4096) return false;
    out.bag_has_space = used < limit;
    for (std::uint16_t i = 0; i < size; ++i) {
        Item item{};
        if (!read_item(m, slots + i * 0xc8, i, item)) return false;
        if (item.row == charm_row) out.bag.push_back(item);
    }
    Address current{};
    if (!read(m, base + 0x6d69190, current) || current != world
        || !read(m, user + 0xd8, current) || current != out.player
        || !read(m, out.clan + 0x18, current) || current != records
        || !read(m, manager + 0x248, current) || current != actor_array
        || !read(m, bag, current) || current != slots) return false;
    for (std::size_t i = 0; i < out.pets.size(); ++i) {
        std::uint64_t instance{};
        std::uint32_t identity{};
        std::uint16_t deployed{};
        if (!read(m, record_addresses[i] + 0x28, instance) || instance != out.pets[i].instance
            || !read(m, record_addresses[i] + 0x50, identity) || identity != out.pets[i].actor_identity
            || !read(m, record_addresses[i] + 0x148, deployed) || deployed != out.pets[i].deployed_slot) return false;
    }
    return true;
}
} // namespace maomao
