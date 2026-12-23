$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$out=Join-Path $modRoot 'build/campfire-probe-0.1.0'
if(Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')) {throw 'Published probe must not be overwritten'}
New-Item -ItemType Directory -Path $out -Force | Out-Null
& (Join-Path $modRoot '.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'verify_campfire_probe.py')
if($LASTEXITCODE -ne 0){throw 'Static native contract guard failed'}
$dep=Join-Path $modRoot 'research/third_party/safetyhook-0.6.9'
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
    & (Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe') c++ -std=c++23 -Wall -Wextra -Werror -O2 -DZYDIS_STATIC_BUILD -I $dep -I (Join-Path $modRoot 'src/game-2850') -shared (Join-Path $modRoot 'src/campfire-2850/campfire_probe.cpp') (Join-Path $modRoot 'build/update-2850/safetyhook.obj') (Join-Path $modRoot 'build/update-2850/zydis.obj') -lbcrypt -luser32 -o (Join-Path $out 'CrimsonCampfireProbe.asi') *> (Join-Path $out 'compile.log')
    if($LASTEXITCODE -ne 0){Get-Content (Join-Path $out 'compile.log') -Tail 30;throw 'Probe compilation failed'}
    $hostExe=Join-Path $modRoot 'build/update-2850/release_load_host.exe'
    & $hostExe (Join-Path $out 'CrimsonCampfireProbe.asi') 5 2>&1 | Tee-Object -FilePath (Join-Path $out 'wrong-host.txt')
    if($LASTEXITCODE -ne 0){throw 'Wrong-host rejection failed'}
    Copy-Item -LiteralPath $hostExe -Destination (Join-Path $out 'CrimsonDesert.exe')
    & (Join-Path $out 'CrimsonDesert.exe') (Join-Path $out 'CrimsonCampfireProbe.asi') 5 2>&1 | Tee-Object -FilePath (Join-Path $out 'wrong-hash.txt')
    if($LASTEXITCODE -ne 0){throw 'Wrong-hash rejection failed'}
    @{
        kind='diagnostic-only'; version='0.1.0'; game_version='1.0.0.2850';
        native_creation_hook='0x857970'; gameplay_verified=$false;
        spawned_objects=$false; deployed=$false; guard_tests='passed';
        sha256=(Get-FileHash -LiteralPath (Join-Path $out 'CrimsonCampfireProbe.asi')).Hash.ToLowerInvariant()
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out 'BUILD.json') -Encoding utf8
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR=$oldLocal
}
