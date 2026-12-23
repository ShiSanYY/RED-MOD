#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/native_player_reader.hpp"

#include <cassert>
#include <cstdint>
#include <cstring>
#include <unordered_map>

struct Memory {
    std::unordered_map<std::uintptr_t, std::uint8_t> bytes;
    template<class T> void put(std::uintptr_t address, const T& value) {
        const auto* source = reinterpret_cast<const std::uint8_t*>(&value);
        for (std::size_t index = 0; index < sizeof(value); ++index)
            bytes[address + index] = source[index];
    }
    static bool read(void* context, std::uintptr_t address,
                     void* output, std::size_t size) {
        const auto& memory = *static_cast<Memory*>(context);
        auto* destination = static_cast<std::uint8_t*>(output);
        for (std::size_t index = 0; index < size; ++index) {
            auto found = memory.bytes.find(address + index);
            if (found == memory.bytes.end()) return false;
            destination[index] = found->second;
        }
        return true;
    }
};

int main() {
    constexpr std::uintptr_t base = 0x140000000;
    constexpr std::uintptr_t root = 0x100000001000;
    constexpr std::uintptr_t client_manager = 0x100000002000;
    constexpr std::uintptr_t client_user = 0x100000003000;
    constexpr std::uintptr_t manager_root = 0x100000004000;
    constexpr std::uintptr_t manager = 0x100000005000;
    constexpr std::uintptr_t table = 0x100000006000;
    constexpr std::uintptr_t values = 0x100000007000;
    constexpr std::uintptr_t node = 0x100000008000;
    constexpr std::uintptr_t server_user = 0x100000009000;
    constexpr std::uintptr_t actor = 0x10000000a000;
    constexpr std::uintptr_t components = 0x10000000b000;
    constexpr std::uintptr_t transform = 0x10000000c000;
    constexpr std::uint32_t entity = 0x90000005;
    Memory memory;
    memory.put(base + 0x6d694f8, root);
    memory.put(root + 8, client_manager);
    memory.put(client_manager + 0x58, client_user);
    memory.put(client_user, base + 0x55b59f0);
    memory.put(client_user + 0x60, entity);
    memory.put(base + 0x6d69500, manager_root);
    memory.put(manager_root + 8, manager);
    memory.put(manager, base + 0x5b25988);
    memory.put(manager + 0x98, std::uint32_t{16});
    memory.put(manager + 0x9c, std::uint32_t{1});
    memory.put(manager + 0xa8, table);
    memory.put(manager + 0xb0, values);
    memory.put(table + 5 * 0x100ULL, std::uint32_t{1});
    memory.put(table + 5 * 0x100ULL + 8, std::uint32_t{5});
    memory.put(table + 5 * 0x100ULL + 12, std::uint32_t{2});
    memory.put(values + 2 * 8ULL, node);
    memory.put(node + 4, std::uint32_t{5});
    memory.put(node + 8, server_user);
    memory.put(server_user, base + 0x5b257a8);
    memory.put(server_user + 0x60, entity);
    memory.put(server_user + 0xd0, actor);
    memory.put(actor, base + 0x5b1e2b0);
    memory.put(actor + 0x68, components);
    memory.put(components + 0x1a0, transform);
    memory.put(transform, base + 0x5b2cf60);
    std::array<std::uint8_t, 44> position{};
    const std::array<float, 3> local{-897.2373f, 900.5023f, 435.9771f};
    const std::array<std::int16_t, 2> tiles{-10, 0};
    std::memcpy(position.data() + 0x1c, local.data(), sizeof(local));
    std::memcpy(position.data() + 0x28, tiles.data(), sizeof(tiles));
    memory.put(transform + 0x98, position);
    const xunlu::NativeMemoryReader reader{&memory, &Memory::read};
    const auto found = xunlu::read_native_player_2976(base, true, reader);
    assert(found && found->entity == entity);
    assert(std::abs(found->world[0] + 10897.2373f) < 0.01f);
    assert(std::abs(found->world[1] - 900.5023f) < 0.01f);
    assert(std::abs(found->world[2] - 435.9771f) < 0.01f);
    assert(!xunlu::read_native_player_2976(base, false, reader));
    memory.put(actor, base + 0x5b1e2b1);
    assert(!xunlu::read_native_player_2976(base, true, reader));
}
