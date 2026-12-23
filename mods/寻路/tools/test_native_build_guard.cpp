#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/native_build_guard.hpp"

#include <cassert>

int main() {
    assert(xunlu::file_matches_expected_game_2976(
        LR"(E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe)"));
    assert(!xunlu::is_expected_game_2976());
    assert(!xunlu::file_matches_expected_game_2976(nullptr));
}
