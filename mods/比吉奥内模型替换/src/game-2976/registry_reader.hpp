#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace bijiaonei {
// AppearanceTableLoader entries point to a KEY wrapper at +0x08. The prefab
// name is inline at wrapper+0x18; entry+0x10 is metadata, not a wrapper name.
template<class Reader>
bool prefab_name(Reader& reader, std::uintptr_t wrapper, char* out, std::size_t cap) {
    if (wrapper < 0x10000 || cap < 2) return false;
    const auto limit = std::min<std::size_t>(cap - 1, 96);
    for (std::size_t offset = 0; offset < limit;) {
        const auto size = std::min<std::size_t>(16, limit - offset);
        if (!reader.read(wrapper + 0x18 + offset, out + offset, size)) break;
        if (const auto* end = static_cast<const char*>(std::memchr(out + offset, 0, size))) {
            if (end != out) return true;
            break;
        }
        offset += size;
    }
    // Runtime-attached wrappers can carry the name only through +0x00/+0x08.
    // Registry keys carry it inline at +0x18. Both layouts were observed in
    // build 2850; never treat an arbitrary pointer as a name without bounds.
    std::uintptr_t ptr{};
    std::uint32_t length{};
    if (!reader.read(wrapper, &ptr, sizeof(ptr)) ||
        !reader.read(wrapper + 8, &length, sizeof(length)) ||
        ptr < 0x10000 || length == 0 || length >= cap || length > 96 ||
        !reader.read(ptr, out, length)) return false;
    if (std::memchr(out, 0, length)) return false;
    out[length] = 0;
    return true;
}

template<class Reader>
bool registry_key(Reader& reader, std::uintptr_t entry, std::uintptr_t& wrapper) {
    return reader.read(entry + 0x08, &wrapper, sizeof(wrapper)) && wrapper >= 0x10000;
}
}
