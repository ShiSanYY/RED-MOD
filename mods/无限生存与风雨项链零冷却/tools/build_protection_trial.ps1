$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$prior=Join-Path (Split-Path -Parent $modRoot) '冥想功能'
$out=Join-Path $modRoot 'build/protection-trial-v1'
$zig=Join-Path $prior '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=Join-Path $prior 'research/third_party/safetyhook-0.6.9'
$candidatePath=Join-Path $out 'ProtectionTrial.dll'
$runningGames=@(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)
foreach($gameProcess in $runningGames){
 foreach($module in $gameProcess.Modules){
  if([StringComparer]::OrdinalIgnoreCase.Equals($module.FileName,$candidatePath)){throw 'Candidate remains loaded in game; use a new build directory, never overwrite a resident DLL.'}
 }
}
New-Item -ItemType Directory -Path $out -Force | Out-Null
$previousGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$previousLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 $common=@('-std=c++23','-Wall','-Wextra','-Werror','-O2','-DZYDIS_STATIC_BUILD','-I',$dep,'-I',(Join-Path $prior 'src'),'-I',(Join-Path $modRoot 'src'))
 & $zig c++ @common (Join-Path $modRoot 'tests/resource_policy_tests.cpp') -o (Join-Path $out 'resource_policy_tests.exe') *> (Join-Path $out 'tests-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'tests-compile.log');throw 'Test build failed'}
 & (Join-Path $out 'resource_policy_tests.exe') | Tee-Object -FilePath (Join-Path $out 'tests-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Policy tests failed'}
 & $zig cc -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis.log')
 if($LASTEXITCODE -ne 0){throw 'Zydis build failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'hook.obj') *> (Join-Path $out 'hook.log')
 if($LASTEXITCODE -ne 0){throw 'Hook build failed'}
 & $zig c++ @common (Join-Path $modRoot 'tests/hook_tests.cpp') (Join-Path $modRoot 'tests/hook_fixture.S') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -o (Join-Path $out 'hook_tests.exe') *> (Join-Path $out 'hook-tests-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'hook-tests-compile.log');throw 'Hook fixture build failed'}
 & (Join-Path $out 'hook_tests.exe') | Tee-Object -FilePath (Join-Path $out 'hook-tests-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Native hook tests failed'}
 & $zig c++ @common (Join-Path $modRoot 'tests/protection_tests.cpp') (Join-Path $modRoot 'tests/protection_fixture.S') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -o (Join-Path $out 'protection_tests.exe') *> (Join-Path $out 'protection-tests-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'protection-tests-compile.log');throw 'Protection tests build failed'}
 & (Join-Path $out 'protection_tests.exe') | Tee-Object -FilePath (Join-Path $out 'protection-tests-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Protection tests failed'}
 & $zig c++ @common (Join-Path $modRoot 'tests/controlled_actor_tests.cpp') -lbcrypt -o (Join-Path $out 'controlled_actor_tests.exe') *> (Join-Path $out 'controlled-actor-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'controlled-actor-compile.log');throw 'Controlled actor tests build failed'}
 & (Join-Path $out 'controlled_actor_tests.exe') | Tee-Object -FilePath (Join-Path $out 'controlled-actor-tests-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Controlled actor tests failed'}
 & $zig c++ @common -shared (Join-Path $modRoot 'src/protection_trial.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -lbcrypt -o (Join-Path $out 'ProtectionTrial.dll') *> (Join-Path $out 'compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'compile.log');throw 'Candidate build failed'}
 Write-Output 'Resource-only dormant candidate built; not installed and not game-validated.'
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$previousGlobal;$env:ZIG_LOCAL_CACHE_DIR=$previousLocal}





