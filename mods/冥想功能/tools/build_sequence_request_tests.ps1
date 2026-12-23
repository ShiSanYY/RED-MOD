$ErrorActionPreference='Stop'
$modRoot=Split-Path -Parent $PSScriptRoot
$out=Join-Path $modRoot 'build/sequence-request-tests'
$zig=Join-Path $modRoot '.venv/Lib/site-packages/ziglang/zig.exe'
$oldGlobal=$env:ZIG_GLOBAL_CACHE_DIR
$oldLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
    New-Item -ItemType Directory -Path $out -Force | Out-Null
    $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $modRoot 'build/zig-global-cache'
    $env:ZIG_LOCAL_CACHE_DIR=Join-Path $modRoot 'build/zig-local-cache'
    & $zig c++ -std=c++23 -Wall -Wextra -Werror -O1 -g -I (Join-Path $modRoot 'src') (Join-Path $modRoot 'tests/sequence_request_tests.cpp') -o (Join-Path $out 'sequence_request_tests.exe') *> (Join-Path $out 'compile.log')
    if($LASTEXITCODE -ne 0){Get-Content -LiteralPath (Join-Path $out 'compile.log') -Tail 35;throw 'Compilation failed'}
    & (Join-Path $out 'sequence_request_tests.exe') 2>&1 | Tee-Object -FilePath (Join-Path $out 'results.txt')
    if($LASTEXITCODE -ne 0){throw 'Tests failed'}
} finally {
    $env:ZIG_GLOBAL_CACHE_DIR=$oldGlobal
    $env:ZIG_LOCAL_CACHE_DIR=$oldLocal
}
