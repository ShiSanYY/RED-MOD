$ErrorActionPreference = 'Stop'
$modRoot = Split-Path -Parent $PSScriptRoot
$out = Join-Path $modRoot 'build/campfire-offline'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$previousGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$previousLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $modRoot 'build/zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $modRoot 'build/zig-local-cache'
    foreach ($name in @('campfire_lifetime', 'meditation_equipment_session', 'campfire_prepare', 'campfire_save_guard', 'campfire_player_context', 'campfire_detached', 'campfire_wait_filter', 'campfire_calendar')) {
        & (Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe') c++ -std=c++23 -Wall -Wextra -Werror -O2 -DSEQUENCE_EQUIPMENT_V9 -I (Join-Path $modRoot 'src/campfire-2850') (Join-Path $modRoot "tests/campfire-2850/${name}_tests.cpp") -o (Join-Path $out "${name}_tests.exe") *> (Join-Path $out "$name-compile.log")
        if ($LASTEXITCODE -ne 0) { throw "Campfire test compilation failed: $name" }
        & (Join-Path $out "${name}_tests.exe") 2>&1 | Tee-Object -FilePath (Join-Path $out "$name-results.txt")
        if ($LASTEXITCODE -ne 0) { throw "Campfire offline tests failed: $name" }
    }
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $previousGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $previousLocal
}
