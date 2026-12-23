$ErrorActionPreference = 'Stop'
$modRoot = Split-Path -Parent $PSScriptRoot
$buildRoot = Join-Path $modRoot 'build'
$out = Join-Path $buildRoot 'menu-return-observer'
$dep = Join-Path $modRoot 'research/third_party/safetyhook-0.6.9'
$zig = Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe'
foreach ($game in @(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)) {
    if (@($game.Modules | Where-Object { $_.FileName -eq (Join-Path $out 'MenuReturnObserver.dll') }).Count) { throw 'Observer mapped: rebuilding is prohibited' }
}
$oldGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$oldLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    New-Item -ItemType Directory -Path $out -Force | Out-Null
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $buildRoot 'zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $buildRoot 'zig-local-cache'
    & $zig cc -std=c11 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis-compile.log')
    if ($LASTEXITCODE -ne 0) { throw 'Zydis compilation failed' }
    & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'safetyhook.obj') *> (Join-Path $out 'hook-compile.log')
    if ($LASTEXITCODE -ne 0) { throw 'SafetyHook compilation failed' }
    & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/menu_return_observer_tests.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -lbcrypt -o (Join-Path $out 'observer_tests.exe') *> (Join-Path $out 'tests-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'tests-compile.log') -Tail 35; throw 'Tests compilation failed' }
    & (Join-Path $out 'observer_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'tests-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
    & $zig c++ -std=c++23 -Wall -Wextra -Werror -O2 -g -shared -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'src/menu_return_observer_runtime.cpp') (Join-Path $out 'zydis.obj') (Join-Path $out 'safetyhook.obj') -lbcrypt -o (Join-Path $out 'MenuReturnObserver.dll') *> (Join-Path $out 'runtime-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $out 'runtime-compile.log') -Tail 40; throw 'Runtime compilation failed' }
    & $zig c++ -std=c++17 -O2 (Join-Path $modRoot 'tests/native_dll_host.cpp') -o (Join-Path $out 'native_dll_host.exe') *> (Join-Path $out 'host-compile.log')
    if ($LASTEXITCODE -ne 0) { throw 'Host compilation failed' }
    @{
        dll_sha256 = (Get-FileHash -LiteralPath (Join-Path $out 'MenuReturnObserver.dll') -Algorithm SHA256).Hash.ToLowerInvariant()
        fixture_sha256 = (Get-FileHash -LiteralPath (Join-Path $out 'native_dll_host.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
        game_sha256 = '4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
        purpose = 'passive bounded menu request observer; no suppression or added gameplay calls'
        game_verified = $false
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out 'BUILD.json') -Encoding utf8
    if (-not (Test-Path -LiteralPath (Join-Path $out 'MenuReturnObserver.ini'))) {
        @'
; Passive menu observation. No menu or animation commands.
; Each new serial with Capture=1 records for at most 120 seconds.
; At most 64 records in the entire process lifetime. Never hot reload.
[Observer]
Enabled=1
Capture=0
RequestSerial=0
'@ | Set-Content -LiteralPath (Join-Path $out 'MenuReturnObserver.ini') -Encoding ascii
    }
    Get-Item -LiteralPath (Join-Path $out 'MenuReturnObserver.dll') | Select-Object FullName,Length
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $oldLocal
}
