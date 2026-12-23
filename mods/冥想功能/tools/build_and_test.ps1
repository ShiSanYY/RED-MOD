$ErrorActionPreference = 'Stop'
$modRoot = Split-Path -Parent $PSScriptRoot
$zig = Join-Path $modRoot '.venv\Lib\site-packages\ziglang\zig.exe'
if (-not (Test-Path -LiteralPath $zig)) { throw 'Missing local Zig toolchain in .venv' }
$buildRoot = Join-Path $modRoot 'build'
New-Item -ItemType Directory -Path $buildRoot -Force | Out-Null
$oldGlobal = $env:ZIG_GLOBAL_CACHE_DIR
$oldLocal = $env:ZIG_LOCAL_CACHE_DIR
try {
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $buildRoot 'zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $buildRoot 'zig-local-cache'
    & $zig c++ -std=c++17 -Wall -Wextra -Werror -O0 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests\controller_tests.cpp') -o (Join-Path $buildRoot 'controller_tests.exe') *> (Join-Path $buildRoot 'compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $buildRoot 'compile.log') -Tail 40; throw 'C++ compilation failed' }
    & (Join-Path $buildRoot 'controller_tests.exe') (Join-Path $buildRoot 'test-data') 2>&1 | Tee-Object -FilePath (Join-Path $buildRoot 'test-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Controller tests failed' }
    & $zig c++ -std=c++17 -Wall -Wextra -Werror -O0 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests\animation_playback_tests.cpp') -o (Join-Path $buildRoot 'animation_playback_tests.exe') *> (Join-Path $buildRoot 'animation-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $buildRoot 'animation-compile.log') -Tail 40; throw 'Animation compilation failed' }
    & (Join-Path $buildRoot 'animation_playback_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $buildRoot 'animation-test-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Animation feedback tests failed' }
    & $zig c++ -std=c++17 -Wall -Wextra -Werror -O0 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/pose_camera_follow_tests.cpp') -o (Join-Path $buildRoot 'pose_camera_follow_tests.exe') *> (Join-Path $buildRoot 'pose-camera-compile.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $buildRoot 'pose-camera-compile.log') -Tail 30; throw 'Pose camera compilation failed' }
    & (Join-Path $buildRoot 'pose_camera_follow_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $buildRoot 'pose-camera-results.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Pose camera tests failed' }
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR = $oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR = $oldLocal
}
