#include "scope.hpp"
#include <cassert>
#include <thread>
using namespace bijiaonei;
constexpr auto kliff = "character/appearance/1_pc/1_phm/cd_phm_macduff/cd_phm_macduff_00000.app_xml";
constexpr auto damiane = "character/appearance/1_pc/2_phw/cd_phw_damian/cd_phw_damian_00000.app_xml";
constexpr auto oongka = "character/appearance/1_pc/1_phm/cd_phm_oongka/cd_phm_oongka_00000.app_xml";
int main() {
    assert(classify(kliff) == Character::kliff);
    assert(classify(damiane) == Character::damiane);
    assert(classify(oongka) == Character::oongka);
    for (auto path : {"", "character/appearance/2_mon/cd_phm_macduff/monster.app_xml",
        "character/appearance/1_pc/1_phm/cd_phm_macduff_npc/cd_phm_macduff_00000.app_xml",
        "character/appearance/1_pc/1_phm/cd_phm_macduff/cd_phm_macduff_99999.app_xml"})
        assert(classify(path) == Character::unknown);
    for (auto who : {Character::unknown, Character::kliff, Character::damiane, Character::oongka})
        for (bool target : {false, true}) for (bool ready : {false, true})
            assert(may_replace(who, target, ready) == (who != Character::unknown && target && ready));
    {
        Scope player(kliff);
        { Scope npc(""); assert(!may_replace(current_scope, true, true)); }
        assert(current_scope == Character::kliff);
        { Scope ally(oongka); assert(current_scope == Character::oongka); }
        assert(current_scope == Character::kliff);
        std::thread worker([&] {
            assert(current_scope == Character::unknown);
            Scope other(damiane);
            assert(current_scope == Character::damiane);
            { Scope npc(""); assert(current_scope == Character::unknown); }
            assert(current_scope == Character::damiane);
        });
        worker.join();
    }
    assert(current_scope == Character::unknown);
}
