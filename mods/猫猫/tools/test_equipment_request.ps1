$ErrorActionPreference = 'Stop'
$modRoot = Split-Path -Parent $PSScriptRoot
$projectRoot = Split-Path -Parent (Split-Path -Parent $modRoot)
$zig = Join-Path $projectRoot 'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
$out = Join-Path $modRoot 'build/equipment-toggle'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$priorGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$priorLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $out 'global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $out 'local-cache'
    & $zig c++ -std=c++20 -O1 (Join-Path $modRoot 'src/equipment-toggle/request_tests.cpp') -o (Join-Path $out 'request-tests.exe') *> (Join-Path $out 'compile-tests.log')
    if ($LASTEXITCODE) { throw 'Request tests failed to compile; see compile-tests.log' }
    & (Join-Path $out 'request-tests.exe')
    if ($LASTEXITCODE) { throw 'Request test failure' }
    & $zig c++ -std=c++20 -O1 (Join-Path $modRoot 'src/equipment-toggle/native_equipment_tests.cpp') -o (Join-Path $out 'native-equipment-tests.exe') *> (Join-Path $out 'compile-native-tests.log')
    if ($LASTEXITCODE) { throw 'Native adapter tests failed to compile' }
    & (Join-Path $out 'native-equipment-tests.exe')
    if ($LASTEXITCODE) { throw 'Native adapter tests failed' }
    & $zig c++ -std=c++20 -O1 (Join-Path $modRoot 'src/equipment-toggle/inventory_api_tests.cpp') -o (Join-Path $out 'inventory-api-tests.exe') *> (Join-Path $out 'compile-inventory-tests.log')
    if ($LASTEXITCODE) { throw 'Inventory API tests failed to compile' }
    & (Join-Path $out 'inventory-api-tests.exe')
    if ($LASTEXITCODE) { throw 'Inventory API tests failed' }
    & $zig c++ -std=c++20 -O1 (Join-Path $modRoot 'src/equipment-toggle/probe.cpp') -lbcrypt -o (Join-Path $out 'MaoMaoReadOnly.exe') *> (Join-Path $out 'compile-probe.log')
    if ($LASTEXITCODE) { throw 'Read-only probe failed to compile; see compile-probe.log' }
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $priorGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $priorLocal
}
