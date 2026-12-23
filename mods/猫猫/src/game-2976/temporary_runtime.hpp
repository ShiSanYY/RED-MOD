#pragma once
#include "inventory_api.hpp"
#include "temporary_owner.hpp"

namespace maomao {
// Uses the game executable's TLS block. Offset 0x1ec is verified in native
// item initialization 2350080 -> f008dc0, not the outdated upstream 0x1f2.
class Realm {
    std::uint8_t* flag{};
    std::uint8_t previous{};
public:
    template<class Memory> Realm(Memory& m, bool server) {
        using Query = LONG (NTAPI*)(HANDLE, ULONG, PVOID, ULONG, PULONG);
        const auto query = reinterpret_cast<Query>(GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "NtQueryInformationThread"));
        std::array<std::uint8_t, 48> info{};
        Address teb{}, array{}, tls{};
        if (!query || query(GetCurrentThread(), 0, info.data(), ULONG(info.size()), nullptr) < 0) return;
        std::memcpy(&teb, info.data() + 8, 8);
        if (!pointer(m, teb + 0x58, array) || !pointer(m, array, tls)
            || !read(m, tls + 0x1ec, previous) || previous > 1) return;
        flag = reinterpret_cast<std::uint8_t*>(tls + 0x1ec);
        *flag = server ? 1 : 0;
    }
    ~Realm() { if (flag) *flag = previous; }
    explicit operator bool() const { return flag != nullptr; }
    Realm(const Realm&) = delete;
};

struct TemporaryRuntime {
    InventoryApi api{};
    TemporaryOwner owned{};
    bool ready{};
    std::int32_t last_error{};
    unsigned stage{};
    std::uint64_t last_allocated{};
    template<class Memory> bool clear(Memory& m, Address base, const Snapshot& snapshot) {
        if (!ready || !owned.id) return false;
        InventoryPair pair;
        if (!inventory_pair(m, base, snapshot, pair, false) || !owned.matches(pair)) return false;
        // Must be back in a bag. Never delete a currently equipped instance.
        for (const auto& pet : snapshot.pets)
            if (pet.charm_equipment.instance == owned.id && pet.charm_equipment.row == charm_row) return false;
        owned.cleanup_pending = true;
        for (unsigned side = 0; side < 2; ++side) {
            Store live;
            const bool server = side == 0;
            const auto& expected = server ? pair.server : pair.client;
            if (!read_store(m, base, expected.actor, server, live) || live.user != expected.user
                || live.holder != expected.holder) return false;
            if (!exact_item(live, owned.id)) {
                // Absence permits completion, but an invalid/duplicate matching ID does not.
                for (const auto& item : live.charms) if (item.instance == owned.id) return false;
                continue;
            }
            std::int32_t error{};
            Realm realm(m, server);
            if (!realm || !api.erase(live, owned.id, error)) return false;
        }
        InventoryPair after;
        if (!inventory_pair(m, base, snapshot, after) || !owned.matches(after)) return false;
        for (const auto& s : {&after.client, &after.server})
            for (const auto& item : s->charms) if (item.instance == owned.id) return false;
        owned = {};
        return true;
    }
    template<class Memory> bool create(Memory& m, Address base, const Snapshot& snapshot) {
        stage = 1; last_error = 0; last_allocated = 0;
        if (!ready || owned.id) return false;
        InventoryPair pair;
        if (!inventory_pair(m, base, snapshot, pair) || !pair.client.charms.empty() || !pair.server.charms.empty()
            || pair.client.used >= pair.client.limit || pair.server.used >= pair.server.limit) return false;
        for (const auto& pet : snapshot.pets)
            if (pet.charm_equipment.row == charm_row) return false;
        stage = 2;
        if (!charm_definition(m, base)) {
            // The native getter may lazily initialize the definition cache.
            using GetDefinition = Address (*)(const std::uint16_t*);
            reinterpret_cast<GetDefinition>(base + 0x38ab60)(&charm_row);
            if (!charm_definition(m, base)) return false;
        }
        // Same allocator instruction as 2a71456. The game's counter supplies the ID.
        const auto id = static_cast<std::uint64_t>(InterlockedIncrement64(reinterpret_cast<volatile LONG64*>(pair.allocator + 0x20)));
        last_allocated = id; stage = 3;
        owned.assign(pair, id);
        if (!valid_instance(id) || id <= pair.counter) return false;
        bool server_ok{}, client_ok{};
        stage = 4;
        { Realm realm(m, true); if (realm) server_ok = api.add(pair.server, id, last_error); }
        if (server_ok) { stage = 5; Realm realm(m, false); if (realm) client_ok = api.add(pair.client, id, last_error); }
        InventoryPair after;
        if (!server_ok || !client_ok || !inventory_pair(m, base, snapshot, after)
            || !owned.matches(after) || !exact_item(after.client, id) || !exact_item(after.server, id)) {
            owned.cleanup_pending = true;
            clear(m, base, snapshot);
            return false;
        }
        stage = 6;
        return true;
    }
};
} // namespace maomao
