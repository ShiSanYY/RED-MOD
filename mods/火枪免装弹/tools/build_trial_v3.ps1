$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$prior=Join-Path (Split-Path -Parent $modRoot) '冥想功能'
$out=Join-Path $modRoot 'build/trial-v3'
$zig=Join-Path $prior '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=Join-Path $prior 'research/third_party/safetyhook-0.6.9'
$target=Join-Path $out 'FirearmReload.dll'
if(Test-Path (Join-Path $out 'LOADED.json')){throw 'Build marked loaded: do not overwrite resident DLL; use a new build directory'}
$previousGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$previousLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 New-Item -ItemType Directory -Path $out -Force | Out-Null
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 & $zig cc -std=c11 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Zydis compilation failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'safetyhook.obj') *> (Join-Path $out 'hook-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Hook compilation failed'}
 & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/reload_policy_tests.cpp') -o (Join-Path $out 'policy_tests.exe') *> (Join-Path $out 'tests-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'tests-compile.log');throw 'Tests compilation failed'}
 & (Join-Path $out 'policy_tests.exe')
 if($LASTEXITCODE -ne 0){throw 'Policy test failed'}
 & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -DZYDIS_STATIC_BUILD -I $dep (Join-Path $modRoot 'tests/hook_abi_tests.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -o (Join-Path $out 'hook_abi_tests.exe') *> (Join-Path $out 'abi-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'abi-compile.log');throw 'ABI compilation failed'}
 & (Join-Path $out 'hook_abi_tests.exe')
 if($LASTEXITCODE -ne 0){throw 'Real hook ABI test failed'}
 & (Join-Path $prior '.venv/Scripts/python.exe') -B (Join-Path $modRoot 'tools/generate_bridge.py')
 if($LASTEXITCODE -ne 0){throw 'Assembly generation failed'}
 foreach($test in @('v1_regression','bridge_regression','runtime_v3_tests')) {
  $sources=@((Join-Path $modRoot "tests/$test.cpp"),(Join-Path $modRoot 'tests/bridge_fixture.S'))
  if($test -ne 'v1_regression'){$sources += (Join-Path $modRoot 'src/native_bridge.S')}
  & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $prior 'src') -I (Join-Path $modRoot 'src') @sources (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -lbcrypt -o (Join-Path $out "$test.exe") *> (Join-Path $out "$test-compile.log")
  if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out "$test-compile.log");throw "$test compilation failed"}
  & (Join-Path $out "$test.exe") | Tee-Object -FilePath (Join-Path $out "$test-result.txt")
  if($LASTEXITCODE -ne 0){throw "$test failed"}
 }
 & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -g -shared -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $prior 'src') -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'src/firearm_runtime_v3.cpp') (Join-Path $modRoot 'src/native_bridge.S') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -lbcrypt -o $target *> (Join-Path $out 'runtime-compile.log')
 if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'runtime-compile.log') -Tail 35;throw 'Runtime compilation failed'}
 & $zig c++ -std=c++17 -O2 (Join-Path $prior 'tests/native_dll_host.cpp') -o (Join-Path $out 'native_dll_host.exe') *> (Join-Path $out 'host-compile.log')
 if($LASTEXITCODE -ne 0){throw 'Fixture compilation failed'}
 $manifest=@{dll_sha256=(Get-FileHash $target).Hash.ToLowerInvariant();fixture_sha256=(Get-FileHash (Join-Path $out 'native_dll_host.exe')).Hash.ToLowerInvariant();game_sha256='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454';status='v3 offline regression passed; game observation required';game_verified=$false}
 [IO.File]::WriteAllText((Join-Path $out 'BUILD.json'),($manifest|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
 if(-not(Test-Path (Join-Path $out 'FirearmReload.ini'))){[IO.File]::WriteAllText((Join-Path $out 'FirearmReload.ini'),"[Trial]`nMode=0`nSerial=0`n",[Text.Encoding]::ASCII)}
 Write-Output 'Build and exhaustive policy checks passed; game functionality unverified.'
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$previousGlobal;$env:ZIG_LOCAL_CACHE_DIR=$previousLocal}
