#pragma once
#include <array>
#include <cstdint>
#include <optional>
#include <random>
#include <string_view>

namespace meditation {
struct DancePair {
    unsigned variant;
    std::string_view body, camera_sequence;
};
// Each PASEQ contains the corresponding full PAA path; see
// research/dance_pair_catalog.json. This verifies pairing, NOT playable handles.
inline constexpr std::array<DancePair,5> dance_pairs{{
    {0,"character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_00.paa","sequencer/baseseq/animationcamera/skill_learn_sword_camera.paseq"},
    {1,"character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_01.paa","sequencer/baseseq/animationcamera/skill_learn_sword_camera_01.paseq"},
    {2,"character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_02.paa","sequencer/baseseq/animationcamera/skill_learn_sword_camera_02.paseq"},
    {3,"character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_03.paa","sequencer/baseseq/animationcamera/skill_learn_sword_camera_03.paseq"},
    {4,"character/motion/1_pc/1_phm/cd_phm_swd_00_01_nor_std_skilltree_active_04.paa","sequencer/baseseq/animationcamera/skill_learn_sword_camera_04.paseq"},
}};
template<class Random> std::optional<unsigned> choose_dance(std::uint8_t ready_mask, Random& random) {
    if(!ready_mask || (ready_mask & ~0x1fu)) return std::nullopt;
    std::array<unsigned,5> ready{}; unsigned count=0;
    for(unsigned i=0;i<5;++i) if(ready_mask & (1u<<i)) ready[count++]=i;
    std::uniform_int_distribution<unsigned> choose(0,count-1);
    return ready[choose(random)];
}
} // namespace meditation
