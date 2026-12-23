$ErrorActionPreference='Stop'
$r=Split-Path -Parent $PSScriptRoot
$zig=Join-Path (Split-Path -Parent $r) '冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
$out=Join-Path $r 'build/startup-probe-v1'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$env:ZIG_GLOBAL_CACHE_DIR=Join-Path $r 'build/zig-global-cache'
$env:ZIG_LOCAL_CACHE_DIR=Join-Path $r 'build/zig-local-cache'
& $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I "$r/vendor/safetyhook-0.6.9" -I "$r/src" -shared "$r/src/dmm_startup_probe.cpp" "$r/build/dmm-1.0.1/zydis.obj" "$r/build/dmm-1.0.1/hook.obj" -lbcrypt -o "$out/StartupProbe.dll"
if($LASTEXITCODE -ne 0){throw 'Probe build failed'}
