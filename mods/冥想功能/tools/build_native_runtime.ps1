param(
    [ValidateSet('native-trial-cached-dance')]
    [string]$OutputFolder = 'native-trial-cached-dance'
)
$ErrorActionPreference = 'Stop'
$modRoot = Split-Path -Parent $PSScriptRoot
$buildRoot = Join-Path $modRoot 'build'
# Preserve stage 64's pinned, still-running DLL and first-success evidence.
$trialRoot = Join-Path $buildRoot $OutputFolder
$depRoot = Join-Path $modRoot 'research/third_party/safetyhook-0.6.9'
$zig = Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe'
$oldGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$oldLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    New-Item -ItemType Directory -Path $trialRoot -Force | Out-Null
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $buildRoot 'zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $buildRoot 'zig-local-cache'
    & $zig c++ -std=c++17 -Wall -Wextra -Werror -O0 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/native_clip_resolver_tests.cpp') -o (Join-Path $trialRoot 'native_resolver_tests.exe') *> (Join-Path $trialRoot 'resolver-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $trialRoot 'resolver-compile.log') -Tail 30; throw 'Native resolver compilation failed' }
    & (Join-Path $trialRoot 'native_resolver_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $trialRoot 'resolver-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Native resolver tests failed' }
    $zydis = Join-Path $trialRoot 'zydis.obj'
    $hook = Join-Path $trialRoot 'safetyhook.obj'
    & $zig cc -std=c11 -O2 -DZYDIS_STATIC_BUILD -I $depRoot -c (Join-Path $depRoot 'Zydis.c') -o $zydis *> (Join-Path $trialRoot 'zydis-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $trialRoot 'zydis-compile.log') -Tail 30; throw 'Zydis compilation failed' }
    & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $depRoot -c (Join-Path $depRoot 'safetyhook.cpp') -o $hook *> (Join-Path $trialRoot 'hook-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $trialRoot 'hook-compile.log') -Tail 30; throw 'SafetyHook compilation failed' }
    & $zig c++ -std=c++23 -Wall -Wextra -O1 -g -DTRIAL_REAL_HOOK -DZYDIS_STATIC_BUILD -I $depRoot -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/native_clip_trial_tests.cpp') $zydis $hook -o (Join-Path $trialRoot 'native_hook_fixture.exe') *> (Join-Path $trialRoot 'fixture-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $trialRoot 'fixture-compile.log') -Tail 30; throw 'Native hook fixture compilation failed' }
    & (Join-Path $trialRoot 'native_hook_fixture.exe') 2>&1 | Tee-Object -FilePath (Join-Path $trialRoot 'fixture-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Own-process native hook fixture failed; do not build game trial' }
    & $zig c++ -std=c++23 -Wall -Wextra -O2 -g -shared -DZYDIS_STATIC_BUILD -I $depRoot -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'src/native_trial_runtime.cpp') $zydis $hook -lbcrypt -luser32 -o (Join-Path $trialRoot 'NativeClipTrial.dll') *> (Join-Path $trialRoot 'runtime-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $trialRoot 'runtime-compile.log') -Tail 40; throw 'Native trial DLL compilation failed' }
    & $zig c++ -std=c++17 -O2 (Join-Path $modRoot 'tests/native_dll_host.cpp') -o (Join-Path $trialRoot 'native_dll_host.exe') *> (Join-Path $trialRoot 'dll-host-compile.log')
    if ($LASTEXITCODE -ne 0) { throw 'DLL host fixture compilation failed' }
    @{
        dll_sha256 = (Get-FileHash -LiteralPath (Join-Path $trialRoot 'NativeClipTrial.dll') -Algorithm SHA256).Hash.ToLowerInvariant()
        fixture_sha256 = (Get-FileHash -LiteralPath (Join-Path $trialRoot 'native_dll_host.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
        game_sha256 = '4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
        safetyhook = 'v0.6.9'
        game_verified = $false
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $trialRoot 'BUILD.json') -Encoding utf8
    $config = Join-Path $trialRoot 'NativeClipTrial.ini'
    if (-not (Test-Path -LiteralPath $config)) {
        @'
; Experimental single-clip trial. Not the complete meditation mod.
; 1 = sit down; 2 = seated clip; 3 = stand up; 0 = cancel pending trial.
; 10..14 = exact cached sword body 00..04. Missing variants are refused.
; Body-only diagnostic: no matching camera, loop or full meditation sequence.
; Increment RequestSerial to request one trial AFTER loading; initial value is ignored.
; Foreground game must be idle within ten seconds. Each body channel submits once.
[Trial]
Enabled=1
Clip=0
RequestSerial=0
'@ | Set-Content -LiteralPath $config -Encoding ascii
    }
    Get-Item -LiteralPath (Join-Path $trialRoot 'NativeClipTrial.dll') | Select-Object FullName,Length
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $oldLocal
}
