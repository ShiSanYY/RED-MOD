$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$prior=Join-Path (Split-Path -Parent $modRoot) '冥想功能'
$out=Join-Path $modRoot 'build/release-1.0.0'
$zig=Join-Path $prior '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=Join-Path $prior 'research/third_party/safetyhook-0.6.9'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 & $zig cc -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis.log')
 if($LASTEXITCODE -ne 0){throw 'Zydis failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'hook.obj') *> (Join-Path $out 'hook.log')
 if($LASTEXITCODE -ne 0){throw 'Hook failed'}
 $common=@('-std=c++23','-Wall','-Wextra','-Werror','-O2','-DZYDIS_STATIC_BUILD','-I',$dep,'-I',(Join-Path $prior 'src'),'-I',(Join-Path $modRoot 'src'))
 & $zig c++ @common (Join-Path $modRoot 'tests/release_tests.cpp') (Join-Path $modRoot 'tests/bridge_fixture.S') (Join-Path $modRoot 'src/native_bridge.S') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -lbcrypt -o (Join-Path $out 'release_tests.exe') *> (Join-Path $out 'test-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'test-compile.log');throw 'Test compile failed'}
 & (Join-Path $out 'release_tests.exe') | Tee-Object -FilePath (Join-Path $out 'test-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Release tests failed'}
 & $zig c++ @common -shared (Join-Path $modRoot 'src/firearm_release.cpp') (Join-Path $modRoot 'src/native_bridge.S') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -lbcrypt -o (Join-Path $out 'CrimsonFirearmReload.asi') *> (Join-Path $out 'release-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'release-compile.log');throw 'Release compile failed'}
 Write-Output 'Release build and production checks passed.'
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal;$env:ZIG_LOCAL_CACHE_DIR=$oldLocal}
