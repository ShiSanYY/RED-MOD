#pragma once
#include "inventory_pair.hpp"
namespace maomao {
// Provenance is recorded immediately after native ID allocation, before insertion.
// It is never reconstructed from an item type or imported into another process.
struct TemporaryOwner {
    std::uint64_t id{};
    Address client_user{}, server_user{}, allocator{};
    bool cleanup_pending{};
    void assign(const InventoryPair& pair, std::uint64_t allocated) {
        id = allocated; client_user = pair.client.user; server_user = pair.server.user;
        allocator = pair.allocator; cleanup_pending = false;
    }
    bool matches(const InventoryPair& pair) const {
        return valid_instance(id) && client_user && server_user && allocator
            && client_user == pair.client.user && server_user == pair.server.user
            && allocator == pair.allocator && pair.counter >= id;
    }
};
} // namespace maomao
