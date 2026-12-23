param([switch]$MenuReturn, [switch]$MenuReturnV2, [switch]$SitHandoff, [switch]$ImmediateSit, [switch]$SitFeedback, [switch]$SitFeedbackV2, [switch]$NativeState, [switch]$Repeatable, [switch]$Features, [switch]$DayTarget, [switch]$WorldTime, [switch]$Weather, [switch]$WeatherNative, [switch]$Equipment, [switch]$EquipmentV2, [switch]$EquipmentV3, [switch]$EquipmentV4, [switch]$EquipmentV5, [switch]$EquipmentV6, [switch]$EquipmentV7, [switch]$EquipmentV8, [switch]$EquipmentV9, [switch]$EquipmentV10)
if ($EquipmentV10) { $EquipmentV9 = $true }
if ($EquipmentV9) { $EquipmentV8 = $true }
if ($EquipmentV8) { $EquipmentV7 = $true }
if ($EquipmentV7) { $EquipmentV6 = $true }
if ($EquipmentV6) { $EquipmentV5 = $true }
if ($EquipmentV5) { $EquipmentV4 = $true }
if ($EquipmentV4) { $EquipmentV3 = $true }
if ($EquipmentV3) { $EquipmentV2 = $true }
if ($EquipmentV2) { $Equipment = $true }
if ($Equipment) { $WeatherNative = $true }
if ($WeatherNative) { $Weather = $true }
if ($Weather) { $WorldTime = $true }
if ($WorldTime) { $Features = $true }
if ($DayTarget) { $Features = $true }
if ($Features) { $Repeatable = $true }
if ($Repeatable) { $NativeState = $true }
if ($NativeState) { $SitFeedbackV2 = $true }
if ($SitFeedbackV2) { $SitFeedback = $true }
if ($SitFeedback) { $ImmediateSit = $true }
if ($ImmediateSit) { $SitHandoff = $true }
if ($SitHandoff) { $MenuReturn = $true }
if ($MenuReturnV2) { $MenuReturn = $true }
$OutputFolder = if ($Weather) { 'sequence-weather' } elseif ($WorldTime) { 'sequence-world-time' } elseif ($DayTarget) { 'sequence-day-target' } elseif ($Features) { 'sequence-features' } elseif ($Repeatable) { 'sequence-repeatable' } elseif ($NativeState) { 'sequence-native-state' } elseif ($SitFeedbackV2) { 'sequence-sit-feedback-v2' } elseif ($SitFeedback) { 'sequence-sit-feedback' } elseif ($ImmediateSit) { 'sequence-immediate-sit' } elseif ($SitHandoff) { 'sequence-sit-trial' } elseif ($MenuReturnV2) { 'sequence-menu-trial-v2' } elseif ($MenuReturn) { 'sequence-menu-trial' } else { 'sequence-full-trial' }
$testSource = if ($MenuReturn) { 'tests/sequence_menu_return_tests.cpp' } else { 'tests/sequence_trial_tests.cpp' }
$runtimeSource = if ($Weather) { 'src/sequence_weather_runtime.cpp' } elseif ($WorldTime) { 'src/sequence_world_runtime.cpp' } elseif ($DayTarget) { 'src/sequence_day_runtime.cpp' } elseif ($Features) { 'src/sequence_features_runtime.cpp' } elseif ($Repeatable) { 'src/sequence_repeatable_runtime.cpp' } elseif ($NativeState) { 'src/sequence_native_state_runtime.cpp' } elseif ($SitFeedbackV2) { 'src/sequence_sit_feedback_v2_runtime.cpp' } elseif ($SitFeedback) { 'src/sequence_sit_feedback_runtime.cpp' } elseif ($ImmediateSit) { 'src/sequence_immediate_sit_runtime.cpp' } elseif ($SitHandoff) { 'src/sequence_sit_trial_runtime.cpp' } elseif ($MenuReturnV2) { 'src/sequence_menu_trial_v2_runtime.cpp' } elseif ($MenuReturn) { 'src/sequence_menu_trial_runtime.cpp' } else { 'src/sequence_full_trial_runtime.cpp' }
$ErrorActionPreference = 'Stop'
if ($WeatherNative) { $OutputFolder = 'sequence-weather-native'; $runtimeSource = 'src/sequence_weather_native_runtime.cpp' }
if ($Equipment) { $OutputFolder = 'sequence-equipment'; $runtimeSource = 'src/sequence_equipment_runtime.cpp' }
if ($EquipmentV2) { $OutputFolder = 'sequence-equipment-v2'; $runtimeSource = 'src/sequence_equipment_v2_runtime.cpp' }
if ($EquipmentV3) { $OutputFolder = 'sequence-equipment-v3'; $runtimeSource = 'src/sequence_equipment_v3_runtime.cpp' }
if ($EquipmentV4) { $OutputFolder = 'sequence-equipment-v4'; $runtimeSource = 'src/sequence_equipment_v4_runtime.cpp' }
if ($EquipmentV5) { $OutputFolder = 'sequence-equipment-v5'; $runtimeSource = 'src/sequence_equipment_v5_runtime.cpp' }
if ($EquipmentV6) { $OutputFolder = 'sequence-equipment-v6'; $runtimeSource = 'src/sequence_equipment_v6_runtime.cpp' }
if ($EquipmentV7) { $OutputFolder = 'sequence-equipment-v7'; $runtimeSource = 'src/sequence_equipment_v7_runtime.cpp' }
if ($EquipmentV8) { $OutputFolder = 'sequence-equipment-v8'; $runtimeSource = 'src/sequence_equipment_v8_runtime.cpp' }
if ($EquipmentV9) { $OutputFolder = 'sequence-equipment-v9'; $runtimeSource = 'src/sequence_equipment_v9_runtime.cpp' }
if ($EquipmentV10) { $OutputFolder = 'sequence-equipment-v10'; $runtimeSource = 'src/sequence_equipment_v10_runtime.cpp' }
$equipmentDefines = @()
if ($EquipmentV9) { $equipmentDefines = @('-DSEQUENCE_EQUIPMENT_V9') }
$weatherDefines = @()
if ($WeatherNative) { $weatherDefines = @('-DSEQUENCE_WEATHER_NATIVE') }
if (-not $OutputFolder) { throw 'Explicit bounded build directory required' }
$modRoot = Split-Path -Parent $PSScriptRoot
$buildRoot = Join-Path $modRoot 'build'
$out = Join-Path $buildRoot $OutputFolder
$dep = Join-Path $modRoot 'research/third_party/safetyhook-0.6.9'
$zig = Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe'
# Never rebuild a mapped observer. No hot unload or patching a pinned module.
foreach ($game in @(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)) {
    if (@($game.Modules | Where-Object { $_.FileName -eq (Join-Path $out 'SequenceFullTrial.dll') }).Count) { throw 'This observer is mapped: rebuild is prohibited' }
}
$oldGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$oldLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    New-Item -ItemType Directory -Path $out -Force | Out-Null
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $buildRoot 'zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $buildRoot 'zig-local-cache'
    & $zig cc -std=c11 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis-compile.log')
    if ($LASTEXITCODE -ne 0) { throw 'Zydis compilation failed' }
    & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'safetyhook.obj') *> (Join-Path $out 'hook-compile.log')
    if ($LASTEXITCODE -ne 0) { throw 'SafetyHook compilation failed' }
    & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot $testSource) (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -o (Join-Path $out 'observer_tests.exe') *> (Join-Path $out 'tests-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'tests-compile.log') -Tail 35; throw 'Observer tests compilation failed' }
    & (Join-Path $out 'observer_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'tests-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Observer tests failed' }
    if ($Features) {
        foreach ($featureTest in @('native_dance_catalog', 'scaled_clock', 'sequence_speed', 'native_camera_input', 'meditation_day_clock', 'sequence_day_adapter', 'meditation_world_time', 'sequence_world_adapter', 'meditation_weather')) {
            & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g @weatherDefines -I (Join-Path $modRoot 'src') (Join-Path $modRoot ('tests/' + $featureTest + '_tests.cpp')) -luser32 -lbcrypt -o (Join-Path $out ($featureTest + '_tests.exe')) *> (Join-Path $out ($featureTest + '-compile.log'))
            if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out ($featureTest + '-compile.log')) -Tail 30; throw 'Feature test compilation failed' }
            & (Join-Path $out ($featureTest + '_tests.exe')) 2>&1 | Tee-Object -FilePath (Join-Path $out ($featureTest + '-results.txt'))
            if ($LASTEXITCODE -ne 0) { throw 'Feature test failed' }
        }
    }
    if ($Weather) {
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 @weatherDefines -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/sequence_weather_adapter_tests.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -luser32 -o (Join-Path $out 'weather_adapter_tests.exe') *> (Join-Path $out 'weather-adapter-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'weather-adapter-compile.log') -Tail 30; throw 'Weather adapter compilation failed' }
        & (Join-Path $out 'weather_adapter_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'weather-adapter-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Weather adapter failed' }
    }
    if ($EquipmentV8) {
        & (Join-Path $modRoot '.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'prepare_equipment_enable_test.py') $out *> (Join-Path $out 'native-enable-extract.json')
        if ($LASTEXITCODE -ne 0) { throw 'Native equipment setter extraction failed' }
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 (Join-Path $modRoot 'tests/sequence_equipment_native_enable_tests.cpp') -o (Join-Path $out 'native_enable_tests.exe') *> (Join-Path $out 'native-enable-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'native-enable-compile.log') -Tail 25; throw 'Native equipment test compile failed' }
        & (Join-Path $out 'native_enable_tests.exe') (Join-Path $out 'equipment_enable_native.bin') 2>&1 | Tee-Object -FilePath (Join-Path $out 'native-enable-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Native equipment fixture failed' }
    }
    if ($EquipmentV6) {
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/sequence_input_chain_tests.cpp') -luser32 -o (Join-Path $out 'input_chain_tests.exe') *> (Join-Path $out 'input-chain-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'input-chain-compile.log') -Tail 30; throw 'Input chain compilation failed' }
        & (Join-Path $out 'input_chain_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'input-chain-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Input chain tests failed' }
    }
    if ($EquipmentV5) {
        & (Join-Path $modRoot '.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'prepare_lantern_build.py')
        if ($LASTEXITCODE -ne 0) { throw 'Lantern code generation failed' }
        foreach ($lampTest in @('meditation_lantern', 'sequence_lantern_api')) {
            & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -I (Join-Path $modRoot 'src') (Join-Path $modRoot ('tests/' + $lampTest + '_tests.cpp')) -o (Join-Path $out ($lampTest + '_tests.exe')) *> (Join-Path $out ($lampTest + '-compile.log'))
            if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out ($lampTest + '-compile.log')) -Tail 30; throw 'Lantern test compilation failed' }
            & (Join-Path $out ($lampTest + '_tests.exe')) 2>&1 | Tee-Object -FilePath (Join-Path $out ($lampTest + '-results.txt'))
            if ($LASTEXITCODE -ne 0) { throw 'Lantern test failed' }
        }
    }
    if ($Equipment) {
        foreach ($equipmentTest in @('meditation_equipment', 'meditation_equipment_session', 'sequence_equipment_api')) {
            & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 @equipmentDefines -I (Join-Path $modRoot 'src') (Join-Path $modRoot ('tests/' + $equipmentTest + '_tests.cpp')) -o (Join-Path $out ($equipmentTest + '_tests.exe')) *> (Join-Path $out ($equipmentTest + '-compile.log'))
            if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out ($equipmentTest + '-compile.log')) -Tail 30; throw 'Equipment test compilation failed' }
            & (Join-Path $out ($equipmentTest + '_tests.exe')) 2>&1 | Tee-Object -FilePath (Join-Path $out ($equipmentTest + '-results.txt'))
            if ($LASTEXITCODE -ne 0) { throw 'Equipment test failed' }
        }
    }
    if ($SitHandoff) {
        $sitTests = if ($ImmediateSit) { 'tests/prepared_sit_pair_tests.cpp' } else { 'tests/sequence_sit_handoff_tests.cpp' }
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -DTRIAL_REAL_HOOK -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot $sitTests) (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -o (Join-Path $out 'sit_handoff_tests.exe') *> (Join-Path $out 'sit-tests-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'sit-tests-compile.log') -Tail 35; throw 'Sit handoff tests compilation failed' }
        & (Join-Path $out 'sit_handoff_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'sit-tests-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Sit handoff tests failed' }
    }
    if ($SitFeedback) {
        if ($Repeatable) {
            & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/repeatable_runtime_tests.cpp') -o (Join-Path $out 'repeatable_tests.exe') *> (Join-Path $out 'repeatable-tests-compile.log')
            if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'repeatable-tests-compile.log') -Tail 30; throw 'Repeatable tests compilation failed' }
            & (Join-Path $out 'repeatable_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'repeatable-tests-results.txt')
            if ($LASTEXITCODE -ne 0) { throw 'Repeatable tests failed' }
        }
        if ($NativeState) {
            & (Join-Path $modRoot '.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'prepare_native_input_build.py')
            if ($LASTEXITCODE -ne 0) { throw 'Native input code generation failed' }
            & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/native_clip_boundary_tests.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -o (Join-Path $out 'boundary_tests.exe') *> (Join-Path $out 'boundary-tests-compile.log')
            if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'boundary-tests-compile.log') -Tail 30; throw 'Boundary tests compilation failed' }
            & (Join-Path $out 'boundary_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'boundary-tests-results.txt')
            if ($LASTEXITCODE -ne 0) { throw 'Boundary tests failed' }
        }
        if ($SitFeedbackV2) {
            & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/sequence_ready_claim_tests.cpp') -o (Join-Path $out 'entry_tests.exe') *> (Join-Path $out 'entry-tests-compile.log')
            if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'entry-tests-compile.log') -Tail 30; throw 'Entry tests compilation failed' }
            & (Join-Path $out 'entry_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'entry-tests-results.txt')
            if ($LASTEXITCODE -ne 0) { throw 'Entry tests failed' }
            & $zig c++ -std=c++17 -Wall -Wextra -Werror -O1 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/controller_tests.cpp') -o (Join-Path $out 'controller_tests.exe') *> (Join-Path $out 'controller-tests-compile.log')
            if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'controller-tests-compile.log') -Tail 30; throw 'Controller tests compilation failed' }
            & (Join-Path $out 'controller_tests.exe') (Join-Path $out 'controller-data') 2>&1 | Tee-Object -FilePath (Join-Path $out 'controller-tests-results.txt')
            if ($LASTEXITCODE -ne 0) { throw 'Controller tests failed' }
        }
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/native_clip_clock_tests.cpp') -o (Join-Path $out 'clip_clock_tests.exe') *> (Join-Path $out 'clock-tests-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'clock-tests-compile.log') -Tail 30; throw 'Clock tests compilation failed' }
        & (Join-Path $out 'clip_clock_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'clock-tests-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Clock tests failed' }
    }
    $extraSources = @()
    if ($EquipmentV10) {
        $extraSources = @((Join-Path $modRoot 'src/sequence_npc_scale_thunk.S'))
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -mavx -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/meditation_npc_speed_tests.cpp') (Join-Path $modRoot 'tests/npc_scale_canary.S') @extraSources -o (Join-Path $out 'npc_speed_tests.exe') *> (Join-Path $out 'npc-speed-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'npc-speed-compile.log') -Tail 35; throw 'NPC speed tests compilation failed' }
        & (Join-Path $out 'npc_speed_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'npc-speed-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'NPC speed tests failed' }
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/sequence_npc_adapter_tests.cpp') @extraSources (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -luser32 -o (Join-Path $out 'npc_adapter_tests.exe') *> (Join-Path $out 'npc-adapter-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'npc-adapter-compile.log') -Tail 35; throw 'NPC adapter compilation failed' }
        & (Join-Path $out 'npc_adapter_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'npc-adapter-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'NPC adapter tests failed' }
        & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/sequence_environment_adapter_tests.cpp') (Join-Path $modRoot 'tests/environment_clock_fixture.S') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -luser32 -o (Join-Path $out 'environment_adapter_tests.exe') *> (Join-Path $out 'environment-adapter-compile.log')
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'environment-adapter-compile.log') -Tail 35; throw 'Environment adapter compilation failed' }
        & (Join-Path $out 'environment_adapter_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'environment-adapter-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Environment adapter tests failed' }
    }
    & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -g -shared -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot $runtimeSource) @extraSources (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -lbcrypt -luser32 -o (Join-Path $out 'SequenceFullTrial.dll') *> (Join-Path $out 'runtime-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'runtime-compile.log') -Tail 40; throw 'Observer runtime compilation failed' }
    & $zig c++ -std=c++17 -O2 (Join-Path $modRoot 'tests/native_dll_host.cpp') -o (Join-Path $out 'native_dll_host.exe') *> (Join-Path $out 'host-compile.log')
    if ($LASTEXITCODE -ne 0) { throw 'Observer host compilation failed' }
    @{
        dll_sha256 = (Get-FileHash -LiteralPath (Join-Path $out 'SequenceFullTrial.dll') -Algorithm SHA256).Hash.ToLowerInvariant()
        fixture_sha256 = (Get-FileHash -LiteralPath (Join-Path $out 'native_dll_host.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
        game_sha256 = '4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
        purpose = if ($EquipmentV10) { 'V9 shadow correction plus scoped 4x native NPC and environment clocks; accepted daylight/clouds retained; game verification pending' } elseif ($Weather) { 'native daylight 10s/12h and weather timers; player QPC unchanged; NPC not yet connected' } elseif ($WorldTime) { 'native world day clock 10s/12h; no QPC import replacement' } elseif ($Features) { 'repeatable full native random sword -> sit -> native meditation; game-import 5x speed candidate' } elseif ($Repeatable) { 'repeatable F7 full native sword04 -> sit -> native meditation' } elseif ($SitHandoff) { 'single full native sword04 with owned menu filter then one sit submission per body channel; one lifetime attempt' } else { 'single full native sword04 sequence request on verified game update; one lifetime attempt' }
        scoped_menu_return_filter = [bool]$MenuReturn
        menu_return_revision = if ($SitHandoff -or $MenuReturnV2) { 2 } elseif ($MenuReturn) { 1 } else { 0 }
        sit_handoff = [bool]$SitHandoff
        immediate_sit = [bool]$ImmediateSit
        sit_feedback = [bool]$SitFeedback
        entry_ready_before_claim = [bool]$SitFeedbackV2
        background_playback_supported = [bool]$SitFeedbackV2
        random_dance = [bool]$Features
        current_idle_prepare = [bool]$Features
        speed_candidate = [bool]$Features
        day_target = [bool]$DayTarget
        world_time = [bool]$WorldTime
        weather_timers = [bool]$Weather
        weather_climate_cloud_tick = [bool]$WeatherNative
        equipment_tableau_candidate = [bool]$Equipment
        equipment_revision = if ($EquipmentV10) { 10 } elseif ($EquipmentV9) { 9 } elseif ($EquipmentV8) { 8 } elseif ($EquipmentV7) { 7 } elseif ($EquipmentV6) { 6 } elseif ($EquipmentV5) { 5 } elseif ($EquipmentV4) { 4 } elseif ($EquipmentV3) { 3 } elseif ($EquipmentV2) { 2 } elseif ($Equipment) { 1 } else { 0 }
        npc_native_scale_candidate = [bool]$EquipmentV10
        npc_speed_factor = if ($EquipmentV10) { 4 } else { 1 }
        npc_speed_game_verified = $false
        npc_register_fixture_passed = [bool]$EquipmentV10
        npc_adapter_fixture_passed = [bool]$EquipmentV10
        environment_clock_candidate = [bool]$EquipmentV10
        environment_speed_factor = if ($EquipmentV10) { 4 } else { 1 }
        environment_speed_game_verified = $false
        environment_adapter_fixture_passed = [bool]$EquipmentV10
        native_hidden_equipment_opacity = [bool]$EquipmentV9
        hidden_equipment_shadows_game_verified = $false
        native_equipment_renderer_toggle = [bool]$EquipmentV8
        lantern_midpoint_layout = [bool]$EquipmentV8
        separate_frozen_local_world_poses = [bool]$EquipmentV7
        crimsonroute_input_chain = [bool]$EquipmentV6
        equipment_once_world_anchor = [bool]$EquipmentV4
        equipment_closer_layout = [bool]$EquipmentV4
        equipment_independent_visibility = [bool]$EquipmentV4
        equipment_start_on_sit = [bool]$EquipmentV2
        equipment_crossed_embedded = [bool]$EquipmentV3
        equipment_lantern_centered = [bool]$EquipmentV3
        equipment_lantern_ring_below_ground = [bool]$EquipmentV3
        equipment_native_handoff_bridge = [bool]$EquipmentV3
        equipment_game_verified = $false
        equipment_automatic_lantern = [bool]$EquipmentV5
        lantern_game_verified = $false
        natural_weather_verified = $false
        camera_input_candidate = [bool]$Features
        post_dance_idle_refresh = [bool]$Features
        repeatable = [bool]$Repeatable
        native_state = [bool]$NativeState
        game_verified = $false
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out 'BUILD.json') -Encoding utf8
    if (-not (Test-Path -LiteralPath (Join-Path $out 'SequenceFullTrial.ini'))) {
        @'
; First full sword04 performance trial. One native request per process lifetime.
; Initial serial is ignored; new Execute=1 serial expires after 10 seconds.
; No automatic retry or save. The sit-handoff build offers one sit after dance.
[Trial]
Enabled=1
Execute=0
RequestSerial=0
'@ | Set-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Encoding ascii
        if ($Repeatable) {
            @'
; Repeatable F7 candidate. A new press starts a fresh cycle after idle recovery.
; Execute=0 keeps external commands off; foreground F7 remains available.
[Trial]
Enabled=1
Execute=0
RequestSerial=0
'@ | Set-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Encoding ascii
        }
        if ($Weather) { Add-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Value 'EnableWeather=1' -Encoding ascii }
        if ($Equipment) { Add-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Value 'EnableEquipment=1' -Encoding ascii }
        if ($EquipmentV5) { Add-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Value 'EnableLantern=1' -Encoding ascii }
        if ($EquipmentV10) { Add-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Value 'EnableNPCSpeed=1' -Encoding ascii }
        if ($EquipmentV10) { Add-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Value 'EnableEnvironmentSpeed=1' -Encoding ascii }
        if ($Features) { Add-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Value 'EnableSpeed=1' -Encoding ascii }
        if ($SitFeedbackV2) { Add-Content -LiteralPath (Join-Path $out 'SequenceFullTrial.ini') -Value 'AllowBackground=1' -Encoding ascii }
    }
    Get-Item -LiteralPath (Join-Path $out 'SequenceFullTrial.dll') | Select-Object FullName,Length
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $oldLocal
}



