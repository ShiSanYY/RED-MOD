param([string]$OutputFolder = 'update-2850')
$ErrorActionPreference = 'Stop'
if ($OutputFolder -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*$') { throw 'Use a simple project build folder name' }
if ($OutputFolder -in @('release-1.0.0','release-1.1.0','release-1.2.0-rc1','release-1.2.0-rc2','release-1.2.0-rc3')) { throw 'Preserved 1.0.0 build must not be overwritten' }
$modRoot = Split-Path -Parent $PSScriptRoot
$buildRoot = Join-Path $modRoot 'build'
$out = Join-Path $buildRoot $OutputFolder
if (Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')) { throw 'Published candidate must not be overwritten; choose a new OutputFolder' }
$dep = Join-Path $modRoot 'research/third_party/safetyhook-0.6.9'
$zig = Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe'
$python = Join-Path $modRoot '.venv/Scripts/python.exe'
$asi = Join-Path $out 'CrimsonMeditation.asi'
foreach ($game in @(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)) {
    if (@($game.Modules | Where-Object { $_.FileName -eq $asi }).Count) { throw 'Release is mapped; do not rebuild or hot-replace it' }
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
    $flags = @('-std=c++23','-Wall','-Wextra','-Werror','-O2','-DZYDIS_STATIC_BUILD','-DSEQUENCE_WEATHER_NATIVE','-DSEQUENCE_EQUIPMENT_V9','-DMEDITATION_NPC_FACTOR=8','-I',$dep,'-I',(Join-Path $modRoot 'src/game-2850'))
    $objects = @((Join-Path $out 'zydis.obj'),(Join-Path $out 'safetyhook.obj'))
    # Use the preserved, reviewed generated headers. Regeneration is an explicit
    # version-adaptation step, never something a release build learns from live memory.
    $tests = @('sequence_menu_return','native_dance_catalog','scaled_clock','sequence_speed','native_camera_input','meditation_day_clock','sequence_day_adapter','meditation_world_time','sequence_world_adapter','meditation_weather','sequence_weather_adapter','sequence_input_chain','meditation_lantern','sequence_lantern_api','meditation_equipment','meditation_equipment_session','sequence_equipment_api','prepared_sit_pair','repeatable_runtime','native_clip_boundary','sequence_ready_claim','native_clip_clock','release_host','meditation_controls','dance_rotation','configured_input')
    foreach ($name in $tests) {
        $exe = Join-Path $out ($name + '_tests.exe')
        & $zig c++ @flags -DTRIAL_REAL_HOOK (Join-Path $modRoot ('tests/game-2850/' + $name + '_tests.cpp')) @objects -luser32 -lbcrypt -o $exe *> (Join-Path $out ($name + '-compile.log'))
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out ($name + '-compile.log')) -Tail 30; throw "Compile failed: $name" }
        & $exe 'unused-test-directory' 2>&1 | Tee-Object -FilePath (Join-Path $out ($name + '-results.txt'))
        if ($LASTEXITCODE -ne 0) { throw "Test failed: $name" }
    }
    $nativeFixture = 'not run: owned pinned EXE copy not present (not required to rebuild ASI)'
    if (Test-Path -LiteralPath (Join-Path $modRoot 'research/binary_copy/CrimsonDesert.exe')) {
        & $python (Join-Path $PSScriptRoot 'prepare_equipment_enable_test_update2850.py') $out *> (Join-Path $out 'native-enable-extract.json')
        if ($LASTEXITCODE -ne 0) { throw 'Native setter fixture extraction failed' }
        & $zig c++ @flags (Join-Path $modRoot 'tests/game-2850/sequence_equipment_native_enable_tests.cpp') -o (Join-Path $out 'native_enable_tests.exe') *> (Join-Path $out 'native-enable-compile.log')
        if ($LASTEXITCODE -ne 0) { throw 'Native setter fixture compilation failed' }
        & (Join-Path $out 'native_enable_tests.exe') (Join-Path $out 'equipment_enable_native.bin') 2>&1 | Tee-Object -FilePath (Join-Path $out 'native-enable-results.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Native setter fixture failed' }
        $nativeFixture = 'passed'
    }
    $npcThunk = Join-Path $modRoot 'src/game-2850/sequence_npc_scale_thunk.S'
    foreach ($test in @('meditation_npc_speed','sequence_npc_adapter','sequence_environment_adapter')) {
        [string[]]$extras = if ($test -eq 'meditation_npc_speed') { @('-mavx',(Join-Path $modRoot 'tests/game-2850/npc_scale_canary.S'),$npcThunk) } elseif ($test -eq 'sequence_npc_adapter') { @($npcThunk) } else { @((Join-Path $modRoot 'tests/game-2850/environment_clock_fixture.S')) }
        $exe = Join-Path $out ($test + '_tests.exe')
        & $zig c++ @flags (Join-Path $modRoot ('tests/game-2850/' + $test + '_tests.cpp')) @extras @objects -luser32 -o $exe *> (Join-Path $out ($test + '-compile.log'))
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out ($test + '-compile.log')) -Tail 35; throw "Compile failed: $test" }
        & $exe 2>&1 | Tee-Object -FilePath (Join-Path $out ($test + '-results.txt'))
        if ($LASTEXITCODE -ne 0) { throw "Test failed: $test" }
        $tests += $test
    }
    $runtimeFlags = @($flags | Where-Object { $_ -notin @('-DSEQUENCE_WEATHER_NATIVE','-DSEQUENCE_EQUIPMENT_V9') })
    & $zig c++ @runtimeFlags -shared (Join-Path $modRoot 'src/game-2850/release_runtime.cpp') $npcThunk @objects -lbcrypt -luser32 -o $asi *> (Join-Path $out 'runtime-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'runtime-compile.log') -Tail 40; throw 'Release compilation failed' }
    & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -municode (Join-Path $modRoot 'tests/game-2850/release_load_host.cpp') -o (Join-Path $out 'release_load_host.exe') *> (Join-Path $out 'host-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $out 'host-compile.log') -Tail 30; throw 'Release host compilation failed' }
    Copy-Item -LiteralPath (Join-Path $modRoot 'CrimsonMeditation.ini') -Destination (Join-Path $out 'CrimsonMeditation.ini')
    & $python (Join-Path $PSScriptRoot 'verify_update_2850.py') $out
    if ($LASTEXITCODE -ne 0) { throw 'Portable ASI loading validation failed' }
    @{
        backshield_included=$false; controls_and_rotation_game_verified=$false; escape_filter_included=$false; skip_ui_filter_included=$false;
        dll_sha256=(Get-FileHash -LiteralPath $asi -Algorithm SHA256).Hash.ToLowerInvariant()
        version='1.2.1'; asi_sha256=(Get-FileHash -LiteralPath $asi -Algorithm SHA256).Hash.ToLowerInvariant()
        game_exe_version='1.0.0.2850'; game_sha256='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
        gameplay_baseline='equipment-v10, user accepted environment/shadow/equipment/camera/recovery; requested NPC 4x to 8x on 2026-09-09'
        baseline_dll_sha256='fa16e779637ea5f855f6115b4395281d761ef1a2bf20e01e31530a32d7f727be'
        npc_speed_factor=8; environment_speed_factor=4; tested_game_npc_speed_factor=4
        npc_8x_game_verified=$false; environment_game_verified=$false; shadow_game_verified=$false
        game_visual_acceptance='2850 candidate: no injection or gameplay validation; historical 2760 acceptance is not new-version acceptance'
        tests=$tests; native_setter_fixture=$nativeFixture; portable_load_tests='passed'
        dmm_deployment_tested=$false; release_game_loaded=$false
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $out 'BUILD.json') -Encoding utf8
    Get-Item -LiteralPath $asi | Select-Object FullName,Length
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR=$oldLocal
}

