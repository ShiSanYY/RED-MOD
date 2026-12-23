$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$projectRoot=Split-Path -Parent (Split-Path -Parent $modRoot)
$dep=Join-Path $projectRoot 'tools/patch-coordination/build'
$zig=Join-Path $projectRoot 'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
$out=Join-Path $modRoot 'build/hand-event-0.6.5'
$src=Join-Path $modRoot 'src/hand-event-0.6.5'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $out 'global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $out 'local-cache'
 & $zig c++ -std=c++23 -O2 -shared -DZYDIS_STATIC_BUILD -I (Join-Path $dep 'standard') (Join-Path $src 'runtime.cpp') (Join-Path $dep 'standard/hook.obj') (Join-Path $dep 'zydis.obj') -lbcrypt -o (Join-Path $out 'BiJiAoNeiTiHuan.asi') *> (Join-Path $out 'compile.log')
 if($LASTEXITCODE){throw 'Runtime build failed'}
 foreach($test in @('registry_reader_test','scope_test','record_slots_test','hand_scope_test')) {
  & $zig c++ -std=c++23 -O2 (Join-Path $src ($test+'.cpp')) -o (Join-Path $out ($test+'.exe')) *> (Join-Path $out ($test+'-compile.log'))
  if($LASTEXITCODE){throw "$test build failed"}
  & (Join-Path $out ($test+'.exe'))
  if($LASTEXITCODE){throw "$test failed"}
 }
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I (Join-Path $dep 'standard') (Join-Path $src 'hand_hook_install_test.cpp') (Join-Path $dep 'standard/hook.obj') (Join-Path $dep 'zydis.obj') -o (Join-Path $out 'hand_hook_install_test.exe') *> (Join-Path $out 'hand_hook_install_test-compile.log')
 if($LASTEXITCODE){throw 'Hand hook fixture build failed'}
 & (Join-Path $out 'hand_hook_install_test.exe')
 if($LASTEXITCODE){throw 'Hand hook fixture failed'}
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal;$env:ZIG_LOCAL_CACHE_DIR=$oldLocal}


