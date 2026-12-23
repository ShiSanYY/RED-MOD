#pragma once
#include "snapshot.hpp"

namespace maomao {
struct Store {
    Address actor{}, user{}, holder{}, bucket{}, slots{};
    std::uint16_t size{}, used{}, limit{};
    std::vector<Item> charms;
};
struct InventoryPair { Store client, server; Address allocator{}; std::uint64_t counter{}; };
template<class Memory> bool charm_definition(Memory& m, Address base) {
    Address table{}, rows{}, definition{}, string{}, chars{};
    std::uint32_t count{}; std::uint16_t destination{};
    constexpr char expected[] = "Pet_Bond_Amulet";
    std::array<char, sizeof(expected)> key{};
    return pointer(m, base + 0x6d69aa8, table) && read(m, table + 8, count) && count > charm_row
        && pointer(m, table + 0x58, rows) && pointer(m, rows + charm_row*8, definition)
        && pointer(m, definition + 8, string) && pointer(m, string, chars)
        && m.read(chars, key.data(), key.size()) && std::memcmp(key.data(), expected, key.size()) == 0
        && read(m, definition + 0x428, destination) && destination == 1;
}
template<class Memory> bool read_store(Memory& m, Address base, Address actor, bool server, Store& s) {
    s = {}; s.actor = actor;
    Address table{}, owner{}, back{}, array{};
    std::uint32_t count{};
    if (!named_type(m, base, actor, server ? ".?AVServerChildOnlyInGameActor@pa@@" : ".?AVClientChildOnlyInGameActor@pa@@")
        || !pointer(m, actor + 0xa0, s.user)
        || !named_type(m, base, s.user, server ? ".?AVServerUserActor@pa@@" : ".?AVClientUserActor@pa@@")
        || !pointer(m, s.user + 0xd0, back) || back != actor
        || !pointer(m, actor + 0x68, table) || !pointer(m, table + 0xb8, s.holder)
        || !named_type(m, base, s.holder, server ? ".?AVServerInventoryActorComponent@pa@@" : ".?AVClientInventoryActorComponent@pa@@")
        || !pointer(m, s.holder + 8, owner) || owner != actor
        || !pointer(m, s.holder + 0x18, array) || !read(m, s.holder + 0x20, count) || count > 64) return false;
    for (std::uint32_t i = 0; i < count; ++i) {
        Address bucket{}; std::uint16_t type{};
        if (!pointer(m, array + i*8, bucket) || !read(m, bucket + 0x10, type)) return false;
        if (type == 1) { if (s.bucket) return false; s.bucket = bucket; }
    }
    if (!s.bucket || !pointer(m, s.bucket, s.slots) || !read(m, s.bucket + 8, s.size)
        || !read(m, s.bucket + 0x12, s.used) || !read(m, s.bucket + 0x14, s.limit)
        || !s.size || s.size > 4096 || s.used > s.size || s.limit > 4096) return false;
    for (std::uint16_t i = 0; i < s.size; ++i) {
        Item item{};
        if (!read_item(m, s.slots + i*0xc8, i, item)) return false;
        if (item.row == charm_row && item.quantity > 0) s.charms.push_back(item);
    }
    return true;
}
template<class Memory> bool inventory_pair(Memory& m, Address base, const Snapshot& snapshot, InventoryPair& out, bool require_equal_used = true) {
    out = {};
    if (!read_store(m, base, snapshot.player, false, out.client) || out.client.holder != snapshot.inventory) return false;
    Address root{}, manager{}, buckets{}, values{}; std::uint32_t count{};
    if (!pointer(m, base + 0x6d69500, root) || !pointer(m, root + 8, manager)
        || !read(m, manager + 0x98, count) || count > 65536
        || !pointer(m, manager + 0xa8, buckets) || !pointer(m, manager + 0xb0, values)) return false;
    for (std::uint32_t b = 0; b < count; ++b) {
        const Address bucket = buckets + b*0x100;
        std::uint32_t n{};
        if (!read(m, bucket, n) || n > 31) return false;
        for (std::uint32_t i = 0; i < n; ++i) {
            std::array<std::uint32_t, 2> entry{};
            Address ref{}, actor{}, possessor{}, back{};
            if (!read(m, bucket + 8 + i*8, entry) || entry[1] > 1048576
                || !pointer(m, values + entry[1]*8, ref) || !pointer(m, ref + 8, actor)) return false;
            if (!pointer(m, actor + 0xa0, possessor)
                || !named_type(m, base, possessor, ".?AVServerUserActor@pa@@")
                || !pointer(m, possessor + 0xd0, back) || back != actor) continue;
            if (out.server.actor) { if (out.server.actor == actor) continue; return false; }
            if (!read_store(m, base, actor, true, out.server)) return false;
        }
    }
    Address table{}, owner{}, current{};
    if (!out.server.actor || !pointer(m, out.server.user + 0x68, table)
        || !pointer(m, table + 0x10, out.allocator)
        || !named_type(m, base, out.allocator, ".?AVServerLobbyActorComponent@pa@@")
        || !pointer(m, out.allocator + 8, owner) || owner != out.server.user
        || !read(m, out.allocator + 0x20, out.counter) || !valid_instance(out.counter)
        || out.counter >= 0x7ffffffffffffffeULL
        || !read(m, out.client.user + 0xd0, current) || current != out.client.actor
        || !read(m, out.server.user + 0xd0, current) || current != out.server.actor) return false;
    return out.client.size == out.server.size && (!require_equal_used || out.client.used == out.server.used);
}
inline const Item* exact_item(const Store& store, std::uint64_t id) {
    const Item* found{};
    for (const auto& item : store.charms) if (item.instance == id) {
        if (found || item.quantity != 1 || item.slot == no_slot) return nullptr;
        found = &item;
    }
    return found;
}
} // namespace maomao
