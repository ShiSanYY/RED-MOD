param([string]$BuildName='release-1.0.0')
$ErrorActionPreference='Stop'
if($BuildName -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*$'){throw 'Simple build name required'}
$modRoot=Split-Path -Parent $PSScriptRoot
$medRoot=Join-Path (Split-Path -Parent $modRoot) '冥想功能'
$out=Join-Path $modRoot ('build/'+$BuildName)
if(Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')){throw 'Choose a new build name for a published build'}
New-Item -ItemType Directory -Path $out -Force | Out-Null
$zig=Join-Path $medRoot '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=Join-Path $medRoot 'research/third_party/safetyhook-0.6.9'
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
 $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
 $flags=@('-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',$dep,'-I',(Join-Path $modRoot 'src'))
 & $zig cc -std=c11 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis.log')
 if($LASTEXITCODE){throw 'Zydis compile failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'safetyhook.obj') *> (Join-Path $out 'safetyhook.log')
 if($LASTEXITCODE){throw 'SafetyHook compile failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/policy_tests.cpp') -o (Join-Path $out 'policy_tests.exe') *> (Join-Path $out 'policy-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'policy-compile.log') -Tail 30;throw 'Policy compile failed'}
 & (Join-Path $out 'policy_tests.exe') | Tee-Object -FilePath (Join-Path $out 'policy-results.txt')
 if($LASTEXITCODE){throw 'Policy tests failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/frame_tests.cpp') (Join-Path $modRoot 'tests/frame_fixture.S') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -o (Join-Path $out 'frame_tests.exe') *> (Join-Path $out 'frame-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'frame-compile.log') -Tail 30;throw 'Frame fixture compile failed'}
 & (Join-Path $out 'frame_tests.exe') | Tee-Object -FilePath (Join-Path $out 'frame-results.txt')
 if($LASTEXITCODE){throw 'Frame fixture failed'}
 & $zig c++ @flags -shared (Join-Path $modRoot 'src/runtime.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -lbcrypt -o (Join-Path $out 'CrimsonLanternVisibility.asi') *> (Join-Path $out 'runtime-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'runtime-compile.log') -Tail 40;throw 'Runtime compile failed'}
 & $zig c++ @flags -municode (Join-Path $modRoot 'tests/load_host.cpp') -o (Join-Path $out 'load_host.exe') *> (Join-Path $out 'host-compile.log')
 if($LASTEXITCODE){throw 'Host compile failed'}
 & (Join-Path $out 'load_host.exe') (Join-Path $out 'CrimsonLanternVisibility.asi') | Tee-Object -FilePath (Join-Path $out 'load-results.txt')
 if($LASTEXITCODE){throw 'Host rejection failed'}
 & $zig c++ @flags (Join-Path $modRoot 'tests/reader_host.cpp') -o (Join-Path $out 'reader_host.exe') *> (Join-Path $out 'reader-compile.log')
 if($LASTEXITCODE){Get-Content (Join-Path $out 'reader-compile.log') -Tail 30;throw 'Reader compile failed'}
 Get-FileHash -LiteralPath (Join-Path $out 'CrimsonLanternVisibility.asi')
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal;$env:ZIG_LOCAL_CACHE_DIR=$oldLocal}
