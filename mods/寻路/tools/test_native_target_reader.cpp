#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/native_target_reader.hpp"

#include <cassert>
#include <fstream>
#include <iterator>
#include <map>
#include <vector>

namespace {
constexpr std::uintptr_t base = 0x0000020000000000ULL;
constexpr std::uintptr_t root = 0x0000030000000000ULL;
constexpr std::uintptr_t record = 0x0000040000000000ULL;

struct Memory {
    std::map<std::uintptr_t, std::vector<std::uint8_t>> entries;
    bool mutate_record = false;
    int record_reads = 0;
};

bool read(void* context, std::uintptr_t address, void* output, std::size_t size) {
    auto& memory = *static_cast<Memory*>(context);
    const auto it = memory.entries.find(address);
    if (it == memory.entries.end() || it->second.size() != size) return false;
    std::memcpy(output, it->second.data(), size);
    if (address == record && memory.mutate_record && ++memory.record_reads == 1)
        memory.entries[record][0x3c] ^= 1;
    return true;
}

std::vector<std::uint8_t> pointer_bytes(std::uintptr_t pointer) {
    std::vector<std::uint8_t> result(sizeof(pointer));
    std::memcpy(result.data(), &pointer, sizeof(pointer));
    return result;
}
}  // namespace

int main(int argc, char** argv) {
    assert(argc == 3);
    std::ifstream active_input(argv[1], std::ios::binary);
    const std::vector<std::uint8_t> active{
        std::istreambuf_iterator<char>(active_input), std::istreambuf_iterator<char>()};
    std::ifstream clear_input(argv[2], std::ios::binary);
    const std::vector<std::uint8_t> cleared{
        std::istreambuf_iterator<char>(clear_input), std::istreambuf_iterator<char>()};
    assert(active.size() == 0x3d && cleared.size() == 0x3d);

    Memory memory{{{base + 0x6d691e8, pointer_bytes(root)},
                   {root + 0xa8, pointer_bytes(record)}, {record, active}}};
    const xunlu::NativeMemoryReader reader{&memory, read};
    auto state = xunlu::read_native_map_destination_2976(base, true, reader);
    assert(state && state->active && state->event_type == 21);
    assert(!xunlu::read_native_map_destination_2976(base, false, reader));

    memory.entries[record] = cleared;
    state = xunlu::read_native_map_destination_2976(base, true, reader);
    assert(state && !state->active);

    memory.entries[base + 0x6d691e8] = pointer_bytes(0);
    assert(!xunlu::read_native_map_destination_2976(base, true, reader));
    memory.entries[base + 0x6d691e8] = pointer_bytes(root);

    memory.entries[record] = active;
    memory.mutate_record = true;
    memory.record_reads = 0;
    assert(!xunlu::read_native_map_destination_2976(base, true, reader));
}
