"""Adapt the verified meditation resolver for the two empty-hand clips."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT.parent/'冥想功能/src/game-2850/native_clip_resolver.hpp').read_text('utf8')
source=source.replace('#include "native_clip_trial.hpp"','#include "vendor/native_clip_trial.hpp"').replace('#include "dance_catalog.hpp"','')
start=source.index('enum class TrialClip')
end=source.index('// Transcription of',start)
source=source[:start]+'''inline constexpr std::string_view idle_path = "character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_std_idle_00.paa";
inline bool empty_hand_path(std::string_view s) {
    return s == "character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_base_std_idle_helloready_r_ing_00.paa"
        || s == "character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_base_std_aim_f_5_stt_handr_00.paa";
}
''' +source[end:]
source=source.replace('const Request98& source, TrialClip choice','const Request98& source')
source=source.replace('auto target = clip_spec(choice);','struct Target { std::string_view path; std::uint32_t key; };\n        const Target target{idle_path,0x687aaa19};')
source=source.replace('require(complete == incoming_owner);','')
source=source.replace('const auto player = ptr(complete + 0x200);','const auto player = ptr(complete + 0x200);\n        require(player == incoming_owner);')
source=source.replace('standing(source_name.text())','empty_hand_path(source_name.text())')
start=source.index('        if (is_dance(choice))')
end=source.index('        const auto pool =',start)
source=source[:start]+source[end:]
source=source.replace('        keep_alive = collection;\n        }','        keep_alive = collection;\n        require(name(Address(source.clip.name_space)).text() == "upperaction/1_pc/1_phm/basic_upper");')
start=source.index('    static bool standing(')
source=source[:start]+'};\n} // namespace meditation::native\n'
source=source.replace('// Require the exact normal standing source names actually observed for\n        // Kliff. Combat/other-character/preview/cinematic sources are not trials.','// Only the two exact base-upper right-hand resources; left-hand lantern clips pass through.')
(ROOT/'src/gesture_resolver.hpp').write_text(source,encoding='utf8')
