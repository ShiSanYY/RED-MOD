$ErrorActionPreference = 'Stop'
$modRoot = Split-Path -Parent $PSScriptRoot
$projectRoot = Split-Path -Parent (Split-Path -Parent $modRoot)
$dep = Join-Path $projectRoot 'tools/patch-coordination/build'
$zig = Join-Path $projectRoot 'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
$out = Join-Path $modRoot 'build/equipment-toggle'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$priorGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$priorLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $out 'global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $out 'local-cache'
    & $zig c++ -std=c++23 -O2 -shared -DZYDIS_STATIC_BUILD -I (Join-Path $dep 'standard') (Join-Path $modRoot 'src/equipment-toggle/runtime.cpp') (Join-Path $dep 'standard/hook.obj') (Join-Path $dep 'zydis.obj') -lbcrypt -o (Join-Path $out 'MaoMao.asi') *> (Join-Path $out 'compile-runtime.log')
    if ($LASTEXITCODE) { throw 'Equipment trial build failed; see compile-runtime.log' }
    & $zig c++ -std=c++23 -O1 -municode -DZYDIS_STATIC_BUILD -I (Join-Path $dep 'standard') (Join-Path $modRoot 'src/equipment-toggle/hook_tests.cpp') (Join-Path $dep 'standard/hook.obj') (Join-Path $dep 'zydis.obj') -o (Join-Path $out 'hook-tests.exe') *> (Join-Path $out 'compile-hook-tests.log')
    if ($LASTEXITCODE) { throw 'Hook test build failed; see compile-hook-tests.log' }
    & (Join-Path $out 'hook-tests.exe') (Join-Path $out 'MaoMao.asi')
    if ($LASTEXITCODE) { throw 'Hook/host test failed' }
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $priorGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $priorLocal
}

