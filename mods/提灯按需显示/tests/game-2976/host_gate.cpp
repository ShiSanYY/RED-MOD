#include "../../src/game-2976/vendor/observer_host.hpp"

int main() {
    constexpr auto current=L"E:\\Steam\\steamapps\\common\\Crimson Desert\\bin64\\CrimsonDesert.exe";
    constexpr auto prior=L"E:\\RED MOD\\archive\\retired-mods\\劲法颜色调整\\research\\binary\\CrimsonDesert.exe";
    return meditation::observer_host::supported_file(current)
        && !meditation::observer_host::supported_file(prior) ? 0 : 1;
}
