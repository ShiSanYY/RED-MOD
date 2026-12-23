#include "inventory_api.hpp"
#include "temporary_owner.hpp"
#include <cassert>
#include <cstdio>
using namespace maomao;
alignas(16) std::array<std::uint8_t, 0xe0> placement{};
unsigned constructed{}, destroyed{}, freed{}, committed{}, removed{}, checks{};
bool wrong_id{}, multiple{}, plan_error{};
constexpr std::uint64_t created = 0x1000007b3ULL;
Address ctor(void* p, const std::uint16_t* row, std::int64_t qty) {
    assert(*row == charm_row && qty == 1); ++constructed;
    std::memcpy(static_cast<char*>(p) + 8, row, 2);
    std::memcpy(static_cast<char*>(p) + 16, &qty, 8); return reinterpret_cast<Address>(p);
}
void dtor(void*) { ++destroyed; }
void free_vector(void* p) { ++freed; *static_cast<NativeVector*>(p) = {}; }
std::int32_t* plan(Address bucket, std::int32_t* error, Address actor, const NativeVector* input,
                   std::uint16_t slot, NativeVector* output, std::uint8_t a, std::uint8_t b, std::uint8_t c) {
    assert(bucket == 0x30000 && actor == 0x10000 && input->count == 1 && input->capacity == 1);
    assert(slot == 0 && a == 0 && b == 0 && c == 1);
    std::memcpy(placement.data(), reinterpret_cast<void*>(input->data), 0xc8);
    if (wrong_id) placement[0] ^= 1;
    const std::uint16_t destination = 28;
    std::memcpy(placement.data() + 0xd8, &destination, 2);
    *output = {reinterpret_cast<Address>(placement.data()), multiple ? 2u : 1u, 2};
    *error = plan_error ? 123 : 0; return error;
}
std::int32_t* commit(Address holder, std::int32_t* error, const void* p, std::uint16_t slot) {
    assert(holder == 0x20000 && p == placement.data() && slot == 28);
    std::uint64_t id{}; std::memcpy(&id, p, 8); assert(id == created);
    ++committed; *error = 0; return error;
}
std::int32_t* remove(Address holder, std::int32_t* error, std::uint16_t bucket, std::uint16_t slot, std::int64_t qty) {
    assert(holder == 0x20000 && bucket == 1 && slot == 29 && qty == 1);
    ++removed; *error = 0; return error;
}
void check(bool condition) { ++checks; assert(condition); }
int main() {
    InventoryApi api{ctor, dtor, plan, commit, free_vector, remove};
    Store store; store.actor = 0x10000; store.holder = 0x20000; store.bucket = 0x30000;
    store.size = 100; store.used = 10; store.limit = 20;
    std::int32_t error{};
    check(api.add(store, created, error));
    check(constructed == 1 && destroyed == 1 && freed == 1 && committed == 1);
    wrong_id = true; check(!api.add(store, created, error)); wrong_id = false;
    multiple = true; check(!api.add(store, created, error)); multiple = false;
    plan_error = true; check(!api.add(store, created, error)); plan_error = false;
    check(constructed == 4 && destroyed == 4 && freed == 4 && committed == 1);
    store.used = store.limit; check(!api.add(store, created, error)); store.used = 10;
    store.charms = {{0x7b3, charm_row, 1, 28}};
    check(!api.erase(store, created, error) && removed == 0); // low-bit collision with original
    store.charms.push_back({created, charm_row, 1, 29});
    check(api.erase(store, created, error) && removed == 1);
    store.charms.push_back({created, charm_row, 1, 30});
    check(!api.erase(store, created, error) && removed == 1); // ambiguity
    InventoryPair pair; pair.client.user = 10; pair.server.user = 20; pair.allocator = 30; pair.counter = created;
    TemporaryOwner token; token.assign(pair, created);
    check(token.matches(pair));
    pair.server.user = 21; check(!token.matches(pair)); pair.server.user = 20;
    pair.counter = created - 1; check(!token.matches(pair));
    std::printf("%u inventory ABI/provenance checks passed; local stubs only\n", checks);
}
