$ErrorActionPreference='Stop'
$mod=Split-Path -Parent $PSScriptRoot
$zig=Join-Path (Split-Path -Parent $mod) '冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
$out=Join-Path $mod 'build/update-2850'
$dep=Join-Path $mod 'vendor/safetyhook-0.6.9'
$savedGlobal=$env:ZIG_GLOBAL_CACHE_DIR;$savedLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $mod 'build/zig-global-cache';$env:ZIG_LOCAL_CACHE_DIR=Join-Path $mod 'build/zig-local-cache'
 $flags=@('-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',(Join-Path $mod 'src/game-2850'),'-I',$dep)
 $results=@()
 foreach($test in @('resource_policy_tests','controlled_actor_tests','hook_tests','protection_tests','runtime_config_tests')) {
  [string[]]$extra=@()
  if($test -eq 'hook_tests'){$extra+=Join-Path $mod 'tests/game-2850/hook_fixture.S'}
  if($test -eq 'protection_tests'){$extra+=Join-Path $mod 'tests/game-2850/protection_fixture.S'}
  if($test -eq 'runtime_config_tests'){$extra+='-municode'}
  & $zig c++ @flags (Join-Path $mod "tests/game-2850/$test.cpp") @extra (Join-Path $out 'zydis.obj') (Join-Path $out 'hook.obj') -lbcrypt -o (Join-Path $out "$test.exe") *> (Join-Path $out "$test-compile.log")
  if($LASTEXITCODE){Get-Content -LiteralPath (Join-Path $out "$test-compile.log") -Tail 15;throw 'Regression compile failed'}
  & (Join-Path $out "$test.exe") (Join-Path $out 'config-test.ini') *> (Join-Path $out "$test-result.txt")
  if($LASTEXITCODE){Get-Content -LiteralPath (Join-Path $out "$test-result.txt");throw 'Regression failed'}
  $results+=@{name=$test;result=(Get-Content -LiteralPath (Join-Path $out "$test-result.txt") -Raw).Trim()}
 }
 $results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $out 'REGRESSION.json') -Encoding utf8
 $results | ConvertTo-Json -Depth 4
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$savedGlobal;$env:ZIG_LOCAL_CACHE_DIR=$savedLocal}
