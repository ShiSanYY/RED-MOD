param()
$ErrorActionPreference = 'Stop'
$modPath = Split-Path -Parent $PSScriptRoot
$outPath = Join-Path $modPath 'build/camera-input-observer'
$dllPath = Join-Path $outPath 'CameraInputObserver.dll'
foreach ($game in @(Get-Process -Name CrimsonDesert -ErrorAction SilentlyContinue)) {
    if (@($game.Modules | Where-Object { $_.FileName -eq $dllPath }).Count) { throw 'Mapped observer must not be rebuilt' }
}
New-Item -ItemType Directory -Path $outPath -Force | Out-Null
$priorGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$priorLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $modPath 'build/zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $modPath 'build/zig-local-cache'
    $zigPath = Join-Path $modPath '.venv/Lib/site-packages/ziglang/zig.exe'
    $depPath = Join-Path $modPath 'research/third_party/safetyhook-0.6.9'
    & $zigPath cc -std=c11 -O2 -DZYDIS_STATIC_BUILD -I $depPath -c (Join-Path $depPath 'Zydis.c') -o (Join-Path $outPath 'zydis.obj')
    if ($LASTEXITCODE -ne 0) { throw 'Zydis compile failed' }
    & $zigPath c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $depPath -c (Join-Path $depPath 'safetyhook.cpp') -o (Join-Path $outPath 'safetyhook.obj')
    if ($LASTEXITCODE -ne 0) { throw 'Hook compile failed' }
    $objs = @((Join-Path $outPath 'zydis.obj'), (Join-Path $outPath 'safetyhook.obj'))
    & $zigPath c++ -std=c++23 -Wall -Wextra -Werror -O1 -DZYDIS_STATIC_BUILD -I $depPath -I (Join-Path $modPath 'src') (Join-Path $modPath 'tests/camera_input_observer_tests.cpp') @objs -luser32 -lbcrypt -o (Join-Path $outPath 'tests.exe')
    if ($LASTEXITCODE -ne 0) { throw 'Tests compilation failed' }
    & (Join-Path $outPath 'tests.exe')
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
    & $zigPath c++ -std=c++23 -Wall -Wextra -Werror -O2 -shared -DZYDIS_STATIC_BUILD -I $depPath -I (Join-Path $modPath 'src') (Join-Path $modPath 'src/camera_input_observer_runtime.cpp') @objs -luser32 -lbcrypt -o $dllPath
    if ($LASTEXITCODE -ne 0) { throw 'Runtime compilation failed' }
    & $zigPath c++ -std=c++17 -O2 (Join-Path $modPath 'tests/native_dll_host.cpp') -o (Join-Path $outPath 'native_dll_host.exe')
    if ($LASTEXITCODE -ne 0) { throw 'Fixture compilation failed' }
    $manifest = @{
        dll_sha256 = (Get-FileHash -LiteralPath $dllPath).Hash.ToLowerInvariant()
        fixture_sha256 = (Get-FileHash -LiteralPath (Join-Path $outPath 'native_dll_host.exe')).Hash.ToLowerInvariant()
        purpose = 'Passive camera input observation; original calls unchanged'
    } | ConvertTo-Json
    [IO.File]::WriteAllText((Join-Path $outPath 'BUILD.json'), $manifest)
    if (-not (Test-Path -LiteralPath (Join-Path $outPath 'CameraInputObserver.ini'))) {
        [IO.File]::WriteAllText((Join-Path $outPath 'CameraInputObserver.ini'), "[Observer]`nEnabled=1`nCapture=0`nRequestSerial=0`n")
    }
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $priorGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $priorLocal
}
