$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$prior=Join-Path (Split-Path -Parent $modRoot) '冥想功能'
$out=Join-Path $modRoot 'build/release-1.0.0'
$zig=Join-Path $prior '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=Join-Path $prior 'research/third_party/safetyhook-0.6.9'
foreach($gameProcess in @(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)){
 foreach($module in $gameProcess.Modules){if($module.FileName.StartsWith($out,[StringComparison]::OrdinalIgnoreCase)){throw 'Do not overwrite a resident release.'}}
}
New-Item -ItemType Directory -Path $out -Force | Out-Null
$previousGlobal=$env:ZIG_GLOBAL_CACHE_DIR;$previousLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache';$env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 $common=@('-std=c++23','-Wall','-Wextra','-Werror','-O2','-DZYDIS_STATIC_BUILD','-I',$dep,'-I',(Join-Path $prior 'src'),'-I',(Join-Path $modRoot 'src'))
 & $zig cc -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis.log')
 if($LASTEXITCODE -ne 0){throw 'Zydis build failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'hook.obj') *> (Join-Path $out 'hook.log')
 if($LASTEXITCODE -ne 0){throw 'Hook build failed'}
 foreach($job in @(@('resource_runtime.cpp','SurvivalResources.dll'),@('protection_runtime.cpp','SurvivalProtection.dll'))){
  & $zig c++ @common -shared (Join-Path $modRoot ('src/'+$job[0])) (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -lbcrypt -o (Join-Path $out $job[1]) *> (Join-Path $out ($job[1]+'.log'))
  if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out ($job[1]+'.log'));throw 'Release module build failed'}
 }
 & $zig c++ @common -municode (Join-Path $modRoot 'tests/runtime_config_tests.cpp') -o (Join-Path $out 'runtime_config_tests.exe') *> (Join-Path $out 'config-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'config-compile.log');throw 'Configuration tests build failed'}
 & (Join-Path $out 'runtime_config_tests.exe') (Join-Path $out 'config-test.ini') | Tee-Object -FilePath (Join-Path $out 'config-tests-result.txt')
 if($LASTEXITCODE -ne 0){throw 'Configuration tests failed'}
 Write-Output 'Persistent release modules built outside game directory; not loaded into game.'
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$previousGlobal;$env:ZIG_LOCAL_CACHE_DIR=$previousLocal}
