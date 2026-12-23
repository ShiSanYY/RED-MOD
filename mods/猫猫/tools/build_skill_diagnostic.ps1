$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$projectRoot=Split-Path -Parent (Split-Path -Parent $modRoot)
$dep=Join-Path $projectRoot 'tools/patch-coordination/build'
$zig=Join-Path $projectRoot 'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
$out=Join-Path $modRoot 'build/skill-diagnostic'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $out 'global-cache'
    $env:ZIG_LOCAL_CACHE_DIR=Join-Path $out 'local-cache'
    & $zig c++ -std=c++23 -O2 -shared -DZYDIS_STATIC_BUILD -I (Join-Path $dep 'standard') (Join-Path $modRoot 'src/skill-diagnostic/runtime.cpp') (Join-Path $dep 'standard/hook.obj') (Join-Path $dep 'zydis.obj') -lbcrypt -o (Join-Path $out 'MaoMao.asi') *> (Join-Path $out 'compile.log')
    if($LASTEXITCODE){throw 'Diagnostic build failed'}
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR=$oldLocal
}
