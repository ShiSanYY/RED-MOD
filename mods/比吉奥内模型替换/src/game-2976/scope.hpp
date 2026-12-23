#pragma once
#include <string_view>

namespace bijiaonei {
// Exact appearance records from build 2850's asset index. Unknown nodes fail closed.
enum class Character { unknown, kliff, damiane, oongka };
constexpr Character classify(std::string_view path) noexcept {
    constexpr std::string_view kliff[] = {
        "character/appearance/1_pc/1_phm/cd_phm_macduff/cd_phm_macduff_00000.app_xml",
        "character/appearance/1_pc/1_phm/cd_phm_macduff/cd_phm_macduff_00001.app_xml",
        "character/appearance/1_pc/1_phm/cd_phm_macduff/cd_phm_macduff_00002.app_xml",
        "character/appearance/1_pc/1_phm/cd_phm_macduff/cd_phm_macduff_00005.app_xml"
    };
    for (const auto candidate : kliff) if (path == candidate) return Character::kliff;
    if (path == "character/appearance/1_pc/2_phw/cd_phw_damian/cd_phw_damian_00000.app_xml") return Character::damiane;
    if (path == "character/appearance/1_pc/1_phm/cd_phm_oongka/cd_phm_oongka_00000.app_xml") return Character::oongka;
    return Character::unknown;
}
inline thread_local Character current_scope = Character::unknown;
class Scope final {
    Character previous_;
public:
    explicit Scope(std::string_view appearance) noexcept : previous_(current_scope) {
        current_scope = classify(appearance);
    }
    ~Scope() { current_scope = previous_; }
    Scope(const Scope&) = delete;
    Scope& operator=(const Scope&) = delete;
};
// Resource resolution must succeed before a hook is allowed to substitute.
constexpr bool may_replace(Character who, bool exact_target, bool private_resource_ready) noexcept {
    return who != Character::unknown && exact_target && private_resource_ready;
}
}
