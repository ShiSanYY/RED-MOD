$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$prior=Join-Path (Split-Path -Parent $modRoot) '冥想功能'
$out=Join-Path $modRoot 'build/diagnostic-v6'
$zig=Join-Path $prior '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=Join-Path $prior 'research/third_party/safetyhook-0.6.9'
if(Test-Path (Join-Path $out 'LOADED.json')){throw 'Resident DLL must not be overwritten'}
$priorGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$priorLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 New-Item -ItemType Directory -Path $out -Force | Out-Null
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 & $zig cc -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Zydis compilation failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'hook.obj') *> (Join-Path $out 'hook-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Hook compilation failed'}
 $common=@('-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',$dep,'-I',(Join-Path $prior 'src'),'-I',(Join-Path $modRoot 'src/diagnostic-v6'))
 $objects=@((Join-Path $out 'zydis.obj'),(Join-Path $out 'hook.obj'),(Join-Path $modRoot 'src/diagnostic-v6/native_bridge.S'))
 foreach($test in @('bridge_tests','link_probe_tests')) {
  $extra=@();if($test -eq 'bridge_tests'){$extra=@((Join-Path $modRoot 'tests/bridge_fixture.S'))}
  & $zig c++ @common (Join-Path $modRoot "tests/$test.cpp") @extra @objects -lbcrypt -o (Join-Path $out "$test.exe") *> (Join-Path $out "$test-compile.log")
  if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out "$test-compile.log") -Tail 25;throw "$test compilation failed"}
  & (Join-Path $out "$test.exe") | Tee-Object -FilePath (Join-Path $out "$test-result.txt")
  if($LASTEXITCODE -ne 0){throw "$test failed"}
 }
 & $zig c++ @common -shared (Join-Path $modRoot 'src/diagnostic-v6/alert_trial.cpp') @objects -lbcrypt -o (Join-Path $out 'SheathedAlertLinkScopeProbe.dll') *> (Join-Path $out 'dll-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'dll-compile.log') -Tail 25;throw 'DLL compilation failed'}
 & $zig c++ -O2 (Join-Path $prior 'tests/native_dll_host.cpp') -o (Join-Path $out 'native_dll_host.exe') *> (Join-Path $out 'host-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Fixture compilation failed'}
 $manifest=@{dll_sha256=(Get-FileHash (Join-Path $out 'SheathedAlertLinkScopeProbe.dll')).Hash.ToLowerInvariant();fixture_sha256=(Get-FileHash (Join-Path $out 'native_dll_host.exe')).Hash.ToLowerInvariant();game_sha256='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454';game_verified=$false;status='offline tests passed; observation first'}
 [IO.File]::WriteAllText((Join-Path $out 'BUILD.json'),($manifest|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
 [IO.File]::WriteAllText((Join-Path $out 'SheathedAlertLinkScopeProbe.ini'),"[Trial]`nMode=0`nSerial=0`n",[Text.Encoding]::ASCII)
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$priorGlobal;$env:ZIG_LOCAL_CACHE_DIR=$priorLocal}
