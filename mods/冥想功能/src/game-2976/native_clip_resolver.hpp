#pragma once
#include "native_clip_trial.hpp"
#include "dance_catalog.hpp"
#include <array>
#include <cstring>
#include <string_view>

namespace meditation::native {
using Address = std::uintptr_t;
enum class TrialClip : std::uint32_t {
    SitDown = 1, Seated = 2, StandUp = 3,
    Dance00 = 10, Dance01 = 11, Dance02 = 12, Dance03 = 13, Dance04 = 14
};
inline bool is_dance(TrialClip clip) {
    return std::uint32_t(clip) >= 10 && std::uint32_t(clip) <= 14;
}
inline bool valid_trial_choice(std::uint32_t choice) {
    return (choice >= 1 && choice <= 3) || is_dance(TrialClip(choice));
}
inline std::uint32_t name_hash(std::string_view data);
struct ClipSpec { std::string_view path; std::uint32_t key; };
inline ClipSpec clip_spec(TrialClip clip) {
    switch (clip) {
    case TrialClip::SitDown: return {"character/motion/1_pc/1_phm/cd_phm_basic_00_00_sit_std_meditation_stt_02.paa", 0x377b9c4d};
    case TrialClip::Seated: return {"character/motion/1_pc/1_phm/cd_phm_basic_00_00_sit_std_meditation_ing_02.paa", 0x5423917c};
    case TrialClip::StandUp: return {"character/motion/1_pc/1_phm/cd_phm_basic_00_00_sit_std_meditation_end_02.paa", 0x27ebe9cc};
    default: break;
    }
    if (is_dance(clip)) {
        const auto path = dance_pairs[std::uint32_t(clip) - 10].body;
        return {path, name_hash(path)};
    }
    return {};
}

// Transcription of 12D5630, checked against recorded full resource names.
inline std::uint32_t name_hash(std::string_view data) {
    auto rot = [](std::uint32_t x, unsigned n) { return (x << n) | (x >> (32 - n)); };
    auto word = [](std::string_view s) {
        std::uint32_t x = 0;
        for (std::size_t i = 0; i < s.size() && i < 4; ++i) x |= std::uint32_t(std::uint8_t(s[i])) << (8 * i);
        return x;
    };
    std::uint32_t a = std::uint32_t(data.size()) - 0x2145e233u, b = a, c = a;
    while (data.size() > 12) {
        a += word(data.substr(0,4)); b += word(data.substr(4,4)); c += word(data.substr(8,4));
        a = (a-c)^rot(c,4); c += b; b = (b-a)^rot(a,6); a += c;
        c = (c-b)^rot(b,8); b += a; a = (a-c)^rot(c,16); c += b;
        b = (b-a)^rot(a,19); a += c; c = (c-b)^rot(b,4); b += a;
        data.remove_prefix(12);
    }
    if (data.empty()) return c;
    a += word(data.substr(0,4));
    if (data.size()>4) b += word(data.substr(4,4));
    if (data.size()>8) c += word(data.substr(8,4));
    c = (c^b)-rot(b,14); a = (a^c)-rot(c,11); b = (b^a)-rot(a,25);
    c = (c^b)-rot(b,16); a = (a^c)-rot(c,4); b = (b^a)-rot(a,14);
    return (c^b)-rot(b,24);
}

struct ResolveFailure {};
// All reads use a supplied bounded memory reader (ReadProcessMemory on SELF in
// the DLL). No dereferencing game pointers in generic code, no remote process.
template<class Memory> class ClipResolver {
public:
    ClipResolver(Memory& memory, Address base) : memory_(memory), base_(base) {}
    // Collection for normal lookup; the clip itself for receiver-cached dance.
    // Both use the verified native reference wrapper, never a raw stage owner.
    struct Result { Address world, actor, complete, keep_alive_reference; SelectedClip clip; };
    Result resolve(Address incoming_owner, const Request98& source, TrialClip choice) {
        auto target = clip_spec(choice);
        require(!target.path.empty() && name_hash(target.path) == target.key);
        const auto world = ptr(base_ + 0x6d69190);
        const auto manager = ptr(world + 0x30), user = ptr(manager + 0x58);
        type(user, ".?AVClientUserActor@pa@@");
        const auto actor = ptr(user + 0xd8);
        type(actor, ".?AVClientChildOnlyInGameActor@pa@@");
        const auto table = ptr(actor + 0x68), controller = ptr(table + 0x40);
        type(controller, ".?AVClientCharacterControlActorComponent@pa@@");
        const auto member = ptr(controller + 0x130), owner = ptr(member), state = ptr(owner + 8);
        const auto reference = ptr(state + 0x50), subobject = ptr(reference + 8);
        require(value<std::uint8_t>(subobject + 0x15) == 0);
        const auto complete = subobject - 0x28;
        require(complete == incoming_owner);
        const auto player = ptr(complete + 0x200);
        require(value<std::uint8_t>(player + 0x15) == 0);
        // Require the exact normal standing source names actually observed for
        // Kliff. Combat/other-character/preview/cinematic sources are not trials.
        check_resource(Address(source.clip.resource));
        const auto source_name = name(ptr(Address(source.clip.resource) + 0x18));
        require(source_name.key == source.clip.name_key && standing(source_name.text()));
        const auto control = ptr(controller + 0xe8), holder = ptr(control + 0x88);
        const auto holder_member = ptr(holder + 0x130), holder_owner = ptr(holder_member);
        require(ptr(holder_owner + 8) == state);
        Address keep_alive = 0, namespace_ptr = 0, resource = 0;
        if (is_dance(choice)) {
            require(source.channel >= 0 && source.channel <= 1);
            // 9D7CF0 normal branch, observed with native active_03. This finds
            // only the exact currently retained dance; it does not load a
            // missing clip or claim that all five variants are ready.
            const auto receiver = ptr(holder + 0x110);
            resource = ptr(receiver + 0xd8);
            check_resource(resource);
            const auto candidate = name(ptr(resource + 0x18));
            require(candidate.key == target.key && candidate.text() == target.path);
            const auto chart = ptr(controller + 0x70 + unsigned(source.channel) * 8);
            type(chart, ".?AVActionChartPackageSet@pa@@");
            const auto package = ptr(chart + 0x48);
            type(package, ".?AVActionChartPackage_BaseData@pa@@");
            require(checked<std::uint8_t>(package + 0x2a6) == 0
                && checked<std::uint8_t>(package + 0x2a7) == 0);
            namespace_ptr = ptr(package + 0x18);
            require(name(namespace_ptr).text() == "SeqBodyAnimationActionChartPackage");
            keep_alive = resource;
        } else {
        const auto pool = ptr(state + 0x98), collections = ptr(pool + 0x30);
        const auto count = checked<std::uint32_t>(pool + 0x38);
        require(count > 0 && count <= 4096);
        const auto collection = search(collections, count, 0x28, "upperaction/1_pc/1_phm/basic_upper", false);
        require(ptr(collection) == base_ + 0x5b3f508);
        require(checked<std::uint8_t>(collection + 0x15) == 0);
        require(value<std::uint32_t>(collection + 0x10) > 0);
        namespace_ptr = ptr(collection + 0x28);
        const auto resources = ptr(collection + 0x38);
        const auto resource_count = checked<std::uint32_t>(collection + 0x40);
        require(resource_count > 0 && resource_count <= 16384);
        resource = search(resources, resource_count, 0x18, target.path, true);
        keep_alive = collection;
        }
        check_resource(resource);
        const auto duration = value<float>(resource + 0x8c);
        require(std::isfinite(duration) && duration > 0 && duration <= 10);
        // Recheck all links and identity bytes, not mutable reference counts.
        // This detects changes; it does NOT make observation atomic or itself
        // acquire a reference. Call only within the existing native submit.
        for (std::size_t i=0; i<checks_used_; ++i) {
            const auto& check = checks_[i];
            std::array<std::uint8_t, 8> bytes{};
            require(memory_.read(check.address, bytes.data(), check.size));
            require(std::memcmp(bytes.data(), check.bytes.data(), check.size) == 0);
        }
        return {world, actor, complete, keep_alive,
            {reinterpret_cast<void*>(namespace_ptr), reinterpret_cast<void*>(resource), target.key, duration}};
    }
private:
    struct Name {
        std::array<char, 240> bytes{}; std::uint32_t key = 0;
        std::string_view text() const { return {bytes.data()}; }
    };
    struct Check { Address address; std::size_t size; std::array<std::uint8_t,8> bytes; };
    Memory& memory_; Address base_;
    std::array<Check, 384> checks_{}; std::size_t checks_used_ = 0;
    static void require(bool ok) { if (!ok) throw ResolveFailure{}; }
    template<class T> T value(Address address) {
        T result{}; require(memory_.read(address, &result, sizeof(result))); return result;
    }
    template<class T> T checked(Address address) {
        static_assert(sizeof(T) <= 8);
        require(checks_used_ < checks_.size());
        auto result = value<T>(address);
        auto& check = checks_[checks_used_++]; check.address = address; check.size = sizeof(T);
        std::memcpy(check.bytes.data(), &result, sizeof(T)); return result;
    }
    Address ptr(Address address) {
        const auto p = checked<Address>(address);
        require(p >= 0x10000 && p < 0x0000800000000000ULL); return p;
    }
    Name name(Address wrapper) {
        const auto chars = ptr(wrapper);
        const auto length = checked<std::uint32_t>(wrapper + 8);
        const auto key = checked<std::uint32_t>(wrapper + 12);
        require(length > 0 && length < 240 && key != 0xffffffffu);
        Name n;
        require(memory_.read(chars, n.bytes.data(), length + 1));
        require(n.bytes[length] == 0);
        for (std::uint32_t i=0; i<length; ++i) require(n.bytes[i] >= 32 && n.bytes[i] < 127);
        n.key = name_hash({n.bytes.data(), length}); require(n.key == key); return n;
    }
    void type(Address object, const char* expected) {
        const auto vt = ptr(object), locator = ptr(vt - 8);
        require(vt > base_ && vt < base_ + 0x16b0e000 && locator > base_ && locator < base_ + 0x16b0e000);
        require(value<std::uint32_t>(locator) == 1);
        require(locator - value<std::uint32_t>(locator + 20) == base_);
        const auto type_rva = value<std::uint32_t>(locator + 12);
        require(type_rva > 0 && type_rva < 0x16b0e000 - 144);
        char bytes[128]{}; const auto len = std::strlen(expected);
        require(len < sizeof(bytes) && memory_.read(base_ + type_rva + 16, bytes, len + 1));
        require(std::memcmp(bytes, expected, len + 1) == 0);
    }
    void check_resource(Address resource) {
        require(ptr(resource) == base_ + 0x5b62560);
        require(checked<std::uint8_t>(resource + 0x15) == 0);
        require(value<std::uint32_t>(resource + 0x10) > 0);
    }
    Address search(Address vector, std::uint32_t count, Address name_offset,
                   std::string_view target, bool hash_only) {
        const auto key = name_hash(target);
        std::int32_t lo = 0, hi = std::int32_t(count) - 1;
        for (int step=0; step<16 && lo<=hi; ++step) {
            const auto mid = lo + (hi-lo)/2;
            const auto item = ptr(vector + std::size_t(mid)*8);
            const auto candidate = name(ptr(item + name_offset));
            if (key == candidate.key && (hash_only || target == candidate.text())) {
                require(target == candidate.text()); return item;
            }
            if (key < candidate.key || (key == candidate.key && target < candidate.text())) hi = mid - 1;
            else lo = mid + 1;
        }
        throw ResolveFailure{};
    }
    static bool standing(std::string_view s) {
        return s == "character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_std_idle_00.paa"
            || s == "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_stt_00.paa"
            || s == "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_00.paa"
            || s == "character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_ing_01.paa";
    }
};
} // namespace meditation::native
