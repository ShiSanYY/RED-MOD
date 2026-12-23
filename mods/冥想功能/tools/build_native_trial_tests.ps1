$ErrorActionPreference = 'Stop'
$modRoot = Split-Path -Parent $PSScriptRoot
$buildRoot = Join-Path $modRoot 'build'
$zig = Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe'
$oldGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$oldLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $buildRoot 'zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $buildRoot 'zig-local-cache'
    & $zig c++ -std=c++17 -Wall -Wextra -Werror -O0 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/native_clip_trial_tests.cpp') -o (Join-Path $buildRoot 'native_clip_trial_tests.exe') *> (Join-Path $buildRoot 'native-trial-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $buildRoot 'native-trial-compile.log') -Tail 40; throw 'Native request trial test compilation failed' }
    & (Join-Path $buildRoot 'native_clip_trial_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $buildRoot 'native-trial-test-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Native request trial tests failed' }
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $oldLocal
}
