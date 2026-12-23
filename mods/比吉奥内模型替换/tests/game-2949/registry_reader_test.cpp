#include "registry_reader.hpp"
#include <cassert>
#include <cstdint>
#include <cstring>

struct Reader {
    bool read(std::uintptr_t address, void* out, std::size_t size) {
        std::memcpy(out, reinterpret_cast<const void*>(address), size);
        return true;
    }
};
struct Wrapper { unsigned char reserved[0x18]{}; char name[96]{}; };
struct PointerWrapper { std::uintptr_t ptr{}; std::uint32_t length{}; unsigned char reserved[0x0c]{}; char inline_name[96]{}; };
struct Entry { std::uintptr_t hash{}, key{}, metadata{}; };

int main() {
    Wrapper key{}, metadata{};
    std::strcpy(key.name, "bjan_cd_phm_00_hel_00_0354_01_c_bjanhelm");
    std::strcpy(metadata.name, "wrong_metadata_name");
    Entry entry{0, reinterpret_cast<std::uintptr_t>(&key), reinterpret_cast<std::uintptr_t>(&metadata)};
    Reader reader;
    std::uintptr_t wrapper{};
    char name[128]{};
    assert(bijiaonei::registry_key(reader, reinterpret_cast<std::uintptr_t>(&entry), wrapper));
    assert(wrapper == reinterpret_cast<std::uintptr_t>(&key));
    assert(bijiaonei::prefab_name(reader, wrapper, name, sizeof(name)));
    assert(std::strcmp(name, key.name) == 0);
    assert(std::strcmp(name, metadata.name) != 0);
    assert(!bijiaonei::prefab_name(reader, wrapper, name, 5));
    const char source[] = "cd_phm_00_hel_00_0451_dd";
    PointerWrapper attached{reinterpret_cast<std::uintptr_t>(source), sizeof(source) - 1};
    assert(bijiaonei::prefab_name(reader, reinterpret_cast<std::uintptr_t>(&attached), name, sizeof(name)));
    assert(std::strcmp(name, source) == 0);
}
