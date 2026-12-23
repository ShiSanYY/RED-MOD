param([string]$ZigPath='')
$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$prior=Join-Path (Split-Path -Parent $modRoot) '冥想功能'
$out=Join-Path $modRoot 'build/update-2850'
if(Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')){throw 'Published candidate must not be overwritten; choose a new build directory'}
$dep=Join-Path $modRoot 'vendor/safetyhook-0.6.9'
$zig=$ZigPath
if(-not $zig){$zig=Join-Path $prior '.venv/Lib/site-packages/ziglang/zig.exe'}
if(-not (Test-Path -LiteralPath $zig)){$command=Get-Command zig -ErrorAction SilentlyContinue;if($command){$zig=$command.Source}else{throw 'Provide the Zig compiler path with -ZigPath'}}
foreach($gameProcess in @(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)){
 foreach($module in $gameProcess.Modules){if($module.FileName -ieq (Join-Path $out 'CrimsonSurvival.asi')){throw 'Do not rebuild a loaded ASI'}}
}
New-Item -ItemType Directory -Path $out -Force | Out-Null
& $zig version | Set-Content -LiteralPath (Join-Path $out 'compiler-version.txt') -Encoding ascii
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR;$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache';$env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 & $zig cc -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis.log')
 if($LASTEXITCODE -ne 0){throw 'Zydis build failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'hook.obj') *> (Join-Path $out 'hook.log')
 if($LASTEXITCODE -ne 0){throw 'SafetyHook build failed'}
 $flags=@('-std=c++23','-Wall','-Wextra','-Werror','-O2','-DZYDIS_STATIC_BUILD','-DSURVIVAL_DMM','-I',$dep,'-I',(Join-Path $modRoot 'src/game-2850'))
 & $zig c++ @flags -shared (Join-Path $modRoot 'src/game-2850/dmm_bootstrap.cpp') (Join-Path $modRoot 'src/game-2850/dmm_resources.cpp') (Join-Path $modRoot 'src/game-2850/dmm_protection.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -lbcrypt -o (Join-Path $out 'CrimsonSurvival.asi') *> (Join-Path $out 'compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'compile.log');throw 'ASI build failed'}
 & $zig c++ -std=c++23 -O2 -Wall -Wextra -Werror -municode (Join-Path $modRoot 'tests/game-2850/dmm_load_host.cpp') -o (Join-Path $out 'dmm_load_host.exe') *> (Join-Path $out 'host-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'host-compile.log');throw 'Host build failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/game-2850/startup_retry_tests.cpp') -o (Join-Path $out 'startup_retry_tests.exe') *> (Join-Path $out 'retry-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Retry tests build failed'}
 & (Join-Path $out 'startup_retry_tests.exe') | Set-Content -LiteralPath (Join-Path $out 'retry-tests-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Retry tests failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/game-2850/dmm_first_hook.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -o (Join-Path $out 'dmm_first_hook.exe') *> (Join-Path $out 'first-hook-compile.log')
 if($LASTEXITCODE -ne 0){throw 'First hook fixture build failed'}
 & (Join-Path $out 'dmm_first_hook.exe') | Set-Content -LiteralPath (Join-Path $out 'first-hook-result.txt')
 if($LASTEXITCODE -ne 0){throw 'First hook fixture failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/game-2850/near_allocator_tests.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -o (Join-Path $out 'near_allocator_tests.exe') *> (Join-Path $out 'near-allocator-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Near allocator regression build failed'}
 & (Join-Path $out 'near_allocator_tests.exe') | Set-Content -LiteralPath (Join-Path $out 'near-allocator-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Near allocator regression failed'}
 Write-Output 'Automatic ASI built; not deployed to game directory.'
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal;$env:ZIG_LOCAL_CACHE_DIR=$oldLocal}
