param([Parameter(Mandatory)][ValidateSet('火枪免装弹','取消收武器警惕状态')][string]$ModName)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$mod=Join-Path $root "mods/$ModName"
$prior=Join-Path $root 'mods/冥想功能'
$zig=Join-Path $prior '.venv/Lib/site-packages/ziglang/zig.exe'
$dep=if($ModName -eq '火枪免装弹'){Join-Path $prior 'research/third_party/safetyhook-0.6.9'}else{Join-Path $mod 'vendor/safetyhook-0.6.9'}
$src=Join-Path $mod 'src/game-2850'
$out=Join-Path $mod 'build/update-2850'
if(Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')){throw 'Already published; use a new build directory'}
New-Item -ItemType Directory -Path $out -Force | Out-Null
$savedGlobal=$env:ZIG_GLOBAL_CACHE_DIR;$savedLocal=$env:ZIG_LOCAL_CACHE_DIR
try {
 $env:ZIG_GLOBAL_CACHE_DIR=Join-Path $mod 'build/zig-global-cache';$env:ZIG_LOCAL_CACHE_DIR=Join-Path $mod 'build/zig-local-cache'
 & $zig cc -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'Zydis.c') -o (Join-Path $out 'zydis.obj') *> (Join-Path $out 'zydis.log')
 if($LASTEXITCODE){throw 'Zydis compile failed'}
 & $zig c++ -std=c++23 -O2 -DZYDIS_STATIC_BUILD -I $dep -c (Join-Path $dep 'safetyhook.cpp') -o (Join-Path $out 'hook.obj') *> (Join-Path $out 'hook.log')
 if($LASTEXITCODE){throw 'Hook compile failed'}
 $flags=@('-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',$src,'-I',$dep)
 $objects=@((Join-Path $out 'zydis.obj'),(Join-Path $out 'hook.obj'),(Join-Path $src 'native_bridge.S'))
 $tests=if($ModName -eq '火枪免装弹'){@('release_tests')}else{@('bridge_tests','release_policy_tests')}
 foreach($test in $tests){
  [string[]]$extra=if($test -ne 'release_policy_tests'){@((Join-Path $mod 'tests/game-2850/bridge_fixture.S'))}else{@()}
  & $zig c++ @flags (Join-Path $mod "tests/game-2850/$test.cpp") @extra @objects -lbcrypt -o (Join-Path $out "$test.exe") *> (Join-Path $out "$test-compile.log")
  if($LASTEXITCODE){Get-Content -LiteralPath (Join-Path $out "$test-compile.log") -Tail 15;throw 'Test compile failed'}
  & (Join-Path $out "$test.exe") *> (Join-Path $out "$test-result.txt")
  if($LASTEXITCODE){Get-Content -LiteralPath (Join-Path $out "$test-result.txt");throw 'Test failed'}
 }
 $name=if($ModName -eq '火枪免装弹'){'CrimsonFirearmReload'}else{'CrimsonSheathedMovement'}
 $entry=if($ModName -eq '火枪免装弹'){'firearm_release.cpp'}else{'sheathed_alert.cpp'}
 & $zig c++ @flags -shared (Join-Path $src $entry) @objects -lbcrypt -o (Join-Path $out "$name.asi") *> (Join-Path $out 'asi-compile.log')
 if($LASTEXITCODE){Get-Content -LiteralPath (Join-Path $out 'asi-compile.log') -Tail 15;throw 'ASI compile failed'}
 & $zig c++ -std=c++23 -O2 -Wall -Wextra -Werror -municode (Join-Path $PSScriptRoot 'updated_host.cpp') -o (Join-Path $out 'owned_host.exe') *> (Join-Path $out 'host-compile.log')
 if($LASTEXITCODE){throw 'Host compile failed'}
 $export=if($ModName -eq '火枪免装弹'){'FirearmReloadStatus'}else{'SheathedAlertStatus'}
 foreach($hostName in @('owned_host.exe','CrimsonDesert.exe')){
  if($hostName -ne 'owned_host.exe'){Copy-Item -LiteralPath (Join-Path $out 'owned_host.exe') -Destination (Join-Path $out $hostName)}
  & (Join-Path $out $hostName) (Join-Path $out "$name.asi") $export *> (Join-Path $out "$hostName-result.txt")
  if($LASTEXITCODE){throw "Host rejection failed: $hostName"}
 }
 @{mod=$ModName;version='1.0.1';game_version='1.0.0.2850';game_sha256='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e';asi_sha256=(Get-FileHash -LiteralPath (Join-Path $out "$name.asi")).Hash.ToLowerInvariant();tests=$tests;host_rejection_passed=$true;gameplay_verified=$false;deployed=$false} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $out 'BUILD.json') -Encoding utf8
 Write-Output "$ModName : updated ASI and local checks passed"
} finally {$env:ZIG_GLOBAL_CACHE_DIR=$savedGlobal;$env:ZIG_LOCAL_CACHE_DIR=$savedLocal}
