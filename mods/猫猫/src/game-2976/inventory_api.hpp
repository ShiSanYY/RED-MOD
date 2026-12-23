#pragma once
#include "inventory_pair.hpp"
#include <cstring>

namespace maomao {
struct NativeVector { Address data{}; std::uint32_t count{}, capacity{}; };
static_assert(sizeof(NativeVector) == 16);
// Verified against native call sequence 2a71440..2a715ae, build 2850.
struct InventoryApi {
    using Ctor = Address (*)(void*, const std::uint16_t*, std::int64_t);
    using Dtor = void (*)(void*);
    using Plan = std::int32_t* (*)(Address, std::int32_t*, Address, const NativeVector*, std::uint16_t,
                                   NativeVector*, std::uint8_t, std::uint8_t, std::uint8_t);
    using Commit = std::int32_t* (*)(Address, std::int32_t*, const void*, std::uint16_t);
    using Remove = std::int32_t* (*)(Address, std::int32_t*, std::uint16_t, std::uint16_t, std::int64_t);
    Ctor ctor{}; Dtor dtor{}; Plan plan{}; Commit commit{}; Dtor free{}; Remove remove{};

    // Caller owns realm selection, identity allocation and live-store guards.
    bool add(const Store& store, std::uint64_t id, std::int32_t& error) const {
        error = -1;
        if (!ctor || !dtor || !plan || !commit || !free || !valid_instance(id)
            || !store.actor || !store.holder || !store.bucket || store.used >= store.limit) return false;
        alignas(16) std::array<std::uint8_t, 0xc8> value{};
        ctor(value.data(), &charm_row, 1);
        struct Destroy { const InventoryApi& api; void* value; ~Destroy() { api.dtor(value); } } destroy{*this, value.data()};
        std::memcpy(value.data(), &id, sizeof(id));
        const std::uint16_t subtype = 0;
        std::memcpy(value.data() + 0xa, &subtype, sizeof(subtype));
        NativeVector input{reinterpret_cast<Address>(value.data()), 1, 1}, output{};
        struct Release { const InventoryApi& api; NativeVector& out; ~Release() { api.free(&out); } } release{*this, output};
        const auto result = plan(store.bucket, &error, store.actor, &input, 0, &output, 0, 0, 1);
        if (result != &error || error || !output.data || output.count != 1 || output.capacity < 1) return false;
        // No merging: a charm is one non-stackable item, and its exact ID must survive planning.
        std::uint64_t planned_id{}; std::uint16_t row{}, slot{}; std::int64_t quantity{};
        const auto placement = reinterpret_cast<const std::uint8_t*>(output.data);
        std::memcpy(&planned_id, placement, 8); std::memcpy(&row, placement + 8, 2);
        std::memcpy(&quantity, placement + 0x10, 8); std::memcpy(&slot, placement + 0xd8, 2);
        if (planned_id != id || row != charm_row || quantity != 1 || slot >= store.size) return false;
        return commit(store.holder, &error, placement, slot) == &error && error == 0;
    }
    bool erase(const Store& store, std::uint64_t owned_id, std::int32_t& error) const {
        error = -1;
        const auto item = exact_item(store, owned_id);
        if (!remove || !valid_instance(owned_id) || !item || !store.holder) return false;
        // Native 2078980 reduces quantity, destroys the emptied item, adjusts used slots.
        return remove(store.holder, &error, 1, item->slot, 1) == &error && error == 0;
    }
};
} // namespace maomao
